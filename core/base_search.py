""" 
搜索适配器抽象基类
定义统一的搜索接口，屏蔽不同服务商的差异
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, List


class BaseSearchAdapter(ABC):
    """
    搜索适配器抽象基类
    
    所有搜索服务适配器（Google Search）都需要实现这个接口
    这样可以保证不同服务商的调用方式一致
    """
    
    def __init__(self, api_key: str, search_engine_id: Optional[str] = None):
        """
        初始化搜索适配器
        
        参数:
            api_key: API Key（用于认证）
            search_engine_id: 搜索引擎 ID（某些服务商需要，如 Google）
        """
        self.api_key = api_key
        self.search_engine_id = search_engine_id

    @abstractmethod
    def search(
        self,
        query: str,
        num_results: int = 10,
        language: Optional[str] = None,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        执行搜索
        
        参数:
            query: 搜索查询（关键词）
            num_results: 返回结果数量（默认 10）
            language: 语言限制（可选，如 "zh-CN", "en"）
            safe_search: 安全搜索（可选，"active" 或 "off"）
        
        返回:
            {
                "success": bool,
                "query": str,              # 搜索查询
                "total_results": str,      # 总结果数（字符串格式）
                "results": List[Dict],     # 搜索结果列表，每个结果包含：
                    # {
                    #     "title": str,        # 标题
                    #     "link": str,         # URL
                    #     "snippet": str,      # 摘要
                    #     "displayLink": str,  # 显示域名
                    #     "htmlTitle": str,    # HTML 格式标题（可选）
                    #     "htmlSnippet": str   # HTML 格式摘要（可选）
                    # }
                "error": str
            }
        """
        pass

    @abstractmethod
    def search_images(
        self,
        query: str,
        num_results: int = 10,
        safe_search: Optional[str] = None
    ) -> dict:
        """
        搜索图片
        
        参数:
            query: 搜索查询（关键词）
            num_results: 返回结果数量（默认 10）
            safe_search: 安全搜索（可选）
        
        返回:
            {
                "success": bool,
                "query": str,
                "total_results": str,
                "results": List[Dict],     # 图片结果列表，每个结果包含：
                    # {
                    #     "title": str,
                    #     "link": str,         # 图片 URL
                    #     "displayLink": str,
                    #     "image": {           # 图片信息
                    #         "contextLink": str,  # 来源页面
                    #         "height": int,        # 高度
                    #         "width": int,         # 宽度
                    #         "thumbnailLink": str, # 缩略图 URL
                    #         "thumbnailHeight": int,
                    #         "thumbnailWidth": int
                    #     }
                    # }
                "error": str
            }
        """
        pass

