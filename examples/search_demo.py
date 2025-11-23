"""
搜索服务测试脚本

演示如何使用 SearchApiManager 进行搜索操作：
1. 网页搜索
2. 图片搜索

支持的服务商：
- Google Custom Search API
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.search_api_manager import SearchApiManager


def test_web_search(manager: SearchApiManager, query: str, num_results: int = 10):
    """测试网页搜索"""
    print("\n" + "=" * 50)
    print("测试：网页搜索")
    print("=" * 50)
    
    print(f"[信息] 搜索查询: {query}")
    print(f"[信息] 结果数量: {num_results}")
    
    result = manager.search(
        query=query,
        num_results=num_results,
        language="zh-CN",  # 中文搜索
        safe_search="active"  # 启用安全搜索
    )
    
    if result.get("success"):
        print(f"[成功] 搜索成功")
        print(f"       总结果数: {result.get('total_results')}")
        print(f"       返回结果数: {len(result.get('results', []))}")
        print("\n搜索结果:")
        for i, item in enumerate(result.get("results", [])[:5], 1):  # 只显示前5个
            print(f"\n  {i}. {item.get('title', '无标题')}")
            print(f"     URL: {item.get('link', '')}")
            print(f"     摘要: {item.get('snippet', '无摘要')[:100]}...")
        return True
    else:
        print(f"[失败] 搜索失败: {result.get('error')}")
        return False


def test_image_search(manager: SearchApiManager, query: str, num_results: int = 10):
    """测试图片搜索"""
    print("\n" + "=" * 50)
    print("测试：图片搜索")
    print("=" * 50)
    
    print(f"[信息] 搜索查询: {query}")
    print(f"[信息] 结果数量: {num_results}")
    
    result = manager.search_images(
        query=query,
        num_results=num_results,
        safe_search="active"
    )
    
    if result.get("success"):
        print(f"[成功] 搜索成功")
        print(f"       总结果数: {result.get('total_results')}")
        print(f"       返回结果数: {len(result.get('results', []))}")
        print("\n搜索结果:")
        for i, item in enumerate(result.get("results", [])[:3], 1):  # 只显示前3个
            print(f"\n  {i}. {item.get('title', '无标题')}")
            print(f"     图片 URL: {item.get('link', '')}")
            image_info = item.get('image', {})
            if image_info:
                print(f"     尺寸: {image_info.get('width', 0)} x {image_info.get('height', 0)}")
                print(f"     缩略图: {image_info.get('thumbnailLink', '')}")
        return True
    else:
        print(f"[失败] 搜索失败: {result.get('error')}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("搜索服务测试")
    print("=" * 60)
    
    # 1. 创建管理器（自动从配置文件读取配置）
    try:
        manager = SearchApiManager()
        print("[信息] 搜索 API 管理器创建成功")
    except Exception as e:
        print(f"[错误] 创建管理器失败: {e}")
        print("\n提示：请确保已配置以下内容：")
        print("  1. 在 config/api_config.yaml 中配置 search 部分")
        print("  2. 设置环境变量 GOOGLE_API_KEY 和 GOOGLE_SEARCH_ENGINE_ID")
        print("  3. 或在 Vault 中存储密钥")
        return
    
    # 2. 测试网页搜索
    test_web_search(manager, "Python 教程", num_results=5)
    
    # 3. 测试图片搜索
    test_image_search(manager, "Python logo", num_results=5)
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
    
    print("\n提示：")
    print("  - Google Custom Search API 免费版每天限制 100 次请求")
    print("  - 每次搜索最多返回 10 条结果")
    print("  - 如需更多结果，需要实现分页功能")


if __name__ == "__main__":
    main()

