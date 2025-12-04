"""
邮件发送测试脚本

说明：
- EmailApiManager 会根据配置文件自动选择密钥来源（Vault 或环境变量）
- 如果配置了 vault_path，优先从 Vault 读取
- 如果配置了 api_key_env，从环境变量读取（自动加载 .env 文件）
- 无需手动选择，系统会自动处理
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径（必须在导入其他模块之前）
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.email_api_manager import EmailApiManager


def get_key_source(manager):
    """自动检测密钥来源"""
    email_config = manager.email_config
    
    # 检查是否有 Vault 客户端
    if manager.secret_getter.vault_client:
        vault_path = email_config.get("vault_path")
        if vault_path:
            return f"Vault (路径: {vault_path})"
    
    # 检查环境变量
    env_name = email_config.get("api_key_env")
    if env_name:
        return f"环境变量 ({env_name})"
    
    return "未知"


def main():
    """主函数"""
    print("=" * 60)
    print("  邮件发送测试")
    print("=" * 60)
    print()
    
    # 初始化管理器
    try:
        print("[1] 正在初始化邮件API管理器...")
        manager = EmailApiManager()
        print("[✓] 管理器初始化成功！")
        print()
        
        # 显示配置信息
        print("配置信息：")
        print(f"  - 服务商: {manager.email_config.get('provider', 'unknown')}")
        print(f"  - 备用服务商: {manager.email_config.get('fallback', 'none')}")
        print(f"  - 密钥来源: {get_key_source(manager)}")
        print(f"  - 默认发件人: {manager.default_from}")
        print()
        
    except ImportError:
        print("[✗] 适配器未实现，请先实现 SendGridAdapter")
        return
    except Exception as e:
        print(f"[✗] 初始化失败: {str(e)}")
        print()
        print("可能的原因：")
        print("  1. 配置文件不正确（检查 config/api_config.yaml）")
        print("  2. Vault 服务器未运行（如果使用 Vault，运行 docker ps 检查）")
        print("  3. 环境变量未设置（如果使用环境变量，检查 .env 文件）")
        print("  4. 模块导入失败（检查项目结构和依赖）")
        return
    
    # 获取邮件信息
    print("=" * 60)
    print("  邮件信息")
    print("=" * 60)
    
    # 收件人
    test_email = input("\n请输入收件人邮箱地址: ").strip()
    if test_email:
        test_email = test_email.split()[0]
    else:
        print("[✗] 未输入收件人邮箱")
        return
    
    print(f"收件人: {test_email}")
    
    # 主题
    subject = input("请输入邮件主题（直接回车使用默认）: ").strip()
    if not subject:
        subject = "测试邮件 - 第三方 API 统一集成引擎"
    
    # 内容
    print("\n请输入邮件内容（输入多行，输入空行结束）:")
    content_lines = []
    while True:
        line = input()
        if line == "":
            break
        content_lines.append(line)
    
    content = "\n".join(content_lines) if content_lines else "这是一封测试邮件，用于验证第三方 API 统一集成引擎的功能。"
    
    # 显示邮件信息
    print()
    print("=" * 60)
    print("  邮件详情")
    print("=" * 60)
    print(f"发件人: {manager.default_from}")
    print(f"收件人: {test_email}")
    print(f"主题: {subject}")
    print(f"内容: {content[:50]}{'...' if len(content) > 50 else ''}")
    print()
    
    # 确认发送
    confirm = input("确认发送邮件？(y/n): ").strip().lower()
    if confirm != 'y':
        print("已取消发送")
        return
    
    # 发送邮件
    print()
    print("=" * 60)
    print("  正在发送邮件...")
    print("=" * 60)
    
    try:
        result = manager.send_email(
            to=test_email,
            subject=subject,
            content=content
        )
        
        # 显示结果
        print()
        if result.get("success"):
            print("=" * 60)
            print("  [✓] 邮件发送成功！")
            print("=" * 60)
            print(f"消息ID: {result.get('message_id')}")
            print(f"状态码: {result.get('status_code')}")
            print()
            print(f"邮件已发送到: {test_email}")
            print("请检查该邮箱的收件箱（包括垃圾邮件文件夹）")
            print()
            print(f"提示：密钥来源 - {get_key_source(manager)}")
        else:
            print("=" * 60)
            print("  [✗] 邮件发送失败！")
            print("=" * 60)
            print(f"错误信息: {result.get('error')}")
            print()
            print("可能的原因：")
            
            # 根据密钥来源显示不同的错误提示
            key_source = get_key_source(manager)
            if "Vault" in key_source:
                print("  1. Vault 服务器未运行（运行 docker ps 检查）")
                print("  2. Vault 中未存储密钥（检查路径）")
                print("  3. Vault Token 不正确（检查配置文件）")
                print("  4. API Key 无效（检查 Vault 中存储的密钥值）")
            else:
                print("  1. API Key 无效（检查 .env 文件或环境变量）")
                print("  2. 网络连接问题（检查网络连接）")
                print("  3. 发件人邮箱未验证（SendGrid 需要验证发件人邮箱）")
                print("  4. 收件人邮箱格式错误")
            
            print("  5. 服务商 API 限制或配额已用完")
            
    except Exception as e:
        print()
        print("=" * 60)
        print("  [✗] 发生错误")
        print("=" * 60)
        print(f"错误信息: {str(e)}")
        print()
        print("请检查：")
        print("  1. 配置文件是否正确")
        print("  2. 密钥是否正确配置")
        print("  3. 网络连接是否正常")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消")
        sys.exit(1)
    except Exception as e:
        print(f"\n[✗] 发生未预期的错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
