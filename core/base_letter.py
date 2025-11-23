""" 
实体信件适配器抽象基类
定义统一的实体信件接口，屏蔽不同服务商的差异
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, List


class BaseLetterAdapter(ABC):
    """
    实体信件适配器抽象基类
    
    所有信件服务适配器（Lob）都需要实现这个接口
    这样可以保证不同服务商的调用方式一致
    """
    
    def __init__(self, api_key: str):
        """
        初始化信件适配器
        
        参数:
            api_key: API Key（用于认证）
        """
        self.api_key = api_key

    @abstractmethod
    def send_letter(
        self,
        to_address: Dict,
        from_address: Dict,
        content: str,
        description: Optional[str] = None
    ) -> dict:
        """
        发送实体信件
        
        参数:
            to_address: 收件人地址，格式：
                {
                    "name": "收件人姓名",
                    "street": "街道地址",
                    "city": "城市",
                    "state": "州/省",
                    "zip": "邮编",
                    "country": "国家"  # 可选，默认 "US"
                }
            from_address: 发件人地址（格式同 to_address）
            content: 信件内容（HTML 或文本）
            description: 信件描述（可选，用于内部记录）
        
        返回:
            {
                "success": bool,
                "letter_id": str,      # 信件ID（用于后续查询）
                "status": str,          # 状态（如 "created", "sent"）
                "estimated_delivery_date": str,  # 预计送达日期（可选）
                "error": str
            }
        """
        pass

    @abstractmethod
    def get_letter_status(
        self,
        letter_id: str
    ) -> dict:
        """
        查询信件状态
        
        参数:
            letter_id: 信件ID（send_letter 返回的）
        
        返回:
            {
                "success": bool,
                "status": str,          # 当前状态
                "letter_id": str,
                "tracking_number": str,  # 追踪号（可选）
                "error": str
            }
        """
        pass

    @abstractmethod
    def cancel_letter(
        self,
        letter_id: str
    ) -> dict:
        """
        取消信件（如果还未发送）
        
        参数:
            letter_id: 信件ID
        
        返回:
            {
                "success": bool,
                "letter_id": str,
                "error": str
            }
        """
        pass

