"""
Storage API Manager
负责根据配置选择适配器，获取密钥，创建适配器实例，处理重试和降级
"""

from typing import Optional, Dict, List
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger
from adapters.storage.s3_adapter import S3Adapter
from adapters.storage.minio_adapter import MinIOAdapter


class StorageApiManager:
    """
    对象存储 API 管理器
    
    功能：
    - 根据配置选择存储服务商（AWS S3 或 MinIO）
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
        初始化存储 API 管理器
        
        参数:
            config_path: 配置文件路径
            vault_client: Vault 客户端实例（可选）
        """
        # 1. 加载配置
        self.config_loader = ConfigLoader(config_path)
        self.storage_config = self.config_loader.get_section("storage")
        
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
        self.default_bucket = self.storage_config.get("default_bucket")
    
    def _create_adapter(self, provider: str):
        """
        创建适配器实例（私有方法）
        
        实现原理：
        1. 从配置获取密钥路径或环境变量名
        2. 使用密钥获取器获取密钥（Access Key 和 Secret Key）
        3. 根据服务商创建对应的适配器
        """
        # 1. 获取 Access Key
        access_key_path = self.storage_config.get("access_key_path")
        access_key_env = self.storage_config.get("access_key_env")
        
        access_key = self.secret_getter.get_secret(
            vault_path=access_key_path,
            env_name=access_key_env
        )
        
        # 2. 获取 Secret Key
        secret_key_path = self.storage_config.get("secret_key_path")
        secret_key_env = self.storage_config.get("secret_key_env")
        
        secret_key = self.secret_getter.get_secret(
            vault_path=secret_key_path,
            env_name=secret_key_env
        )
        
        # 3. 获取其他配置
        endpoint = self.storage_config.get("endpoint")  # MinIO 需要
        region = self.storage_config.get("region")  # S3 需要
        
        # 4. 根据服务商创建适配器
        if provider == "s3":
            return S3Adapter(
                access_key=access_key,
                secret_key=secret_key,
                endpoint=None,  # S3 不需要自定义端点
                region=region or "us-east-1"
            )
        
        elif provider == "minio":
            if not endpoint:
                raise ValueError("MinIO 需要配置 endpoint 参数")
            
            return MinIOAdapter(
                access_key=access_key,
                secret_key=secret_key,
                endpoint=endpoint,
                region=region
            )
        
        else:
            raise ValueError(f"不支持的服务商: {provider}")
    
    def upload_file(
        self,
        bucket_name: str,
        object_key: str,
        file_path: str,
        content_type: Optional[str] = None
    ) -> dict:
        """
        上传文件到对象存储（统一接口）
        
        参数:
            bucket_name: 存储桶名称（如果为 None，使用默认存储桶）
            object_key: 对象键（文件路径）
            file_path: 本地文件路径
            content_type: 内容类型（可选）
        
        返回:
            {
                "success": bool,
                "object_key": str,
                "bucket_name": str,
                "url": str,
                "error": str
            }
        """
        provider = self.storage_config.get("provider", "s3")
        
        # 使用默认存储桶（如果未指定）
        if not bucket_name:
            bucket_name = self.default_bucket
            if not bucket_name:
                return {
                    "success": False,
                    "object_key": object_key,
                    "bucket_name": None,
                    "url": None,
                    "error": "未指定存储桶名称，且未配置默认存储桶"
                }
        
        # 记录请求参数
        request_params = {
            "bucket_name": bucket_name,
            "object_key": object_key,
            "file_path": file_path,
            "content_type": content_type
        }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录 API 调用开始
            log_entry = self.api_logger.log_call(
                api_type="storage",
                provider=provider,
                action="upload_file",
                request=request_params,
                retry_count=0
            )
            
            # 包装函数，将失败转换为异常（用于重试）
            def upload_file_with_retry():
                result = adapter.upload_file(
                    bucket_name=bucket_name,
                    object_key=object_key,
                    file_path=file_path,
                    content_type=content_type
                )
                
                if result.get("success"):
                    return result
                else:
                    raise Exception(result.get("error", "Failed to upload file"))
            
            try:
                # 使用重试机制
                result = self.retry_handler.retry_with_backoff(upload_file_with_retry)
                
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
            fallback_provider = self.storage_config.get("fallback")
            
            if fallback_provider and fallback_provider != provider:
                try:
                    print(f"主服务商 {provider} 失败，切换到备用服务商: {fallback_provider}")
                    
                    # 记录降级到备用服务商
                    fallback_log_entry = self.api_logger.log_call(
                        api_type="storage",
                        provider=fallback_provider,
                        action="upload_file",
                        request=request_params,
                        retry_count=0
                    )
                    
                    adapter = self._create_adapter(fallback_provider)
                    result = adapter.upload_file(
                        bucket_name=bucket_name,
                        object_key=object_key,
                        file_path=file_path,
                        content_type=content_type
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
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": None,
                "error": f"所有存储服务商都失败: {str(e)}"
            }
    
    def download_file(
        self,
        bucket_name: str,
        object_key: str,
        save_path: str
    ) -> dict:
        """
        从对象存储下载文件（统一接口）
        """
        provider = self.storage_config.get("provider", "s3")
        
        # 使用默认存储桶（如果未指定）
        if not bucket_name:
            bucket_name = self.default_bucket
            if not bucket_name:
                return {
                    "success": False,
                    "file_path": None,
                    "error": "未指定存储桶名称，且未配置默认存储桶"
                }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录下载开始
            log_entry = self.api_logger.log_call(
                api_type="storage",
                provider=provider,
                action="download_file",
                request={
                    "bucket_name": bucket_name,
                    "object_key": object_key,
                    "save_path": save_path
                },
                retry_count=0
            )
            
            result = adapter.download_file(bucket_name, object_key, save_path)
            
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
    
    def delete_file(
        self,
        bucket_name: str,
        object_key: str
    ) -> dict:
        """
        删除对象存储中的文件（统一接口）
        """
        provider = self.storage_config.get("provider", "s3")
        
        # 使用默认存储桶（如果未指定）
        if not bucket_name:
            bucket_name = self.default_bucket
            if not bucket_name:
                return {
                    "success": False,
                    "object_key": object_key,
                    "error": "未指定存储桶名称，且未配置默认存储桶"
                }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录删除开始
            log_entry = self.api_logger.log_call(
                api_type="storage",
                provider=provider,
                action="delete_file",
                request={
                    "bucket_name": bucket_name,
                    "object_key": object_key
                },
                retry_count=0
            )
            
            result = adapter.delete_file(bucket_name, object_key)
            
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
                "object_key": object_key,
                "error": f"删除失败: {str(e)}"
            }
    
    def list_files(
        self,
        bucket_name: str,
        prefix: Optional[str] = None,
        max_keys: Optional[int] = None
    ) -> dict:
        """
        列出存储桶中的文件（统一接口）
        """
        provider = self.storage_config.get("provider", "s3")
        
        # 使用默认存储桶（如果未指定）
        if not bucket_name:
            bucket_name = self.default_bucket
            if not bucket_name:
                return {
                    "success": False,
                    "files": [],
                    "error": "未指定存储桶名称，且未配置默认存储桶"
                }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录列出开始
            log_entry = self.api_logger.log_call(
                api_type="storage",
                provider=provider,
                action="list_files",
                request={
                    "bucket_name": bucket_name,
                    "prefix": prefix,
                    "max_keys": max_keys
                },
                retry_count=0
            )
            
            result = adapter.list_files(bucket_name, prefix, max_keys)
            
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
                "files": [],
                "error": f"列出文件失败: {str(e)}"
            }
    
    def get_file_url(
        self,
        bucket_name: str,
        object_key: str,
        expires_in: Optional[int] = 3600
    ) -> dict:
        """
        获取文件的预签名 URL（统一接口）
        """
        provider = self.storage_config.get("provider", "s3")
        
        # 使用默认存储桶（如果未指定）
        if not bucket_name:
            bucket_name = self.default_bucket
            if not bucket_name:
                return {
                    "success": False,
                    "url": None,
                    "expires_at": None,
                    "error": "未指定存储桶名称，且未配置默认存储桶"
                }
        
        try:
            adapter = self._create_adapter(provider)
            
            # 记录生成 URL 开始
            log_entry = self.api_logger.log_call(
                api_type="storage",
                provider=provider,
                action="get_file_url",
                request={
                    "bucket_name": bucket_name,
                    "object_key": object_key,
                    "expires_in": expires_in
                },
                retry_count=0
            )
            
            result = adapter.get_file_url(bucket_name, object_key, expires_in)
            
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
                "url": None,
                "expires_at": None,
                "error": f"生成预签名 URL 失败: {str(e)}"
            }

