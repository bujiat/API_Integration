"""
Search API Manager
负责根据配置选择适配器，获取密钥，创建适配器实例，处理重试和降级
"""

from typing import Optional, Dict, List
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger
from adapters.search.google_search_adapter import GoogleSearchAdapter


class SearchApiManager:
    """
    搜索 API 管理器
    
    功能：
    - 根据配置选择搜索服务商（Google Search）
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
        初始化搜索 API 管理器
        
        参数:
            config_path: 配置文件路径
            vault_client: Vault 客户端实例（可选）
        """
        # 1. 加载配置
        self.config_loader = ConfigLoader(config_path)
        self.search_config = self.config_loader.get_section("search")
        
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
        self.default_search_engine_id = self.search_config.get("default_search_engine_id")
    
    def _create_adapter(self, provider: str):
        """
        创建适配器实例（私有方法）
        
        实现原理：
        1. 从配置获取密钥路径或环境变量名
        2. 使用密钥获取器获取密钥
        3. 根据服务商创建对应的适配器
        """
        # 1. 获取 API Key
        api_key_path = self.search_config.get("api_key_path")
        api_key_env = self.search_config.get("api_key_env")
        
        api_key = self.secret_getter.get_secret(
            vault_path=api_key_path,
            env_name=api_key_env
        )
        
        # 2. 获取 Search Engine ID
        search_engine_id = self.search_config.get("default_search_engine_id")
        if not search_engine_id:
            # 尝试从环境变量获取
            search_engine_id_env = self.search_config.get("search_engine_id_env")
            if search_engine_id_env:
                import os
                search_engine_id = os.getenv(search_engine_id_env)
        
        # 3. 根据服务商创建适配器
        if provider == "google":
            if not search_engine_id:
                raise ValueError("Google Search 需要配置 default_search_engine_id 或 search_engine_id_env")
            
            return GoogleSearchAdapter(
                api_key=api_key,
                search_engine_id=search_engine_id
            )
        
        else:
            raise ValueError(f"不支持的服务商: {provider}")
    
    def search(
        self,
        query: str,
        num_results: int = 10,
        language: Optional[str] = None,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        执行搜索（统一接口）
        
        参数:
            query: 搜索查询（关键词）
            num_results: 返回结果数量（默认 10，最多 10）
            language: 语言限制（可选，如 "zh-CN", "en"）
            safe_search: 安全搜索（可选，"active" 或 "off"）
        
        返回:
            {
                "success": bool,
                "query": str,
                "total_results": str,
                "results": List[Dict],
                "error": str
            }
        """
        provider = self.search_config.get("provider", "google")
        
        # 记录请求参数
        request_params = {
            "query": query,
            "num_results": num_results,
            "language": language,
            "safe_search": safe_search
        }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录 API 调用开始
            log_entry = self.api_logger.log_call(
                api_type="search",
                provider=provider,
                action="search",
                request=request_params,
                retry_count=0
            )
            
            # 包装函数，将失败转换为异常（用于重试）
            def search_with_retry():
                result = adapter.search(
                    query=query,
                    num_results=num_results,
                    language=language,
                    safe_search=safe_search
                )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to search"))
            
            try:
                # 使用重试机制
                result = self.retry_handler.retry_with_backoff(search_with_retry)
                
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
            # 搜索服务通常只有一个提供商，不需要降级
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"搜索失败: {str(e)}"
            }
    
    def search_images(
        self,
        query: str,
        num_results: int = 10,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        搜索图片（统一接口）
        
        参数:
            query: 搜索查询（关键词）
            num_results: 返回结果数量（默认 10，最多 10）
            safe_search: 安全搜索（可选，"active" 或 "off"）
        
        返回:
            {
                "success": bool,
                "query": str,
                "total_results": str,
                "results": List[Dict],
                "error": str
            }
        """
        provider = self.search_config.get("provider", "google")
        
        # 记录请求参数
        request_params = {
            "query": query,
            "num_results": num_results,
            "safe_search": safe_search
        }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录 API 调用开始
            log_entry = self.api_logger.log_call(
                api_type="search",
                provider=provider,
                action="search_images",
                request=request_params,
                retry_count=0
            )
            
            # 包装函数，将失败转换为异常（用于重试）
            def search_images_with_retry():
                result = adapter.search_images(
                    query=query,
                    num_results=num_results,
                    safe_search=safe_search
                )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to search images"))
            
            try:
                # 使用重试机制
                result = self.retry_handler.retry_with_backoff(search_images_with_retry)
                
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
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"搜索图片失败: {str(e)}"
            }

