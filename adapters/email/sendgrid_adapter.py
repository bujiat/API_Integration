from typing import Optional, List
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, Attachment
import base64
import os
from core.base_email import BaseEmailAdapter


class SendGridAdapter(BaseEmailAdapter):
    def __init__(self, api_key:str, from_email: str):
        super().__init__(api_key, from_email)
        self.client = SendGridAPIClient(api_key = api_key)
    def _create_attachment(self, file_path: str) -> Attachment:
        with open(file_path, 'rb') as f:
            file_data = f.read()
        encoded_file = base64.b64encode(file_data).decode()
        filename = os.path.basename(file_path)

        attachment = Attachment()
        attachment.file_content = encoded_file
        attachment.file_name = filename
        attachment.file_type = "application/octet-stream"
        attachment.disposition = "attachment"
        return attachment
    
    def send(
        self,
        to: str,
        subject: str,
        content: str,
        content_type: str = "text",
        attachments: Optional[List[str]] = None
    ) -> dict:
        try:
            # 清理和验证邮箱地址
            # 去除首尾空格，如果包含多个值，只取第一个
            to = to.strip().split()[0] if to.strip() else to.strip()
            
            # 验证邮箱格式（简单验证）
            if not to or "@" not in to:
                raise ValueError(f"无效的邮箱地址: {to}")
            
            # 创建Email和To对象
            from_email_obj = Email(self.from_email)
            to_email_obj = To(to)
            
            # 创建邮件内容
            if content_type == "text":
                mail_content = Content("text/plain", content)
            else:
                mail_content = Content("text/html", content)
            
            # 创建Mail对象（使用位置参数，这是SendGrid的标准方式）
            message = Mail(
                from_email_obj,  # from_email (位置参数1)
                to_email_obj,    # to_emails (位置参数2)
                subject,         # subject (位置参数3)
                mail_content      # content (位置参数4)
            )
            if attachments:
                for file_path in attachments:
                    attachment = self._create_attachment(file_path)
                    message.add_attachment(attachment)
            response = self.client.send(message)
            return {
                "success": True,
                "message_id": response.headers.get("X-Message-Id", ""),
                "status_code": response.status_code,
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "message_id": None,
                "status_code": None,
                "error": str(e)
            }
        
    def send_batch( 
            self,
            recipients: List[str],
            subject: str,
            content: str,
            content_type: str = "text"
    ) -> dict:
        results = []    
        success_count = 0
        failed_count = 0
        for recipient in recipients:
            result = self.send(
                to=recipient,
                subject=subject,
                content=content,
                content_type=content_type
            )
            results.append({
                "recipient": recipient,
                "success": result["success"],
                "message_id": result.get("message_id"),
                "error": result.get("error")
            })
            if result["success"]:
                success_count += 1
            else:
                failed_count += 1
        return {
            "success": success_count,
            "failed": failed_count,
            "results": results
        }

      

       




