"""
Email API Manager
Responsible for selecting adapters according to configurations, obtaining keys, creating adapter instances, and handling retries and degradation.
"""

from typing import Optional, List
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from adapters.email.sendgrid_adapter import SendGridAdapter
from adapters.email.mailgun_adapter import MailgunAdapter
from adapters.email.microsoft_graph_adapter import MicrosoftGraphAdapter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger

class EmailApiManager:
    def __init__(
        self,
        config_path: str = "config/api_config.yaml",
        vault_client=None
    ):
        """
        Initialize the email API manager
        Parameters:
            config_path: Path to the configuration file
            vault_client: Vault client instance (optional; if None, only environment variables are supported)
        """
        # 1. Load configuration
        self.config_loader = ConfigLoader(config_path)
        self.email_config = self.config_loader.get_section("email")
        
        # 2. Create VaultClient
        if vault_client is None:
            vault_config = self.config_loader.get_section("vault")
            if vault_config:
                vault_url = vault_config.get("url")
                vault_token = vault_config.get("token")
                
                if vault_url and vault_token:
                    from utils.vault_client import VaultClient
                    try:
                        vault_client = VaultClient(vault_url=vault_url, vault_token=vault_token)
                        print(f"[信息] Vault 客户端创建成功: {vault_url}")
                    except Exception as e:
                        print(f"[警告] Vault 客户端创建失败: {e}，将使用环境变量")
                        vault_client = None
                else:
                    print("[信息] Vault 配置不完整，将使用环境变量")
            else:
                print("[信息] 未配置 Vault，将使用环境变量")

        # 3. Create a key fetcher
        self.secret_getter = SecretGetter(vault_client)
        
        # 4. create retry handler
        self.retry_handler = RetryHandler(
            max_attempts=3,        
            initial_delay=1.0      
        )
        # 5 Create api logger
        self.api_logger = ApiLogger(log_file="api_call_logs.jsonl")
        # 6. Get default parameters
        self.default_from = self.email_config.get("default_from")
        if not self.default_from:
            raise ValueError("Not found in the configuration file email.default_from")
    
    def _create_adapter(self, provider: str):
        """
        Create an adapter instance (private method)
        Parameters:
            provider: Name of the service provider (sendgrid/mailgun/microsoft_graph)
        Return:
            Adapter instance
        Process:
            1. Obtain the key path or environment variable name from the configuration
            2. Use the key fetcher to get the key
            3. Create the corresponding adapter according to the provider
        """
        # 1. Get the key
        vault_path = self.email_config.get("vault_path")
        env_name = self.email_config.get("api_key_env")
        
        api_key = self.secret_getter.get_secret(
            vault_path=vault_path,
            env_name=env_name
        )
        
        # 2. Create an adapter based on the provider
        if provider == "sendgrid":
            return SendGridAdapter(
                api_key=api_key,
                from_email=self.default_from
            )
        
        elif provider == "mailgun":
            # Mailgun need domain
            domain = self.email_config.get("domain")
            return MailgunAdapter(
                api_key=api_key,
                from_email=self.default_from,
                domain=domain
            )
        
        elif provider == "microsoft_graph":
            # Microsoft Graph need extra parameters
            client_id = self.secret_getter.get_secret(
                vault_path=self.email_config.get("client_id_vault_path"),
                env_name=self.email_config.get("client_id_env")
            )
            tenant_id = self.email_config.get("tenant_id")
            
            return MicrosoftGraphAdapter(
                api_key=api_key,  # client_secret
                from_email=self.default_from,
                client_id=client_id,
                tenant_id=tenant_id
            )
        
        else:
            raise ValueError(f"Unsupported service provider:{provider}")
    
    def send_email(
        self,
        to: str,
        subject: str,
        content: str,
        content_type: str = "text",
        attachments: Optional[List[str]] = None
    ) -> dict:
        """
        Send email (unified interface, business code calls this)
        Parameters:
            to: Recipient's email address
            subject: Email subject
            content: Email content
            content_type: Content type ("text" or "html")
            attachments: List of attachment file paths (optional)
        Return:
            dict: Sending result
                {
                    "success": bool,
                    "message_id": str,
                    "status_code": int,
                    "error": str
                }
        Process:
            1. Obtain the main service provider from the configuration
            2. Create an adapter
            3. Attempt to send
            4. If failed, switch to the backup service provider
        """
        provider = self.email_config.get("provider", "sendgrid")
        request_params = {
            "to": to,
            "subject": subject,
            "content_type": content_type,
            "has_attachments": bool(attachments)
        }
        try:
            adapter = self._create_adapter(provider)
            log_entry = self.api_logger.log_call(
                api_type="email",
                provider=provider,
                action="send_email",
                request=request_params,
                retry_count=0
            )
            def send_email_with_retry():
                result = adapter.send(
                    to=to,
                    subject=subject,
                    content=content,
                    content_type=content_type,
                    attachments=attachments
                )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to send"))
            
            try:
                result = self.retry_handler.retry_with_backoff(send_email_with_retry)
                self.api_logger.log_result(
                    log_entry=log_entry,
                    response=result,
                    error=None
                )
                return result
            except Exception as retry_error:
                self.api_logger.log_result(
                    log_entry=log_entry,
                    response={"success": False},
                    error=str(retry_error)
                )
                raise retry_error

        except Exception as e:
            fallback_provider = self.email_config.get("fallback")
            
            if fallback_provider and fallback_provider != provider:
                fallback_log_entry = None
                try:
                    print(f"The primary service provider {provider} failed, switching to the backup service provider.: {fallback_provider}")

                    fallback_log_entry = self.api_logger.log_call(
                        api_type="email",
                        provider=fallback_provider,
                        action="send_email",
                        request=request_params,
                        retry_count=0  
                    )
                    
                    adapter = self._create_adapter(fallback_provider)
                    result = adapter.send(
                        to=to,
                        subject=subject,
                        content=content,
                        content_type=content_type,
                        attachments=attachments
                    )
                    
                    self.api_logger.log_result(
                        log_entry=fallback_log_entry,
                        response=result,
                        error=None if result.get("success") else result.get("error")
                    )
                    
                    return result
                    
                except Exception as e2:
                    if fallback_log_entry:
                        self.api_logger.log_result(
                            log_entry=fallback_log_entry,
                            response={"success": False},
                            error=str(e2)
                        )
                    print(f"The backup service provider {fallback_provider} also failed.: {e2}")
            
            return {
                "success": False,
                "message_id": None,
                "status_code": None,
                "error": f"All email service providers have failed. {str(e)}"
            }
    
    def send_batch(
        self,
        recipients: List[str],
        subject: str,
        content: str,
        content_type: str = "text"
    ) -> dict:
        """
        Batch sending emails

        Parameters:
            recipients: List of recipient email addresses
            subject: Email subject
            content: Email content
            content_type: Content type
    
        Returns:
            dict: Batch sending results
        """
        provider = self.email_config.get("provider", "sendgrid")
        
        try:
            adapter = self._create_adapter(provider)
            return adapter.send_batch(
                recipients=recipients,
                subject=subject,
                content=content,
                content_type=content_type
            )
        except Exception as e:
            fallback_provider = self.email_config.get("fallback")
            if fallback_provider and fallback_provider != provider:
                try:
                    adapter = self._create_adapter(fallback_provider)
                    return adapter.send_batch(
                        recipients=recipients,
                        subject=subject,
                        content=content,
                        content_type=content_type
                    )
                except:
                    pass
            
            raise Exception(f"Batch sending failed:: {str(e)}")