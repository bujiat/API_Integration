"""
Signature API Manager
负责根据配置选择适配器，获取密钥，创建适配器实例，处理重试和降级
"""

from typing import Optional, List, Dict
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger
from adapters.signature.docusign_adapter import DocuSignAdapter
from adapters.signature.pandadoc_adapter import PandaDocAdapter


class SignatureApiManager:
    """
    电子签名 API 管理器
    
    功能：
    - 根据配置选择签名服务商（DocuSign 或 PandaDoc）
    - 从 Vault 或环境变量获取密钥
    - 创建适配器实例
    - 处理重试和降级
    - 记录日志
    """
    
    def __init__(
        self,
        config_path: str = "config/api_config.yaml",
        vault_client=None
    ):
        """
        初始化签名 API 管理器
        
        参数:
            config_path: 配置文件路径
            vault_client: Vault 客户端实例（可选）
        """
        # 1. 加载配置
        self.config_loader = ConfigLoader(config_path)
        self.signature_config = self.config_loader.get_section("signature")
        
        # 2. 创建 VaultClient（如果配置了）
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
        
        # 3. 创建密钥获取器
        self.secret_getter = SecretGetter(vault_client)
        
        # 4. 创建重试处理器
        self.retry_handler = RetryHandler(
            max_attempts=3,
            initial_delay=1.0
        )
        
        # 5. 创建日志记录器
        self.api_logger = ApiLogger(log_file="api_call_logs.jsonl")
        
        # 6. 获取默认参数
        self.default_account_id = self.signature_config.get("default_account_id")
    
    def _create_adapter(self, provider: str):
        """
        创建适配器实例（私有方法）
        
        实现原理：
        1. 从配置获取密钥路径或环境变量名
        2. 使用密钥获取器获取密钥
        3. 根据服务商创建对应的适配器
        """
        # 1. 获取密钥
        vault_path = self.signature_config.get("vault_path")
        env_name = self.signature_config.get("api_key_env")
        
        api_key = self.secret_getter.get_secret(
            vault_path=vault_path,
            env_name=env_name
        )
        
        # 2. 根据服务商创建适配器
        if provider == "docusign":
            # DocuSign 支持自动获取 account_id（如果未提供）
            account_id = self.signature_config.get("default_account_id")
            
            return DocuSignAdapter(
                api_key=api_key,
                account_id=account_id  # 可以为 None，适配器会自动获取
            )
        
        elif provider == "pandadoc":
            # PandaDoc 不需要 account_id
            return PandaDocAdapter(
                api_key=api_key,
                account_id=None
            )
        
        else:
            raise ValueError(f"不支持的服务商: {provider}")
    
    def create_envelope(
        self,
        document_path: str,
        signers: List[Dict],
        subject: str,
        email_message: str = "",
        carbon_copies: Optional[List[Dict]] = None
    ) -> dict:
        """
        创建签名信封（统一接口）
        
        业务流程代码调用这个方法即可，无需关心底层实现
        
        参数:
            document_path: 文档文件路径
            signers: 签名人列表
            subject: 邮件主题
            email_message: 邮件内容（可选）
            carbon_copies: 抄送人列表（可选），某些服务商支持
        
        返回:
            {
                "success": bool,
                "envelope_id": str,
                "status": str,
                "error": str
            }
        """
        provider = self.signature_config.get("provider", "pandadoc")
        
        # 记录请求参数
        request_params = {
            "document_path": document_path,
            "signers": signers,
            "subject": subject,
            "has_email_message": bool(email_message)
        }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录 API 调用开始
            log_entry = self.api_logger.log_call(
                api_type="signature",
                provider=provider,
                action="create_envelope",
                request=request_params,
                retry_count=0
            )
            
            # 包装函数，将失败转换为异常（用于重试）
            def create_envelope_with_retry():
                # 构建参数，根据适配器类型传递不同的参数
                # DocuSign 支持 carbon_copies，PandaDoc 不支持
                if provider == "docusign" and carbon_copies:
                    result = adapter.create_envelope(
                        document_path=document_path,
                        signers=signers,
                        subject=subject,
                        email_message=email_message,
                        carbon_copies=carbon_copies
                    )
                else:
                    result = adapter.create_envelope(
                        document_path=document_path,
                        signers=signers,
                        subject=subject,
                        email_message=email_message
                    )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to create envelope"))
            
            try:
                # 使用重试机制
                result = self.retry_handler.retry_with_backoff(create_envelope_with_retry)
                
                # 记录成功结果
                self.api_logger.log_result(
                    log_entry=log_entry,
                    response=result,
                    error=None
                )
                
                return result
                
            except Exception as retry_error:
                # 记录重试失败的结果
                self.api_logger.log_result(
                    log_entry=log_entry,
                    response={"success": False},
                    error=str(retry_error)
                )
                raise retry_error
        
        except Exception as e:
            # 尝试降级到备用服务商
            fallback_provider = self.signature_config.get("fallback")
            
            if fallback_provider and fallback_provider != provider:
                try:
                    print(f"主服务商 {provider} 失败，切换到备用服务商: {fallback_provider}")
                    
                    # 记录降级到备用服务商
                    fallback_log_entry = self.api_logger.log_call(
                        api_type="signature",
                        provider=fallback_provider,
                        action="create_envelope",
                        request=request_params,
                        retry_count=0
                    )
                    
                    adapter = self._create_adapter(fallback_provider)
                    # 根据备用服务商类型传递参数
                    if fallback_provider == "docusign" and carbon_copies:
                        result = adapter.create_envelope(
                            document_path=document_path,
                            signers=signers,
                            subject=subject,
                            email_message=email_message,
                            carbon_copies=carbon_copies
                        )
                    else:
                        result = adapter.create_envelope(
                            document_path=document_path,
                            signers=signers,
                            subject=subject,
                            email_message=email_message
                        )
                    
                    # 记录备用服务商的结果
                    self.api_logger.log_result(
                        log_entry=fallback_log_entry,
                        response=result,
                        error=None if result.get("success") else result.get("error")
                    )
                    
                    return result
                    
                except Exception as e2:
                    # 记录备用服务商也失败
                    self.api_logger.log_result(
                        log_entry=fallback_log_entry,
                        response={"success": False},
                        error=str(e2)
                    )
                    print(f"备用服务商 {fallback_provider} 也失败: {e2}")
            
            # 最终失败
            return {
                "success": False,
                "envelope_id": None,
                "status": None,
                "error": f"所有签名服务商都失败: {str(e)}"
            }
    
    def get_envelope_status(
        self,
        envelope_id: str
    ) -> dict:
        """
        查询信封状态（统一接口）
        
        参数:
            envelope_id: 信封ID
        
        返回:
            {
                "success": bool,
                "status": str,
                "envelope_id": str,
                "error": str
            }
        """
        provider = self.signature_config.get("provider", "pandadoc")
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录查询开始
            log_entry = self.api_logger.log_call(
                api_type="signature",
                provider=provider,
                action="get_envelope_status",
                request={"envelope_id": envelope_id},
                retry_count=0
            )
            
            result = adapter.get_envelope_status(envelope_id)
            
            # 记录结果
            self.api_logger.log_result(
                log_entry=log_entry,
                response=result,
                error=None if result.get("success") else result.get("error")
            )
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "status": None,
                "envelope_id": envelope_id,
                "error": f"查询状态失败: {str(e)}"
            }
    
    def download_signed_document(
        self,
        envelope_id: str,
        save_path: str
    ) -> dict:
        """
        下载签名后的文档（统一接口）
        
        参数:
            envelope_id: 信封ID
            save_path: 保存路径
        
        返回:
            {
                "success": bool,
                "file_path": str,
                "error": str
            }
        """
        provider = self.signature_config.get("provider", "pandadoc")
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录下载开始
            log_entry = self.api_logger.log_call(
                api_type="signature",
                provider=provider,
                action="download_signed_document",
                request={"envelope_id": envelope_id, "save_path": save_path},
                retry_count=0
            )
            
            result = adapter.download_signed_document(envelope_id, save_path)
            
            # 记录结果
            self.api_logger.log_result(
                log_entry=log_entry,
                response=result,
                error=None if result.get("success") else result.get("error")
            )
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "file_path": None,
                "error": f"下载失败: {str(e)}"
            }

