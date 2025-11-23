from typing import Optional, List
import requests
import os

from core.base_email import BaseEmailAdapter

class MailgunAdapter(BaseEmailAdapter): 
    def __init__(self, api_key: str, from_email: str, domain: str = None):
        super().__init__(api_key, from_email)
        
        if domain:
            self.domain = domain
        else:
            self.domain = from_email.split('@')[1]
        self.api_url = f"https://api.mailgun.net/v3/{self.domain}/messages"
    def send(
        self,
        to: str,
        subject: str,
        content: str,
        content_type: str = "text",
        attachments: Optional[List[str]] = None
    ) -> dict:
        try:
            data = {
                "from": self.from_email,      
                "to": to,                    
                "subject": subject,           
            }
            
            if content_type == "text":
                data["text"] = content 
            else:
                data["html"] = content  
            files = []
            if attachments:
                for file_path in attachments:
                    with open(file_path, 'rb') as f:
                        files.append(('attachment', (os.path.basename(file_path), f.read())))
            response = requests.post(
                self.api_url,
                auth=("api", self.api_key), 
                data=data,
                files=files if files else None
            )
            
            response.raise_for_status()  
            result = response.json()
            
            return {
                "success": True,
                "message_id": result.get("id", ""),
                "status_code": response.status_code,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "message_id": None,
                "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                "error": str(e)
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
        try:
            data = {
                "from": self.from_email,
                "to": recipients,  
                "subject": subject,
            }
            
            if content_type == "text":
                data["text"] = content
            else:
                data["html"] = content
            
            response = requests.post(
                self.api_url,
                auth=("api", self.api_key),
                data=data
            )
            
            response.raise_for_status()
            result = response.json()
            
            results = []
            for recipient in recipients:
                results.append({
                    "recipient": recipient,
                    "success": True,
                    "message_id": result.get("id"),
                    "error": None
                })
            
            return {
                "success": len(recipients),
                "failed": 0,
                "results": results
            }
            
        except Exception as e:
            results = []
            for recipient in recipients:
                results.append({
                    "recipient": recipient,
                    "success": False,
                    "message_id": None,
                    "error": str(e)
                })
            
            return {
                "success": 0,
                "failed": len(recipients),
                "results": results
            }