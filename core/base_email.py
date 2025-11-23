""" 
Email Adapter Abstract Base Class
"""
from abc import ABC, abstractmethod
from typing import Optional, List

class BaseEmailAdapter(ABC):
    def __init__(self, api_key:str, from_email: str):
        self.api_key = api_key
        self.from_email = from_email

    @abstractmethod
    def send(
        self,
        to: str,
        subject: str,
        content: str,
        content_type: str="text",
        attachments: Optional[List[str]] = None
    ) -> dict:
        """
        Parameters:
            to: Recipient's email address
            subject: Email subject
            content: Email content (text or HTML)
            content_type: Content type, "text" or "html", default is "text"
            attachments: List of attachment file paths, optional

        Return:
            dict: A dictionary containing the sending result
                {
                    "success": bool,      # Whether it was successful
                    "message_id": str,    # Email ID (if successful)
                    "error": str          # Error message (if failed)
                }
        """
        pass

    @abstractmethod
    def send_batch(
        self,
        recipients: List[str],
        subject: str,
        content: str,
        content_type: str="text"
    ) -> dict:
        pass



