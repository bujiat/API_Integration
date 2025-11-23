from typing import Optional, List
from msal import ConfidentialClientApplication
import requests
import base64
import os

from core.base_email import BaseEmailAdapter

class MicrosoftGraphAdapter(BaseEmailAdapter): 
    def __init__(
        self,
        api_key: str,  # client_secret
        from_email: str,
        client_id: str,
        tenant_id: str
    ):
        """
        Parameters:
            api_key: client_secret
            from_email: 
            client_id: app ID
            tenant_id: 
        """
        super().__init__(api_key, from_email)
        
        self.client_id = client_id
        self.tenant_id = tenant_id
        
        self.app = ConfidentialClientApplication(
            client_id=client_id,
            client_credential=api_key,
            authority=f"https://login.microsoftonline.com/{tenant_id}"
        )
        
        self.graph_url = "https://graph.microsoft.com/v1.0"
        self._access_token = None
    
    def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        
        result = self.app.acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"]
        )
        
        if "access_token" in result:
            self._access_token = result["access_token"]
            return self._access_token
        else:
            raise Exception(f"Failed to obtain access token: {result.get('error_description')}")
    def send(
        self,
        to: str,
        subject: str,
        content: str,
        content_type: str = "text",
        attachments: Optional[List[str]] = None
    ) -> dict:
        try:
            access_token = self._get_access_token()
            
            message = {
                "message": {
                    "subject": subject,
                    "body": {
                        "contentType": "text" if content_type == "text" else "html",
                        "content": content
                    },
                    "toRecipients": [
                        {
                            "emailAddress": {
                                "address": to
                            }
                        }
                    ]
                }
            }
            
            if attachments:
                message["message"]["attachments"] = []
                for file_path in attachments:
                    attachment = self._create_attachment(file_path)
                    message["message"]["attachments"].append(attachment)

            user_id = self.from_email
            
            response = requests.post(
                f"{self.graph_url}/users/{user_id}/sendMail",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                },
                json=message
            )
            
            response.raise_for_status()
            
            return {
                "success": True,
                "message_id": None,  # The Graph API does not return message IDs (they need to be queried separately).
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
    def _create_attachment(self, file_path: str) -> dict:
        """
        create Microsoft Graph attachment object
        """
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        encoded_file = base64.b64encode(file_data).decode()
        filename = os.path.basename(file_path)
        attachment = {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": filename,
            "contentBytes": encoded_file
        }
        
        return attachment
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