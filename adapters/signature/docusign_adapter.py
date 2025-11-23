"""
DocuSign 适配器实现

DocuSign 是一个功能强大的电子签名服务，使用 OAuth 2.0 认证
API 地址: 
- 演示环境: https://demo.docusign.net/restapi
- 生产环境: https://na1.docusign.net/restapi (北美)

认证方式：
1. OAuth 2.0（推荐）：需要 client_id, client_secret, authorization_code
2. Access Token（简化版）：直接使用已获取的 Access Token

工作原理：
1. 使用 Access Token 认证
2. 自动获取 Account ID（如果未提供）
3. 创建信封并设置签名位置
4. 支持灵活的签名位置配置
"""

import requests
import base64
import os
from urllib.parse import urlencode
from typing import List, Dict, Optional, Tuple
from core.base_signature import BaseSignatureAdapter


class DocuSignAdapter(BaseSignatureAdapter):
    """
    DocuSign 电子签名适配器
    
    实现原理：
    - 使用 DocuSign REST API v2.1
    - 认证方式：Bearer Token（OAuth 2.0 Access Token）
    - 支持自动获取 Account ID
    - 支持灵活的签名位置配置
    """
    
    def __init__(
        self, 
        api_key: str, 
        account_id: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        """
        初始化 DocuSign 适配器
        
        参数:
            api_key: Access Token（OAuth 2.0 Token）
            account_id: 账户ID（可选，如果未提供会自动获取）
            base_url: API 基础URL（可选，默认演示环境）
        """
        super().__init__(api_key, account_id)
        
        # DocuSign API 基础URL
        # 演示环境：https://demo.docusign.net/restapi
        # 生产环境：https://na1.docusign.net/restapi（或根据账户位置）
        self.base_url = base_url or "https://demo.docusign.net/restapi"
        
        # 设置请求头
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        # 如果未提供 account_id，尝试自动获取
        if not account_id:
            account_info = self._get_account_info()
            if account_info:
                self.account_id = account_info.get("account_id")
                print(f"[信息] 自动获取 Account ID: {self.account_id}")
            else:
                raise ValueError("无法自动获取 Account ID，请手动提供 account_id 参数")
        else:
            self.account_id = account_id
    
    @staticmethod
    def get_oauth_token(
        client_id: str,
        client_secret: str,
        authorization_code: str,
        redirect_uri: str,
        base_url: Optional[str] = None
    ) -> Dict:
        """
        获取 OAuth 2.0 Access Token（静态方法）
        
        使用场景：
        - 用户首次授权时，使用 Authorization Code 交换 Access Token
        - 生产环境需要完整的 OAuth 2.0 流程
        
        OAuth 2.0 流程：
        1. 用户访问授权页面（需要用户手动操作）
        2. 用户同意授权，获得 Authorization Code
        3. 使用 Authorization Code 交换 Access Token（本方法）
        4. 使用 Access Token 调用 API（DocuSignAdapter 初始化时使用）
        
        参数:
            client_id: DocuSign 应用 ID（Integration Key）
            client_secret: DocuSign 应用密钥
            authorization_code: 授权码（从授权回调 URL 中获取）
            redirect_uri: 重定向 URI（必须与注册应用时的一致）
            base_url: API 基础 URL（可选，默认演示环境）
        
        返回:
            {
                "access_token": str,      # Access Token（用于 API 调用）
                "token_type": str,        # 通常是 "Bearer"
                "expires_in": int,        # 过期时间（秒）
                "refresh_token": str,     # Refresh Token（用于刷新 Access Token）
                "account_id": str,        # 账户 ID（自动获取）
                "base_uri": str           # API 基础 URI
            }
        
        使用示例：
        ```python
        token_info = DocuSignAdapter.get_oauth_token(
            client_id="your_client_id",
            client_secret="your_client_secret",
            authorization_code="code_from_callback",
            redirect_uri="https://your-app.com/callback"
        )
        
        adapter = DocuSignAdapter(
            api_key=token_info["access_token"],
            account_id=token_info["account_id"]
        )
        ```
        """
        base_url = base_url or "https://demo.docusign.net/restapi"
        
        # OAuth 2.0 Token 端点
        token_url = f"{base_url}/oauth/token"
        
        # 准备请求数据
        data = {
            "grant_type": "authorization_code",
            "code": authorization_code,
            "redirect_uri": redirect_uri
        }
        
        # 使用 Basic Auth（client_id:client_secret）
        auth = (client_id, client_secret)
        
        try:
            response = requests.post(token_url, data=data, auth=auth)
            
            if response.status_code != 200:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error_description", error_json.get("error", response.text))
                except:
                    pass
                
                raise Exception(f"获取 Access Token 失败 (状态码: {response.status_code}): {error_msg}")
            
            token_data = response.json()
            
            # 获取账户信息（从 token 中解析）
            access_token = token_data.get("access_token")
            
            # 获取账户信息需要单独调用 API
            # 这里简化处理，用户需要手动调用 _get_account_info 或初始化时自动获取
            account_id = token_data.get("account_id")  # 可能为空，需要通过 userinfo API 获取
            
            return {
                "access_token": access_token,
                "token_type": token_data.get("token_type", "Bearer"),
                "expires_in": token_data.get("expires_in", 3600),
                "refresh_token": token_data.get("refresh_token"),
                "account_id": account_id,  # 可能为空
                "base_uri": token_data.get("base_uri", base_url)
            }
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"网络错误: {str(e)}")
        except Exception as e:
            raise Exception(f"获取 Access Token 失败: {str(e)}")
    
    @staticmethod
    def get_authorization_url(
        client_id: str,
        scopes: List[str],
        redirect_uri: str,
        state: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> str:
        """
        生成 OAuth 2.0 授权 URL（静态方法）
        
        使用场景：
        - 生成授权页面 URL
        - 用户访问此 URL 进行授权
        - 授权成功后，会重定向到 redirect_uri，并附带 authorization_code
        
        参数:
            client_id: DocuSign 应用 ID（Integration Key）
            scopes: 权限范围列表，例如：
                - "signature": 电子签名权限
                - "impersonation": 模拟用户权限
            redirect_uri: 重定向 URI（必须与注册应用时的一致）
            state: 状态参数（可选，用于防止 CSRF 攻击）
            base_url: API 基础 URL（可选，默认演示环境）
        
        返回:
            授权 URL（用户需要访问此 URL）
        
        使用示例：
        ```python
        auth_url = DocuSignAdapter.get_authorization_url(
            client_id="your_client_id",
            scopes=["signature", "impersonation"],
            redirect_uri="https://your-app.com/callback",
            state="random_state_string"
        )
        
        print(f"请访问以下 URL 进行授权: {auth_url}")
        # 用户访问后，会重定向到 redirect_uri?code=xxx&state=xxx
        ```
        """
        base_url = base_url or "https://demo.docusign.net"
        auth_base_url = base_url.replace("/restapi", "")  # 授权端点在根域名
        
        # OAuth 2.0 授权端点
        auth_url = f"{auth_base_url}/oauth/auth"
        
        # 构建查询参数
        params = {
            "response_type": "code",
            "client_id": client_id,
            "scope": " ".join(scopes),
            "redirect_uri": redirect_uri
        }
        
        if state:
            params["state"] = state
        
        # 构建完整 URL
        full_url = f"{auth_url}?{urlencode(params)}"
        
        return full_url
    
    def _get_account_info(self) -> Optional[Dict]:
        """
        自动获取账户信息（包括 Account ID）
        
        实现原理：
        - 调用 DocuSign API: GET /oauth/userinfo
        - 解析返回的账户信息
        - 返回第一个账户的 ID（通常用户只有一个账户）
        
        为什么需要这个？
        - DocuSign 的 API 调用需要 Account ID
        - 用户可能不知道自己的 Account ID
        - 通过 OAuth Token 可以自动获取
        """
        try:
            # API: GET /oauth/userinfo
            response = requests.get(
                f"{self.base_url}/oauth/userinfo",
                headers=self.headers
            )
            
            if response.status_code != 200:
                print(f"[警告] 无法获取账户信息: {response.text}")
                return None
            
            user_info = response.json()
            
            # 获取账户列表
            accounts = user_info.get("accounts", [])
            if not accounts:
                print("[警告] 账户列表为空")
                return None
            
            # 返回第一个账户（通常是默认账户）
            account = accounts[0]
            return {
                "account_id": account.get("account_id"),
                "account_name": account.get("account_name"),
                "base_uri": account.get("base_uri")  # 可能用于切换环境
            }
            
        except Exception as e:
            print(f"[警告] 获取账户信息失败: {e}")
            return None
    
    def _build_sign_here_tab(
        self,
        document_id: str = "1",
        page_number: int = 1,
        x_position: int = 100,
        y_position: int = 700,
        optional: bool = False
    ) -> Dict:
        """
        构建签名标签（Sign Here Tab）
        
        参数:
            document_id: 文档ID
            page_number: 页码（从1开始）
            x_position: X 坐标（像素）
            y_position: Y 坐标（像素）
            optional: 是否可选（签名人可以跳过）
        
        返回:
            DocuSign 签名标签定义
        """
        return {
            "documentId": document_id,
            "pageNumber": str(page_number),
            "xPosition": str(x_position),
            "yPosition": str(y_position),
            "optional": "false" if not optional else "true"
        }
    
    def create_envelope(
        self,
        document_path: str,
        signers: List[Dict],
        subject: str,
        email_message: str = "",
        carbon_copies: Optional[List[Dict]] = None
    ) -> dict:
        """
        创建签名信封
        
        DocuSign 实现步骤：
        1. 读取文档文件并编码为 Base64
        2. 构建信封定义（包含文档、签名人、签名位置）
        3. 创建信封（POST /v2.1/accounts/{accountId}/envelopes）
        4. 自动发送（创建时设置 status: "sent"）
        
        DocuSign 术语：
        - Envelope: 信封（包含一个或多个文档）
        - Signer: 签名人（需要在文档上签名）
        - Carbon Copy (CC): 抄送人（不需要签名，但会收到副本）
        - Tabs: 标签（签名位置、日期、姓名等）
        
        参数:
            document_path: 文档文件路径
            signers: 签名人列表
            subject: 邮件主题
            email_message: 邮件内容（可选）
            carbon_copies: 抄送人列表（可选），格式：
                [
                    {
                        "email": "cc@example.com",
                        "name": "抄送人姓名"
                    }
                ]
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
            
            # 编码为 Base64
            file_base64 = base64.b64encode(file_data).decode('utf-8')
            filename = os.path.basename(document_path)
            
            # 获取文件扩展名（DocuSign 需要）
            file_ext = os.path.splitext(filename)[1][1:].lower()  # 去掉点号并转小写
            
            # 验证文件格式（DocuSign 支持的格式）
            supported_formats = ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx"]
            if file_ext not in supported_formats:
                return {
                    "success": False,
                    "envelope_id": None,
                    "status": None,
                    "error": f"不支持的文件格式: {file_ext}。支持的格式: {', '.join(supported_formats)}"
                }
            
            # 步骤 2: 构建签名人列表（DocuSign 格式）
            signers_list = []
            
            for i, signer in enumerate(signers):
                signer_obj = {
                    "email": signer.get("email"),
                    "name": signer.get("name"),
                    "recipientId": str(i + 1),
                    "routingOrder": str(signer.get("routing_order", i + 1))  # 签名顺序
                }
                
                # 构建签名标签（Tabs）
                # 支持自定义签名位置，如果没有指定则使用默认位置
                tabs = {}
                
                # 签名位置配置（Sign Here Tab）
                if signer.get("sign_position"):
                    # 如果提供了自定义位置
                    position = signer.get("sign_position")
                    sign_here_tab = self._build_sign_here_tab(
                        document_id="1",
                        page_number=position.get("page_number", 1),
                        x_position=position.get("x_position", 100),
                        y_position=position.get("y_position", 700 - i * 50),
                        optional=position.get("optional", False)
                    )
                else:
                    # 默认位置：第一页，垂直排列
                    sign_here_tab = self._build_sign_here_tab(
                        document_id="1",
                        page_number=1,
                        x_position=100,
                        y_position=700 - i * 50,
                        optional=False
                    )
                
                tabs["signHereTabs"] = [sign_here_tab]
                
                # 可选：添加日期标签（Date Signed Tab）
                if signer.get("include_date", True):
                    tabs["dateSignedTabs"] = [
                        {
                            "documentId": "1",
                            "pageNumber": str(sign_here_tab["pageNumber"]),
                            "xPosition": str(int(sign_here_tab["xPosition"]) + 200),  # 在签名框右侧
                            "yPosition": sign_here_tab["yPosition"]
                        }
                    ]
                
                # 可选：添加姓名标签（Full Name Tab）
                if signer.get("include_name", False):
                    tabs["fullNameTabs"] = [
                        {
                            "documentId": "1",
                            "pageNumber": str(sign_here_tab["pageNumber"]),
                            "xPosition": str(int(sign_here_tab["xPosition"]) + 100),
                            "yPosition": str(int(sign_here_tab["yPosition"]) - 30)
                        }
                    ]
                
                signer_obj["tabs"] = tabs
                signers_list.append(signer_obj)
            
            # 步骤 3: 构建抄送人列表（可选）
            recipients = {
                "signers": signers_list
            }
            
            # 如果有抄送人，添加到 recipients
            if carbon_copies:
                cc_list = []
                for i, cc in enumerate(carbon_copies):
                    cc_obj = {
                        "email": cc.get("email"),
                        "name": cc.get("name"),
                        "recipientId": str(len(signers_list) + i + 1),  # ID 从签名人之后开始
                        "routingOrder": "999"  # 抄送人不需要签名，顺序设为最后
                    }
                    cc_list.append(cc_obj)
                
                recipients["carbonCopies"] = cc_list
            
            # 步骤 4: 构建信封定义
            envelope_definition = {
                "emailSubject": subject,
                "emailBlurb": email_message or f"请签署文档: {subject}",
                "status": "sent",  # 创建后立即发送
                "documents": [
                    {
                        "documentBase64": file_base64,
                        "name": filename,
                        "fileExtension": file_ext,  # 使用处理后的扩展名
                        "documentId": "1"
                    }
                ],
                "recipients": recipients
            }
            
            # 步骤 5: 创建信封
            # API: POST /v2.1/accounts/{accountId}/envelopes
            api_url = f"{self.base_url}/v2.1/accounts/{self.account_id}/envelopes"
            
            response = requests.post(
                api_url,
                headers=self.headers,
                json=envelope_definition
            )
            
            if response.status_code not in [200, 201]:
                # 尝试解析错误信息
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("message", error_json.get("error", response.text))
                except:
                    pass
                
                return {
                    "success": False,
                    "envelope_id": None,
                    "status": None,
                    "error": f"创建信封失败 (状态码: {response.status_code}): {error_msg}"
                }
            
            response_data = response.json()
            envelope_id = response_data.get("envelopeId")
            status = response_data.get("status")
            
            return {
                "success": True,
                "envelope_id": envelope_id,
                "status": status,  # "sent" 表示已发送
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
        
        DocuSign 状态值：
        - "created": 已创建
        - "sent": 已发送
        - "delivered": 已送达
        - "signed": 已签名（但可能还有其他签名人）
        - "completed": 已完成（所有签名人都已签名）
        - "declined": 已拒绝
        - "voided": 已作废
        """
        try:
            # API: GET /v2.1/accounts/{accountId}/envelopes/{envelopeId}
            api_url = f"{self.base_url}/v2.1/accounts/{self.account_id}/envelopes/{envelope_id}"
            
            response = requests.get(
                api_url,
                headers=self.headers
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "status": None,
                    "envelope_id": envelope_id,
                    "error": f"查询状态失败: {response.text}"
                }
            
            envelope_data = response.json()
            status = envelope_data.get("status")
            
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
        
        DocuSign 实现：
        - API: GET /v2.1/accounts/{accountId}/envelopes/{envelopeId}/documents/combined
        - 返回合并后的 PDF（包含所有签名）
        """
        try:
            # API: GET /v2.1/accounts/{accountId}/envelopes/{envelopeId}/documents/combined
            api_url = f"{self.base_url}/v2.1/accounts/{self.account_id}/envelopes/{envelope_id}/documents/combined"
            
            response = requests.get(
                api_url,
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

