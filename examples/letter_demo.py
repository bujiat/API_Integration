"""
实体信件服务测试脚本

演示如何使用 LetterApiManager 进行实体信件操作：
1. 发送实体信件
2. 查询信件状态
3. 取消信件（如果还未发送）

支持的服务商：
- Lob.com
"""

import sys
from pathlib import Path
from typing import Optional, Dict

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.letter_api_manager import LetterApiManager


def test_send_letter(manager: LetterApiManager, to_address: Dict, content: str):
    """测试发送实体信件"""
    print("\n" + "=" * 50)
    print("测试：发送实体信件")
    print("=" * 50)
    
    print(f"[信息] 收件人: {to_address.get('name')}")
    print(f"[信息] 地址: {to_address.get('street')}, {to_address.get('city')}")
    print(f"[信息] 内容长度: {len(content)} 字符")
    
    result = manager.send_letter(
        to_address=to_address,
        from_address=None,  # 使用默认发件人地址
        content=content,
        description="测试信件"
    )
    
    if result.get("success"):
        print(f"[成功] 信件发送成功")
        print(f"       信件ID: {result.get('letter_id')}")
        print(f"       状态: {result.get('status')}")
        if result.get("estimated_delivery_date"):
            print(f"       预计送达日期: {result.get('estimated_delivery_date')}")
        return result.get("letter_id")
    else:
        print(f"[失败] 信件发送失败: {result.get('error')}")
        return None


def test_get_letter_status(manager: LetterApiManager, letter_id: str):
    """测试查询信件状态"""
    print("\n" + "=" * 50)
    print("测试：查询信件状态")
    print("=" * 50)
    
    print(f"[信息] 信件ID: {letter_id}")
    
    result = manager.get_letter_status(letter_id)
    
    if result.get("success"):
        print(f"[成功] 查询成功")
        print(f"       状态: {result.get('status')}")
        if result.get("tracking_number"):
            print(f"       追踪号: {result.get('tracking_number')}")
        return True
    else:
        print(f"[失败] 查询失败: {result.get('error')}")
        return False


def test_cancel_letter(manager: LetterApiManager, letter_id: str):
    """测试取消信件"""
    print("\n" + "=" * 50)
    print("测试：取消信件")
    print("=" * 50)
    
    print(f"[信息] 信件ID: {letter_id}")
    print("[提示] 只有状态为 'created' 的信件才能取消")
    
    result = manager.cancel_letter(letter_id)
    
    if result.get("success"):
        print(f"[成功] 信件取消成功")
        return True
    else:
        print(f"[失败] 取消失败: {result.get('error')}")
        print("[提示] 如果信件已经发送，无法取消")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("实体信件服务测试")
    print("=" * 60)
    
    # 1. 创建管理器（自动从配置文件读取配置）
    try:
        manager = LetterApiManager()
        print("[信息] 信件 API 管理器创建成功")
    except Exception as e:
        print(f"[错误] 创建管理器失败: {e}")
        print("\n提示：请确保已配置以下内容：")
        print("  1. 在 config/api_config.yaml 中配置 letter 部分")
        print("  2. 设置环境变量 LOB_API_KEY")
        print("  3. 或在 Vault 中存储密钥")
        return
    
    # 2. 配置测试参数
    # 注意：请根据实际情况修改这些参数
    to_address = {
        "name": "测试收件人",
        "street": "测试街道123号",
        "city": "北京",
        "state": "北京",
        "zip": "100000",
        "country": "CN"
    }
    
    # 信件内容（HTML 格式）
    content = """
    <html>
    <body>
        <h1>测试信件</h1>
        <p>这是一封测试实体信件。</p>
        <p>用于测试 Lob.com API 集成。</p>
    </body>
    </html>
    """
    
    # 3. 测试发送信件
    letter_id = test_send_letter(manager, to_address, content)
    if not letter_id:
        print("\n[错误] 发送失败，终止测试")
        return
    
    # 4. 测试查询状态
    test_get_letter_status(manager, letter_id)
    
    # 5. 测试取消信件（可选，如果信件还未发送）
    # 注意：取消操作会实际取消信件，请谨慎使用
    # test_cancel_letter(manager, letter_id)
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
    
    print("\n提示：")
    print("  - Lob.com 会实际发送实体信件，会产生费用")
    print("  - 测试时请使用测试 API Key（如果可用）")
    print("  - 信件状态可能需要一些时间才能更新")


if __name__ == "__main__":
    main()

