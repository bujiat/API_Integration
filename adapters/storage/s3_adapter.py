"""
AWS S3 适配器实现

AWS S3 是亚马逊的对象存储服务
API 地址: 根据区域不同，如 https://s3.amazonaws.com

核心功能：
1. 上传文件
2. 下载文件
3. 删除文件
4. 列出文件
5. 生成预签名 URL
"""

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from typing import Optional, Dict
import os
from datetime import datetime, timedelta
from core.base_storage import BaseStorageAdapter


class S3Adapter(BaseStorageAdapter):
    """
    AWS S3 对象存储适配器
    
    实现原理：
    - 使用 boto3 库（AWS SDK for Python）
    - 认证方式：Access Key ID 和 Secret Access Key
    - 支持所有标准 S3 操作
    """
    
    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint: Optional[str] = None,
        region: Optional[str] = None
    ):
        """
        初始化 S3 适配器
        
        参数:
            access_key: AWS Access Key ID
            secret_key: AWS Secret Access Key
            endpoint: 自定义端点（可选，通常不需要）
            region: AWS 区域（如 "us-east-1", "eu-west-1"）
        """
        super().__init__(access_key, secret_key, endpoint, region)
        
        # 设置区域（默认 us-east-1）
        self.region = region or "us-east-1"
        
        # 创建 S3 客户端
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            region_name=self.region,
            endpoint_url=endpoint  # 可选，用于兼容其他 S3 兼容服务
        )
    
    def upload_file(
        self,
        bucket_name: str,
        object_key: str,
        file_path: str,
        content_type: Optional[str] = None
    ) -> dict:
        """
        上传文件到 S3
        
        实现原理：
        - 使用 boto3 的 upload_file 方法
        - 自动检测内容类型（如果未提供）
        - 返回上传结果和 URL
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
            
            # 生成访问 URL
            url = f"https://{bucket_name}.s3.{self.region}.amazonaws.com/{object_key}"
            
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
                "error": f"S3 错误 ({error_code}): {error_msg}"
            }
        except NoCredentialsError:
            return {
                "success": False,
                "object_key": object_key,
                "bucket_name": bucket_name,
                "url": None,
                "error": "AWS 凭证无效"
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
        从 S3 下载文件
        
        实现原理：
        - 使用 boto3 的 download_file 方法
        - 自动创建目录（如果不存在）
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
                "error": f"S3 错误 ({error_code}): {error_msg}"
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
        删除 S3 中的文件
        
        实现原理：
        - 使用 boto3 的 delete_object 方法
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
                "error": f"S3 错误 ({error_code}): {error_msg}"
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
        列出 S3 存储桶中的文件
        
        实现原理：
        - 使用 boto3 的 list_objects_v2 方法
        - 支持前缀过滤和数量限制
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
                "error": f"S3 错误 ({error_code}): {error_msg}"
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
        获取 S3 文件的预签名 URL
        
        实现原理：
        - 使用 boto3 的 generate_presigned_url 方法
        - 生成临时访问 URL（不需要公开存储桶）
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
                "error": f"S3 错误 ({error_code}): {error_msg}"
            }
        except Exception as e:
            return {
                "success": False,
                "url": None,
                "expires_at": None,
                "error": f"生成预签名 URL 失败: {str(e)}"
            }

