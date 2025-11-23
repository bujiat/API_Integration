"""
Google Custom Search API 适配器实现

Google Custom Search API 是 Google 提供的自定义搜索服务
API 地址: https://www.googleapis.com/customsearch/v1

核心功能：
1. 网页搜索
2. 图片搜索
3. 支持分页
4. 支持语言和安全搜索过滤
"""

import requests
from typing import Optional, Dict, List
from core.base_search import BaseSearchAdapter


class GoogleSearchAdapter(BaseSearchAdapter):
    """
    Google Custom Search API 适配器
    
    实现原理：
    - 使用 Google Custom Search API v1
    - 认证方式：API Key
    - 需要 Search Engine ID (CX)
    - 支持网页搜索和图片搜索
    """
    
    def __init__(self, api_key: str, search_engine_id: Optional[str] = None):
        """
        初始化 Google Search 适配器
        
        参数:
            api_key: Google API Key
            search_engine_id: Custom Search Engine ID (CX)
        """
        super().__init__(api_key, search_engine_id)
        
        if not search_engine_id:
            raise ValueError("Google Search 需要 search_engine_id 参数")
        
        # API 基础 URL
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        
        # 存储 API Key 和 Search Engine ID
        self.api_key = api_key
        self.search_engine_id = search_engine_id
    
    def search(
        self,
        query: str,
        num_results: int = 10,
        language: Optional[str] = None,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        执行网页搜索
        
        实现原理：
        1. 构建请求参数（API Key, CX, 查询等）
        2. 发送 HTTP GET 请求
        3. 解析 JSON 响应
        4. 提取搜索结果并格式化返回
        
        Google Search API 限制：
        - 每次最多返回 10 条结果
        - 如需更多结果，需要使用分页（start 参数）
        """
        try:
            # 验证参数
            if not query or not query.strip():
                return {
                    "success": False,
                    "query": query,
                    "total_results": "0",
                    "results": [],
                    "error": "搜索查询不能为空"
                }
            
            # 限制结果数量（Google API 每次最多 10 条）
            num_results = min(max(1, num_results), 10)
            
            # 构建请求参数
            params = {
                "key": self.api_key,
                "cx": self.search_engine_id,
                "q": query.strip(),
                "num": num_results
            }
            
            # 添加可选参数
            if language:
                params["lr"] = f"lang_{language}"  # 语言限制
            
            if safe_search:
                params["safe"] = safe_search  # "active" 或 "off"
            
            # 发送请求
            response = requests.get(self.base_url, params=params)
            
            # 检查 HTTP 状态码
            if response.status_code != 200:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error", {}).get("message", response.text)
                except:
                    pass
                
                if response.status_code == 403:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": f"API Key 无效或配额用完: {error_msg}"
                    }
                elif response.status_code == 429:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": "请求频率过高，请稍后重试"
                    }
                else:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": f"HTTP 错误 ({response.status_code}): {error_msg}"
                    }
            
            # 解析 JSON 响应
            data = response.json()
            
            # 提取搜索结果
            items = data.get("items", [])
            
            # 格式化结果
            formatted_results = []
            for item in items:
                formatted_results.append({
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                    "displayLink": item.get("displayLink", ""),
                    "htmlTitle": item.get("htmlTitle", ""),
                    "htmlSnippet": item.get("htmlSnippet", "")
                })
            
            # 获取总结果数
            search_info = data.get("searchInformation", {})
            total_results = search_info.get("totalResults", "0")
            
            return {
                "success": True,
                "query": query,
                "total_results": total_results,
                "results": formatted_results,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"搜索失败: {str(e)}"
            }
    
    def search_images(
        self,
        query: str,
        num_results: int = 10,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        搜索图片
        
        实现原理：
        - 与网页搜索类似，但设置 searchType=image
        - 返回的结果包含图片相关信息（尺寸、缩略图等）
        """
        try:
            # 验证参数
            if not query or not query.strip():
                return {
                    "success": False,
                    "query": query,
                    "total_results": "0",
                    "results": [],
                    "error": "搜索查询不能为空"
                }
            
            # 限制结果数量
            num_results = min(max(1, num_results), 10)
            
            # 构建请求参数
            params = {
                "key": self.api_key,
                "cx": self.search_engine_id,
                "q": query.strip(),
                "num": num_results,
                "searchType": "image"  # 指定搜索类型为图片
            }
            
            # 添加可选参数
            if safe_search:
                params["safe"] = safe_search
            
            # 发送请求
            response = requests.get(self.base_url, params=params)
            
            # 检查 HTTP 状态码
            if response.status_code != 200:
                error_msg = response.text
                try:
                    error_json = response.json()
                    error_msg = error_json.get("error", {}).get("message", response.text)
                except:
                    pass
                
                if response.status_code == 403:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": f"API Key 无效或配额用完: {error_msg}"
                    }
                elif response.status_code == 429:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": "请求频率过高，请稍后重试"
                    }
                else:
                    return {
                        "success": False,
                        "query": query,
                        "total_results": "0",
                        "results": [],
                        "error": f"HTTP 错误 ({response.status_code}): {error_msg}"
                    }
            
            # 解析 JSON 响应
            data = response.json()
            
            # 提取搜索结果
            items = data.get("items", [])
            
            # 格式化结果
            formatted_results = []
            for item in items:
                # 提取图片信息
                image_info = item.get("image", {})
                
                formatted_results.append({
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),  # 图片 URL
                    "displayLink": item.get("displayLink", ""),
                    "image": {
                        "contextLink": image_info.get("contextLink", ""),  # 来源页面
                        "height": image_info.get("height", 0),
                        "width": image_info.get("width", 0),
                        "thumbnailLink": image_info.get("thumbnailLink", ""),  # 缩略图
                        "thumbnailHeight": image_info.get("thumbnailHeight", 0),
                        "thumbnailWidth": image_info.get("thumbnailWidth", 0)
                    }
                })
            
            # 获取总结果数
            search_info = data.get("searchInformation", {})
            total_results = search_info.get("totalResults", "0")
            
            return {
                "success": True,
                "query": query,
                "total_results": total_results,
                "results": formatted_results,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"网络错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "query": query,
                "total_results": "0",
                "results": [],
                "error": f"搜索失败: {str(e)}"
            }

