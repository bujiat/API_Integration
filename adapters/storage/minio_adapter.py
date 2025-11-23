"""
MinIO 适配器实现

MinIO 是一个高性能的对象存储服务，与 S3 API 兼容
API 地址: 根据部署位置，如 http://localhost:9000

核心功能：
1. 上传文件
2. 下载文件
3. 删除文件
4. 列出文件
5. 生成预签名 URL

注意：MinIO 使用 S3 兼容 API，可以使用 boto3，但需要指定自定义端点
"""

import boto3
from botocore.exceptions import ClientError
from botocore.config import Config
from typing import Optional, Dict
import os
from datetime import datetime, timedelta
from core.base_storage import BaseStorageAdapter


class MinIOAdapter(BaseStorageAdapter):
    """
    MinIO 对象存储适配器
    
    实现原理：
    - MinIO 与 S3 API 兼容，可以使用 boto3
    - 需要指定自定义端点（endpoint）
    - 禁用 SSL 验证（本地开发）或使用 HTTPS（生产环境）
    """
    
    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint: Optional[str] = None,
        region: Optional[str] = None
    ):
        """
        初始化 MinIO 适配器
        
        参数:
            access_key: MinIO Access Key
            secret_key: MinIO Secret Key
            endpoint: MinIO 服务端点（必需，如 "http://localhost:9000"）
            region: 区域（可选，MinIO 通常不需要）
        """
        super().__init__(access_key, secret_key, endpoint, region)
        
        if not endpoint:
            raise ValueError("MinIO 需要指定 endpoint 参数")
        
        # MinIO 端点
        self.endpoint = endpoint
        
        # 判断是否使用 HTTPS
        use_ssl = endpoint.startswith('https://')
        
        # 创建 S3 兼容客户端（用于 MinIO）
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            endpoint_url=self.endpoint,
            region_name=region or 'us-east-1',  # MinIO 可以忽略区域
            use_ssl=use_ssl,
            verify=False,  # 开发环境可以禁用 SSL 验证，生产环境应启用
            config=Config(
                signature_version='s3v4',  # MinIO 需要使用 v4 签名
                s3={
                    'addressing_style': 'path'  # MinIO 使用路径式寻址
                }
            )
        )
    
    def upload_file(
        self,
        bucket_name: str,
        object_key: str,
        file_path: str,
        content_type: Optional[str] = None
    ) -> dict:
        """
        上传文件到 MinIO
        
        实现原理：
        - 使用 boto3（与 S3 相同）
        - 需要指定自定义端点
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "object_key": object_key,
                    "bucket_name": bucket_name,
                    "url": None,
                    "error": f"文件不存在: {file_path}"
                }
            
            # 准备额外参数
            extra_args = {}
            if content_type:
                extra_args['ContentType'] = content_type
            
            # 上传文件
            self.s3_client.upload_file(
                file_path,
                bucket_name,
                object_key,
                ExtraArgs=extra_args if extra_args else None
            )
            
            # 生成访问 URL（MinIO 格式）
            # 注意：实际 URL 取决于 MinIO 配置
            base_url = self.endpoint.rstrip('/')
            url = f"{base_url}/{bucket_name}/{object_key}"
            
            return {
                "success": True,
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": url,
                "error": None
            }
            
        except FileNotFoundError:
            return {
                "success": False,
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": None,
                "error": f"文件不存在: {file_path}"
            }
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return {
                "success": False,
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": None,
                "error": f"MinIO 错误 ({error_code}): {error_msg}"
            }
        except Exception as e:
            return {
                "success": False,
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": None,
                "error": f"上传失败: {str(e)}"
            }
    
    def download_file(
        self,
        bucket_name: str,
        object_key: str,
        save_path: str
    ) -> dict:
        """
        从 MinIO 下载文件
        """
        try:
            # 创建目录（如果不存在）
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            # 下载文件
            self.s3_client.download_file(
                bucket_name,
                object_key,
                save_path
            )
            
            return {
                "success": True,
                "file_path": save_path,
                "error": None
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            if error_code == 'NoSuchKey':
                return {
                    "success": False,
                    "file_path": None,
                    "error": f"文件不存在: {object_key}"
                }
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return {
                "success": False,
                "file_path": None,
                "error": f"MinIO 错误 ({error_code}): {error_msg}"
            }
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
        删除 MinIO 中的文件
        """
        try:
            self.s3_client.delete_object(
                Bucket=bucket_name,
                Key=object_key
            )
            
            return {
                "success": True,
                "object_key": object_key,
                "error": None
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return {
                "success": False,
                "object_key": object_key,
                "error": f"MinIO 错误 ({error_code}): {error_msg}"
            }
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
        列出 MinIO 存储桶中的文件
        """
        try:
            # 构建参数
            list_kwargs = {
                'Bucket': bucket_name
            }
            
            if prefix:
                list_kwargs['Prefix'] = prefix
            
            if max_keys:
                list_kwargs['MaxKeys'] = max_keys
            
            # 列出对象
            response = self.s3_client.list_objects_v2(**list_kwargs)
            
            # 解析结果
            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        "key": obj['Key'],
                        "size": obj['Size'],
                        "last_modified": obj['LastModified'].isoformat(),
                        "etag": obj.get('ETag', '').strip('"')
                    })
            
            return {
                "success": True,
                "files": files,
                "error": None
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return {
                "success": False,
                "files": [],
                "error": f"MinIO 错误 ({error_code}): {error_msg}"
            }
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
        获取 MinIO 文件的预签名 URL
        """
        try:
            # 生成预签名 URL
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': bucket_name,
                    'Key': object_key
                },
                ExpiresIn=expires_in
            )
            
            # 计算过期时间
            expires_at = (datetime.now() + timedelta(seconds=expires_in)).isoformat()
            
            return {
                "success": True,
                "url": url,
                "expires_at": expires_at,
                "error": None
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return {
                "success": False,
                "url": None,
                "expires_at": None,
                "error": f"MinIO 错误 ({error_code}): {error_msg}"
            }
        except Exception as e:
            return {
                "success": False,
                "url": None,
                "expires_at": None,
                "error": f"生成预签名 URL 失败: {str(e)}"
            }

