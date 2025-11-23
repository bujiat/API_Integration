"""
对象存储适配器模块
"""

from adapters.storage.s3_adapter import S3Adapter
from adapters.storage.minio_adapter import MinIOAdapter

__all__ = ["S3Adapter", "MinIOAdapter"]

