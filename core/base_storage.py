""" 
对象存储适配器抽象基类
定义统一的对象存储接口，屏蔽不同服务商的差异
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, List


class BaseStorageAdapter(ABC):
    """
    对象存储适配器抽象基类
    
    所有存储服务适配器（AWS S3、MinIO）都需要实现这个接口
    这样可以保证不同服务商的调用方式一致
    """
    
    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint: Optional[str] = None,
        region: Optional[str] = None
    ):
        """
        初始化存储适配器
        
        参数:
            access_key: 访问密钥 ID
            secret_key: 访问密钥 Secret
            endpoint: 服务端点（MinIO 需要，S3 可选）
            region: 区域（S3 需要，MinIO 可选）
        """
        self.access_key = access_key
        self.secret_key = secret_key
        self.endpoint = endpoint
        self.region = region

    @abstractmethod
    def upload_file(
        self,
        bucket_name: str,
        object_key: str,
        file_path: str,
        content_type: Optional[str] = None
    ) -> dict:
        """
        上传文件到对象存储
        
        参数:
            bucket_name: 存储桶名称
            object_key: 对象键（文件路径，如 "folder/file.txt"）
            file_path: 本地文件路径
            content_type: 内容类型（可选，如 "text/plain", "image/jpeg"）
        
        返回:
            {
                "success": bool,
                "object_key": str,      # 上传后的对象键
                "bucket_name": str,     # 存储桶名称
                "url": str,             # 访问 URL（可选）
                "error": str
            }
        """
        pass

    @abstractmethod
    def download_file(
        self,
        bucket_name: str,
        object_key: str,
        save_path: str
    ) -> dict:
        """
        从对象存储下载文件
        
        参数:
            bucket_name: 存储桶名称
            object_key: 对象键（文件路径）
            save_path: 保存路径（本地文件路径）
        
        返回:
            {
                "success": bool,
                "file_path": str,       # 下载的文件路径
                "error": str
            }
        """
        pass

    @abstractmethod
    def delete_file(
        self,
        bucket_name: str,
        object_key: str
    ) -> dict:
        """
        删除对象存储中的文件
        
        参数:
            bucket_name: 存储桶名称
            object_key: 对象键（文件路径）
        
        返回:
            {
                "success": bool,
                "object_key": str,
                "error": str
            }
        """
        pass

    @abstractmethod
    def list_files(
        self,
        bucket_name: str,
        prefix: Optional[str] = None,
        max_keys: Optional[int] = None
    ) -> dict:
        """
        列出存储桶中的文件
        
        参数:
            bucket_name: 存储桶名称
            prefix: 前缀过滤（可选，如 "folder/" 只列出该文件夹下的文件）
            max_keys: 最大返回数量（可选）
        
        返回:
            {
                "success": bool,
                "files": List[Dict],    # 文件列表，每个文件包含：
                    # {
                    #     "key": str,        # 对象键
                    #     "size": int,       # 文件大小（字节）
                    #     "last_modified": str,  # 最后修改时间
                    #     "etag": str        # ETag（可选）
                    # }
                "error": str
            }
        """
        pass

    @abstractmethod
    def get_file_url(
        self,
        bucket_name: str,
        object_key: str,
        expires_in: Optional[int] = 3600
    ) -> dict:
        """
        获取文件的预签名 URL（用于临时访问）
        
        参数:
            bucket_name: 存储桶名称
            object_key: 对象键（文件路径）
            expires_in: URL 过期时间（秒，默认 1 小时）
        
        返回:
            {
                "success": bool,
                "url": str,             # 预签名 URL
                "expires_at": str,      # 过期时间（ISO 格式）
                "error": str
            }
        """
        pass

