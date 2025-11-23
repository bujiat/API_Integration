"""
Letter API Manager
负责根据配置选择适配器，获取密钥，创建适配器实例，处理重试和降级
"""

from typing import Optional, Dict
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger
from adapters.letter.lob_adapter import LobAdapter


class LetterApiManager:
    """
    实体信件 API 管理器
    
    功能：
    - 根据配置选择信件服务商（Lob）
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
        初始化信件 API 管理器
        
        参数:
            config_path: 配置文件路径
            vault_client: Vault 客户端实例（可选）
        """
        # 1. 加载配置
        self.config_loader = ConfigLoader(config_path)
        self.letter_config = self.config_loader.get_section("letter")
        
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
        self.default_from_address = self.letter_config.get("default_from_address")
    
    def _create_adapter(self, provider: str):
        """
        创建适配器实例（私有方法）
        
        实现原理：
        1. 从配置获取密钥路径或环境变量名
        2. 使用密钥获取器获取密钥
        3. 根据服务商创建对应的适配器
        """
        # 1. 获取 API Key
        api_key_path = self.letter_config.get("api_key_path")
        api_key_env = self.letter_config.get("api_key_env")
        
        api_key = self.secret_getter.get_secret(
            vault_path=api_key_path,
            env_name=api_key_env
        )
        
        # 2. 根据服务商创建适配器
        if provider == "lob":
            return LobAdapter(api_key=api_key)
        
        else:
            raise ValueError(f"不支持的服务商: {provider}")
    
    def send_letter(
        self,
        to_address: Dict,
        from_address: Optional[Dict] = None,
        content: str = "",
        description: Optional[str] = None
    ) -> dict:
        """
        发送实体信件（统一接口）
        
        参数:
            to_address: 收件人地址
            from_address: 发件人地址（如果为 None，使用默认地址）
            content: 信件内容（HTML 或文本）
            description: 信件描述（可选）
        
        返回:
            {
                "success": bool,
                "letter_id": str,
                "status": str,
                "estimated_delivery_date": str,
                "error": str
            }
        """
        provider = self.letter_config.get("provider", "lob")
        
        # 使用默认发件人地址（如果未指定）
        if not from_address:
            from_address = self.default_from_address
            if not from_address:
                return {
                    "success": False,
                    "letter_id": None,
                    "status": None,
                    "estimated_delivery_date": None,
                    "error": "未指定发件人地址，且未配置默认发件人地址"
                }
        
        # 记录请求参数
        request_params = {
            "to_address": to_address,
            "from_address": from_address,
            "has_content": bool(content),
            "description": description
        }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录 API 调用开始
            log_entry = self.api_logger.log_call(
                api_type="letter",
                provider=provider,
                action="send_letter",
                request=request_params,
                retry_count=0
            )
            
            # 包装函数，将失败转换为异常（用于重试）
            def send_letter_with_retry():
                result = adapter.send_letter(
                    to_address=to_address,
                    from_address=from_address,
                    content=content,
                    description=description
                )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to send letter"))
            
            try:
                # 使用重试机制
                result = self.retry_handler.retry_with_backoff(send_letter_with_retry)
                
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
            # 信件服务通常只有一个提供商，不需要降级
            return {
                "success": False,
                "letter_id": None,
                "status": None,
                "estimated_delivery_date": None,
                "error": f"发送信件失败: {str(e)}"
            }
    
    def get_letter_status(
        self,
        letter_id: str
    ) -> dict:
        """
        查询信件状态（统一接口）
        """
        provider = self.letter_config.get("provider", "lob")
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录查询开始
            log_entry = self.api_logger.log_call(
                api_type="letter",
                provider=provider,
                action="get_letter_status",
                request={"letter_id": letter_id},
                retry_count=0
            )
            
            result = adapter.get_letter_status(letter_id)
            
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
                "letter_id": letter_id,
                "tracking_number": None,
                "error": f"查询状态失败: {str(e)}"
            }
    
    def cancel_letter(
        self,
        letter_id: str
    ) -> dict:
        """
        取消信件（统一接口）
        """
        provider = self.letter_config.get("provider", "lob")
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录取消开始
            log_entry = self.api_logger.log_call(
                api_type="letter",
                provider=provider,
                action="cancel_letter",
                request={"letter_id": letter_id},
                retry_count=0
            )
            
            result = adapter.cancel_letter(letter_id)
            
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
                "letter_id": letter_id,
                "error": f"取消信件失败: {str(e)}"
            }

