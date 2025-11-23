"""
对象存储服务测试脚本

演示如何使用 StorageApiManager 进行对象存储操作：
1. 上传文件
2. 下载文件
3. 列出文件
4. 删除文件
5. 生成预签名 URL

支持的服务商：
- AWS S3
- MinIO（S3 兼容）
"""

import os
import sys
from pathlib import Path
from typing import Optional

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.storage_api_manager import StorageApiManager


def test_upload_file(manager: StorageApiManager, bucket_name: str, file_path: str):
    """测试上传文件"""
    print("\n" + "=" * 50)
    print("测试：上传文件")
    print("=" * 50)
    
    if not os.path.exists(file_path):
        print(f"[错误] 文件不存在: {file_path}")
        return None
    
    # 构建对象键（在存储桶中的路径）
    filename = os.path.basename(file_path)
    object_key = f"test/{filename}"
    
    print(f"[信息] 存储桶: {bucket_name}")
    print(f"[信息] 对象键: {object_key}")
    print(f"[信息] 本地文件: {file_path}")
    
    result = manager.upload_file(
        bucket_name=bucket_name,
        object_key=object_key,
        file_path=file_path,
        content_type="text/plain"  # 可选
    )
    
    if result.get("success"):
        print(f"[成功] 文件上传成功")
        print(f"       URL: {result.get('url')}")
        return object_key
    else:
        print(f"[失败] 文件上传失败: {result.get('error')}")
        return None


def test_download_file(manager: StorageApiManager, bucket_name: str, object_key: str, save_path: str):
    """测试下载文件"""
    print("\n" + "=" * 50)
    print("测试：下载文件")
    print("=" * 50)
    
    print(f"[信息] 存储桶: {bucket_name}")
    print(f"[信息] 对象键: {object_key}")
    print(f"[信息] 保存路径: {save_path}")
    
    result = manager.download_file(
        bucket_name=bucket_name,
        object_key=object_key,
        save_path=save_path
    )
    
    if result.get("success"):
        print(f"[成功] 文件下载成功")
        print(f"       保存路径: {result.get('file_path')}")
        return True
    else:
        print(f"[失败] 文件下载失败: {result.get('error')}")
        return False


def test_list_files(manager: StorageApiManager, bucket_name: str, prefix: Optional[str] = None):
    """测试列出文件"""
    print("\n" + "=" * 50)
    print("测试：列出文件")
    print("=" * 50)
    
    print(f"[信息] 存储桶: {bucket_name}")
    if prefix:
        print(f"[信息] 前缀: {prefix}")
    
    result = manager.list_files(
        bucket_name=bucket_name,
        prefix=prefix,
        max_keys=10  # 最多返回 10 个文件
    )
    
    if result.get("success"):
        files = result.get("files", [])
        print(f"[成功] 找到 {len(files)} 个文件:")
        for file in files:
            print(f"       - {file.get('key')} ({file.get('size')} 字节)")
        return True
    else:
        print(f"[失败] 列出文件失败: {result.get('error')}")
        return False


def test_delete_file(manager: StorageApiManager, bucket_name: str, object_key: str):
    """测试删除文件"""
    print("\n" + "=" * 50)
    print("测试：删除文件")
    print("=" * 50)
    
    print(f"[信息] 存储桶: {bucket_name}")
    print(f"[信息] 对象键: {object_key}")
    
    result = manager.delete_file(
        bucket_name=bucket_name,
        object_key=object_key
    )
    
    if result.get("success"):
        print(f"[成功] 文件删除成功")
        return True
    else:
        print(f"[失败] 文件删除失败: {result.get('error')}")
        return False


def test_get_file_url(manager: StorageApiManager, bucket_name: str, object_key: str):
    """测试生成预签名 URL"""
    print("\n" + "=" * 50)
    print("测试：生成预签名 URL")
    print("=" * 50)
    
    print(f"[信息] 存储桶: {bucket_name}")
    print(f"[信息] 对象键: {object_key}")
    print(f"[信息] 过期时间: 1 小时")
    
    result = manager.get_file_url(
        bucket_name=bucket_name,
        object_key=object_key,
        expires_in=3600  # 1 小时
    )
    
    if result.get("success"):
        print(f"[成功] 预签名 URL 生成成功")
        print(f"       URL: {result.get('url')}")
        print(f"       过期时间: {result.get('expires_at')}")
        return result.get("url")
    else:
        print(f"[失败] 生成预签名 URL 失败: {result.get('error')}")
        return None


def main():
    """主函数"""
    print("=" * 60)
    print("对象存储服务测试")
    print("=" * 60)
    
    # 1. 创建管理器（自动从配置文件读取配置）
    try:
        manager = StorageApiManager()
        print("[信息] 存储 API 管理器创建成功")
    except Exception as e:
        print(f"[错误] 创建管理器失败: {e}")
        return
    
    # 2. 配置参数
    # 注意：请根据实际情况修改这些参数
    bucket_name = "my-test-bucket"  # 存储桶名称
    test_file_path = "test_file.txt"  # 测试文件路径
    
    # 3. 创建测试文件（如果不存在）
    if not os.path.exists(test_file_path):
        print(f"\n[信息] 创建测试文件: {test_file_path}")
        with open(test_file_path, 'w', encoding='utf-8') as f:
            f.write("这是一个测试文件\n用于测试对象存储服务\n")
    
    # 4. 测试上传文件
    object_key = test_upload_file(manager, bucket_name, test_file_path)
    if not object_key:
        print("\n[错误] 上传失败，终止测试")
        return
    
    # 5. 测试列出文件
    test_list_files(manager, bucket_name, prefix="test/")
    
    # 6. 测试生成预签名 URL
    test_get_file_url(manager, bucket_name, object_key)
    
    # 7. 测试下载文件
    download_path = "downloaded_test_file.txt"
    test_download_file(manager, bucket_name, object_key, download_path)
    
    # 8. 测试删除文件
    test_delete_file(manager, bucket_name, object_key)
    
    # 9. 验证删除（再次列出文件）
    print("\n[信息] 验证删除结果...")
    test_list_files(manager, bucket_name, prefix="test/")
    
    # 10. 清理测试文件
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
        print(f"\n[信息] 删除测试文件: {test_file_path}")
    
    if os.path.exists(download_path):
        os.remove(download_path)
        print(f"[信息] 删除下载文件: {download_path}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()

