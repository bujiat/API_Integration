""" 
电子签名适配器抽象基类
定义统一的电子签名接口，屏蔽不同服务商的差异
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class BaseSignatureAdapter(ABC):
    """
    电子签名适配器抽象基类
    
    所有签名服务适配器（DocuSign、PandaDoc）都需要实现这个接口
    这样可以保证不同服务商的调用方式一致
    """
    
    def __init__(self, api_key: str, account_id: Optional[str] = None):
        """
        初始化签名适配器
        
        参数:
            api_key: API Key 或 Access Token（不同服务商需要的认证信息不同）
            account_id: 账户ID（某些服务商需要，如 DocuSign）
        """
        self.api_key = api_key
        self.account_id = account_id

    @abstractmethod
    def create_envelope(
        self,
        document_path: str,
        signers: List[Dict],
        subject: str,
        email_message: str = ""
    ) -> dict:
        """
        创建签名信封（核心功能）
        
        电子签名流程：
        1. 上传文档到服务商
        2. 创建信封（Envelope）- 包含文档和签名流程定义
        3. 设置签名人（Signer）和签名位置
        4. 发送签名请求
        
        参数:
            document_path: 文档文件路径（PDF、Word等）
            signers: 签名人列表，格式：
                [
                    {
                        "email": "signer1@example.com",
                        "name": "张三",
                        "role": "signer",  # 或 "carbon_copy"（抄送）
                        "routing_order": 1  # 签名顺序（1表示第一个签）
                    },
                    {
                        "email": "signer2@example.com",
                        "name": "李四",
                        "role": "signer",
                        "routing_order": 2  # 第二个签
                    }
                ]
            subject: 邮件主题（发送给签名人的邮件）
            email_message: 邮件内容（可选）
        
        返回:
            {
                "success": bool,        # 是否成功
                "envelope_id": str,     # 信封ID（用于后续查询和下载）
                "status": str,          # 状态（如 "sent", "created"）
                "error": str            # 错误信息（如果失败）
            }
        """
        pass

    @abstractmethod
    def get_envelope_status(
        self,
        envelope_id: str
    ) -> dict:
        """
        查询信封状态
        
        用于跟踪签名进度：
        - "sent": 已发送（等待签名人签名）
        - "delivered": 已送达（签名人已收到）
        - "signed": 已签名（但可能还有其他签名人）
        - "completed": 已完成（所有签名人都已签名）
        - "declined": 已拒绝（签名人拒绝了）
        
        参数:
            envelope_id: 信封ID（create_envelope 返回的）
        
        返回:
            {
                "success": bool,
                "status": str,          # 当前状态
                "envelope_id": str,
                "error": str
            }
        """
        pass

    @abstractmethod
    def download_signed_document(
        self,
        envelope_id: str,
        save_path: str
    ) -> dict:
        """
        下载签名后的文档
        
        当信封状态为 "completed" 时，可以下载所有签名后的最终文档
        
        参数:
            envelope_id: 信封ID
            save_path: 保存路径（完整路径，包括文件名）
        
        返回:
            {
                "success": bool,
                "file_path": str,       # 下载的文件路径
                "error": str
            }
        """
        pass

