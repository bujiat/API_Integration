"""
PandaDoc 适配器实现

PandaDoc 是一个简单的电子签名服务，使用 API Key 认证
API 地址: https://api.pandadoc.com/public/v1

核心流程：
1. 创建文档（Create Document）
2. 上传文件（Upload File）
3. 发送签名请求（Send for Signature）
"""

import requests
import base64
import os
from typing import List, Dict, Optional
from core.base_signature import BaseSignatureAdapter


class PandaDocAdapter(BaseSignatureAdapter):
    """
    PandaDoc 电子签名适配器
    
    实现原理：
    - 使用 PandaDoc REST API
    - 认证方式：API Key（简单直接）
    - 流程：创建文档 → 上传文件 → 发送签名请求
    """
    
    def __init__(self, api_key: str, account_id: Optional[str] = None):
        """
        初始化 PandaDoc 适配器
        
        参数:
            api_key: PandaDoc API Key
            account_id: 不使用（PandaDoc 不需要账户ID）
        """
        super().__init__(api_key, account_id)
        
        # PandaDoc API 基础URL
        self.base_url = "https://api.pandadoc.com/public/v1"
        
        # 设置请求头（包含认证信息）
        self.headers = {
            "Authorization": f"API-Key {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def create_envelope(
        self,
        document_path: str,
        signers: List[Dict],
        subject: str,
        email_message: str = ""
    ) -> dict:
        """
        创建签名信封（PandaDoc 术语：Document）
        
        实现步骤：
        1. 读取文档文件并编码为 Base64
        2. 创建文档对象（POST /documents）
        3. 上传文件（POST /documents/{id}/upload）
        4. 发送签名请求（POST /documents/{id}/send）
        
        为什么这样做？
        - PandaDoc 需要先创建文档对象，再上传文件
        - 最后发送签名请求给签名人
        """
        try:
            # 步骤 1: 读取文档文件
            if not os.path.exists(document_path):
                return {
                    "success": False,
                    "envelope_id": None,
                    "status": None,
                    "error": f"文档文件不存在: {document_path}"
                }
            
            with open(document_path, 'rb') as f:
                file_data = f.read()
            
            # 编码为 Base64（PandaDoc 需要）
            file_base64 = base64.b64encode(file_data).decode('utf-8')
            filename = os.path.basename(document_path)
            
            # 步骤 2: 构建签名人列表（PandaDoc 格式）
            recipients = []
            for i, signer in enumerate(signers):
                recipient = {
                    "email": signer.get("email"),
                    "first_name": signer.get("name", "").split()[0] if signer.get("name") else "",
                    "last_name": signer.get("name", "").split()[-1] if len(signer.get("name", "").split()) > 1 else "",
                    "role": "signer",  # PandaDoc 固定为 "signer"
                    "signing_order": signer.get("routing_order", i + 1)  # 签名顺序
                }
                recipients.append(recipient)
            
            # 步骤 3: 创建文档对象
            # API: POST /public/v1/documents
            create_doc_data = {
                "name": subject,  # 文档名称
                "recipients": recipients,
                "message": email_message or f"请签署文档: {subject}"
            }
            
            create_response = requests.post(
                f"{self.base_url}/documents",
                headers=self.headers,
                json=create_doc_data
            )
            
            if create_response.status_code != 201:
                return {
                    "success": False,
                    "envelope_id": None,
                    "status": None,
                    "error": f"创建文档失败: {create_response.text}"
                }
            
            document_data = create_response.json()
            document_id = document_data.get("id")
            
            # 步骤 4: 上传文档文件
            # API: POST /public/v1/documents/{id}/upload
            upload_data = {
                "name": filename,
                "content": file_base64  # Base64 编码的文件内容
            }
            
            upload_response = requests.post(
                f"{self.base_url}/documents/{document_id}/upload",
                headers=self.headers,
                json=upload_data
            )
            
            if upload_response.status_code not in [200, 201]:
                return {
                    "success": False,
                    "envelope_id": None,
                    "status": None,
                    "error": f"上传文件失败: {upload_response.text}"
                }
            
            # 步骤 5: 发送签名请求
            # API: POST /public/v1/documents/{id}/send
            send_data = {
                "message": email_message or f"请签署文档: {subject}",
                "subject": subject
            }
            
            send_response = requests.post(
                f"{self.base_url}/documents/{document_id}/send",
                headers=self.headers,
                json=send_data
            )
            
            if send_response.status_code not in [200, 201, 204]:
                return {
                    "success": False,
                    "envelope_id": document_id,  # 文档已创建，但发送失败
                    "status": "created",
                    "error": f"发送签名请求失败: {send_response.text}"
                }
            
            # 成功
            return {
                "success": True,
                "envelope_id": document_id,
                "status": "sent",  # 已发送
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "envelope_id": None,
                "status": None,
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "envelope_id": None,
                "status": None,
                "error": f"创建信封失败: {str(e)}"
            }
    
    def get_envelope_status(
        self,
        envelope_id: str
    ) -> dict:
        """
        查询信封状态
        
        实现原理：
        - 调用 PandaDoc API: GET /public/v1/documents/{id}
        - 解析返回的文档状态
        
        PandaDoc 状态值：
        - "draft": 草稿
        - "sent": 已发送
        - "viewed": 已查看
        - "completed": 已完成（所有签名人都已签名）
        - "declined": 已拒绝
        """
        try:
            # API: GET /public/v1/documents/{id}
            response = requests.get(
                f"{self.base_url}/documents/{envelope_id}",
                headers=self.headers
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "status": None,
                    "envelope_id": envelope_id,
                    "error": f"查询状态失败: {response.text}"
                }
            
            document_data = response.json()
            status = document_data.get("status", "unknown")
            
            return {
                "success": True,
                "status": status,
                "envelope_id": envelope_id,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "status": None,
                "envelope_id": envelope_id,
                "error": f"网络错误: {str(e)}"
            }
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
        下载签名后的文档
        
        实现原理：
        - 调用 PandaDoc API: GET /public/v1/documents/{id}/download
        - 将返回的文件内容保存到本地
        """
        try:
            # API: GET /public/v1/documents/{id}/download
            response = requests.get(
                f"{self.base_url}/documents/{envelope_id}/download",
                headers=self.headers
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "file_path": None,
                    "error": f"下载失败: {response.text}"
                }
            
            # 保存文件
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            return {
                "success": True,
                "file_path": save_path,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "file_path": None,
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "file_path": None,
                "error": f"下载失败: {str(e)}"
            }

