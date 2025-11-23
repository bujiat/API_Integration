"""
Lob.com 适配器实现

Lob.com 是一个实体信件服务，可以发送实体邮件、明信片等
API 地址: https://api.lob.com/v1

核心功能：
1. 发送实体信件
2. 查询信件状态
3. 取消信件（如果还未发送）

核心概念：
- Letter: 实体信件
- Address: 地址（发件人和收件人）
- HTML/Text Content: 信件内容
"""

import requests
from typing import Optional, Dict
from core.base_letter import BaseLetterAdapter


class LobAdapter(BaseLetterAdapter):
    """
    Lob.com 实体信件适配器
    
    实现原理：
    - 使用 Lob.com REST API v1
    - 认证方式：Basic Auth（API Key）
    - 支持发送实体信件、明信片等
    """
    
    def __init__(self, api_key: str):
        """
        初始化 Lob 适配器
        
        参数:
            api_key: Lob API Key
        """
        super().__init__(api_key)
        
        # Lob API 基础URL
        self.base_url = "https://api.lob.com/v1"
        
        # 设置请求头（Basic Auth）
        # Lob 使用 Basic Auth，格式：Authorization: Basic base64(api_key:)
        import base64
        auth_string = f"{self.api_key}:"
        auth_bytes = auth_string.encode('utf-8')
        auth_base64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        self.headers = {
            "Authorization": f"Basic {auth_base64}",
            "Content-Type": "application/json"
        }
    
    def _validate_address(self, address: Dict) -> Dict:
        """
        验证和格式化地址
        
        参数:
            address: 地址字典（统一格式）
                {
                    "name": "姓名",
                    "street": "街道地址",
                    "city": "城市",
                    "state": "州/省",
                    "zip": "邮编",
                    "country": "国家"  # 可选
                }
        
        返回:
            格式化后的地址字典（符合 Lob API 要求）
                {
                    "name": "姓名",
                    "address_line1": "街道地址",
                    "address_city": "城市",
                    "address_state": "州/省",
                    "address_zip": "邮编",
                    "address_country": "国家"
                }
        """
        # Lob API 要求的地址格式（字段名不同）
        formatted_address = {
            "name": address.get("name", ""),
            "address_line1": address.get("street", ""),
            "address_city": address.get("city", ""),
            "address_state": address.get("state", ""),
            "address_zip": address.get("zip", ""),
            "address_country": address.get("country", "US")  # 默认美国
        }
        
        # 验证必填字段
        required_fields = ["name", "address_line1", "address_city", "address_state", "address_zip"]
        missing_fields = [field for field in required_fields if not formatted_address.get(field)]
        
        if missing_fields:
            raise ValueError(f"地址缺少必填字段: {', '.join(missing_fields)}")
        
        return formatted_address
    
    def send_letter(
        self,
        to_address: Dict,
        from_address: Dict,
        content: str,
        description: Optional[str] = None
    ) -> dict:
        """
        发送实体信件
        
        实现原理：
        1. 验证和格式化地址
        2. 构建信件请求数据
        3. 调用 Lob API: POST /v1/letters
        4. 返回信件ID和状态
        
        Lob 信件类型：
        - Letter: 标准信件（A4 纸）
        - Postcard: 明信片
        """
        try:
            # 步骤 1: 验证和格式化地址
            formatted_to = self._validate_address(to_address)
            formatted_from = self._validate_address(from_address)
            
            # 步骤 2: 构建请求数据
            # Lob API 的 file 参数可以是 HTML 字符串或 URL
            # 这里使用 HTML 字符串
            letter_data = {
                "to": formatted_to,
                "from": formatted_from,
                "file": content,  # HTML 内容（字符串）
                "description": description or "实体信件"
            }
            
            # 步骤 3: 发送请求
            # API: POST /v1/letters
            api_url = f"{self.base_url}/letters"
            
            response = requests.post(
                api_url,
                headers=self.headers,
                json=letter_data
            )
            
            # 步骤 4: 处理响应
            if response.status_code not in [200, 201]:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error", {}).get("message", response.text)
                except:
                    pass
                
                if response.status_code == 401:
                    return {
                        "success": False,
                        "letter_id": None,
                        "status": None,
                        "estimated_delivery_date": None,
                        "error": f"API Key 无效: {error_msg}"
                    }
                elif response.status_code == 422:
                    return {
                        "success": False,
                        "letter_id": None,
                        "status": None,
                        "estimated_delivery_date": None,
                        "error": f"地址验证失败: {error_msg}"
                    }
                else:
                    return {
                        "success": False,
                        "letter_id": None,
                        "status": None,
                        "estimated_delivery_date": None,
                        "error": f"发送信件失败 (状态码: {response.status_code}): {error_msg}"
                    }
            
            # 解析成功响应
            letter_info = response.json()
            letter_id = letter_info.get("id")
            status = letter_info.get("status")
            estimated_delivery_date = letter_info.get("expected_delivery_date")
            
            return {
                "success": True,
                "letter_id": letter_id,
                "status": status,  # "created", "rendered", "mailed" 等
                "estimated_delivery_date": estimated_delivery_date,
                "error": None
            }
            
        except ValueError as e:
            return {
                "success": False,
                "letter_id": None,
                "status": None,
                "estimated_delivery_date": None,
                "error": f"地址验证失败: {str(e)}"
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "letter_id": None,
                "status": None,
                "estimated_delivery_date": None,
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "letter_id": None,
                "status": None,
                "estimated_delivery_date": None,
                "error": f"发送信件失败: {str(e)}"
            }
    
    def get_letter_status(
        self,
        letter_id: str
    ) -> dict:
        """
        查询信件状态
        
        实现原理：
        - 调用 Lob API: GET /v1/letters/{letter_id}
        - 解析返回的信件状态信息
        
        Lob 状态值：
        - "created": 已创建
        - "rendered": 已渲染
        - "mailed": 已邮寄
        - "in_transit": 运输中
        - "delivered": 已送达
        - "returned": 已退回
        """
        try:
            # API: GET /v1/letters/{letter_id}
            api_url = f"{self.base_url}/letters/{letter_id}"
            
            response = requests.get(
                api_url,
                headers=self.headers
            )
            
            if response.status_code != 200:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error", {}).get("message", response.text)
                except:
                    pass
                
                if response.status_code == 404:
                    return {
                        "success": False,
                        "status": None,
                        "letter_id": letter_id,
                        "tracking_number": None,
                        "error": f"信件不存在: {letter_id}"
                    }
                else:
                    return {
                        "success": False,
                        "status": None,
                        "letter_id": letter_id,
                        "tracking_number": None,
                        "error": f"查询状态失败 (状态码: {response.status_code}): {error_msg}"
                    }
            
            # 解析响应
            letter_info = response.json()
            status = letter_info.get("status")
            tracking_number = letter_info.get("tracking_number")
            
            return {
                "success": True,
                "status": status,
                "letter_id": letter_id,
                "tracking_number": tracking_number,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "status": None,
                "letter_id": letter_id,
                "tracking_number": None,
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "status": None,
                "letter_id": letter_id,
                "tracking_number": None,
                "error": f"查询状态失败: {str(e)}"
            }
    
    def cancel_letter(
        self,
        letter_id: str
    ) -> dict:
        """
        取消信件（如果还未发送）
        
        实现原理：
        - 调用 Lob API: DELETE /v1/letters/{letter_id}
        - 只有状态为 "created" 的信件才能取消
        """
        try:
            # API: DELETE /v1/letters/{letter_id}
            api_url = f"{self.base_url}/letters/{letter_id}"
            
            response = requests.delete(
                api_url,
                headers=self.headers
            )
            
            if response.status_code not in [200, 204]:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error", {}).get("message", response.text)
                except:
                    pass
                
                if response.status_code == 404:
                    return {
                        "success": False,
                        "letter_id": letter_id,
                        "error": f"信件不存在: {letter_id}"
                    }
                elif response.status_code == 422:
                    return {
                        "success": False,
                        "letter_id": letter_id,
                        "error": f"无法取消信件（可能已经发送）: {error_msg}"
                    }
                else:
                    return {
                        "success": False,
                        "letter_id": letter_id,
                        "error": f"取消信件失败 (状态码: {response.status_code}): {error_msg}"
                    }
            
            return {
                "success": True,
                "letter_id": letter_id,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "letter_id": letter_id,
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "letter_id": letter_id,
                "error": f"取消信件失败: {str(e)}"
            }

