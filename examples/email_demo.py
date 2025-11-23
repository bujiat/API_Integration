"""
邮件发送测试脚本

说明：
- EmailApiManager 会自动从 .env 文件加载环境变量（如果存在）
- 如果 .env 文件不存在，会尝试从系统环境变量读取
- 如果配置了 Vault，会优先从 Vault 读取密钥
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径（必须在导入其他模块之前）
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.email_api_manager import EmailApiManager

# ========== 环境变量模式 ==========
# 注意：EmailApiManager 会自动加载 .env 文件，无需手动加载

# 检查环境变量（用于调试）
# SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
# FROM_EMAIL = os.getenv("FROM_EMAIL")

# print("=" * 50)
# print("环境变量检查（EmailApiManager 会自动加载 .env 文件）")
# print("=" * 50)
# print(f"SENDGRID_API_KEY: {'已设置' if SENDGRID_API_KEY else '未设置（将在 EmailApiManager 初始化时加载）'}")
# print(f"FROM_EMAIL: {'已设置' if FROM_EMAIL else '未设置（将在 EmailApiManager 初始化时加载）'}")
# print()

# ========== 使用环境变量模式发送邮件 ==========
try:
    print("正在初始化邮件API管理器（会自动加载 .env 文件）...")
    manager = EmailApiManager()  # 会自动加载 .env 文件并使用环境变量
    print("[成功] 管理器初始化成功！")
    print(f"   当前服务商: {manager.email_config.get('provider', 'unknown')}")
    print(f"   备用服务商: {manager.email_config.get('fallback', 'none')}")
    print(f"   密钥来源: 环境变量 ({manager.email_config.get('api_key_env', 'N/A')})")
    print()
    
    # 发送测试邮件
    print("=" * 50)
    print("发送测试邮件")
    print("=" * 50)
    
    # 输入收件人邮箱
    test_email = input("请输入收件人邮箱地址: ").strip()
    
    # 如果输入包含多个值，只取第一个（去除空格后分割）
    if test_email:
        test_email = test_email.split()[0]
    
    print(f"收件人邮箱: {test_email}")
    print()
    
    # 输入邮件主题
    subject = input("请输入邮件主题（直接回车使用默认）: ").strip()
    if not subject:
        subject = "环境变量测试邮件"
    
    # 输入邮件内容
    print("请输入邮件内容（输入多行，输入空行结束）:")
    content_lines = []
    while True:
        line = input()
        if line == "":
            break
        content_lines.append(line)
    
    content = "\n".join(content_lines) if content_lines else "这是一封使用环境变量配置的测试邮件。"
    
    print()
    print("=" * 50)
    print("邮件信息")
    print("=" * 50)
    print(f"发件人: {manager.default_from}")  # 从 EmailApiManager 获取，已从配置文件读取
    print(f"收件人: {test_email}")
    print(f"主题: {subject}")
    print(f"内容: {content}")
    print()
    
    # 确认发送
    confirm = input("确认发送邮件？(y/n): ").strip().lower()
    if confirm != 'y':
        print("已取消发送")
        exit()
    
    print()
    print("正在发送邮件...")
    result = manager.send_email(
        to=test_email,
        subject=subject,
        content=content
    )
    
    # 检查结果
    print()
    if result.get("success"):
        print("=" * 50)
        print("[成功] 邮件发送成功！")
        print("=" * 50)
        print(f"消息ID: {result.get('message_id')}")
        print(f"状态码: {result.get('status_code')}")
        print()
        print(f"邮件已发送到: {test_email}")
        print("请检查该邮箱的收件箱（包括垃圾邮件文件夹）")
        print()
        print("提示：密钥是从环境变量读取的（.env 文件）")
    else:
        print("=" * 50)
        print("[失败] 邮件发送失败！")
        print("=" * 50)
        print(f"错误信息: {result.get('error')}")
        print()
        print("可能的原因：")
        print("1. API Key 无效（检查 .env 文件中的 SENDGRID_API_KEY）")
        print("2. 网络连接问题（检查网络连接）")
        print("3. 发件人邮箱未验证（SendGrid 需要验证发件人邮箱）")
        print("4. 收件人邮箱格式错误")
    
except ImportError:
    print("[失败] 适配器未实现，请先实现 SendGridAdapter")
except Exception as e:
    print(f"[失败] 发生错误: {str(e)}")
    print()
    print("可能的原因：")
    print("1. 环境变量未设置（检查 .env 文件）")
    print("2. 配置文件不正确（检查 config/api_config.yaml）")
    print("3. 模块导入失败（检查项目结构）")

# ========== Vault 模式：从配置文件读取（已注释，需要时取消注释） ==========
# print("=" * 50)
# print("Vault 配置检查")
# print("=" * 50)
# print("正在从配置文件读取 Vault 配置...")
# print("配置文件: config/api_config.yaml")
# print("EmailApiManager 会自动创建 VaultClient 并从 Vault 读取密钥")
# print()

# # 使用配置化管理的方式（自动从 Vault 读取密钥）
# try:
#     print("正在初始化邮件API管理器（从配置文件读取，自动使用 Vault）...")
#     manager = EmailApiManager()  # 自动读取配置，自动创建 VaultClient
#     print("[成功] 管理器初始化成功！")
#     print(f"   当前服务商: {manager.email_config.get('provider', 'unknown')}")
#     print(f"   备用服务商: {manager.email_config.get('fallback', 'none')}")
#     print(f"   密钥来源: Vault (路径: {manager.email_config.get('vault_path', 'N/A')})")
#     print()
    
#     # 发送测试邮件
#     print("=" * 50)
#     print("发送测试邮件")
#     print("=" * 50)
    
#     # 输入收件人邮箱
#     test_email = input("请输入收件人邮箱地址: ").strip()
    
#     # 如果输入包含多个值，只取第一个（去除空格后分割）
#     if test_email:
#         test_email = test_email.split()[0]
    
#     print(f"收件人邮箱: {test_email}")
#     print()
    
#     # 输入邮件主题
#     subject = input("请输入邮件主题（直接回车使用默认）: ").strip()
#     if not subject:
#         subject = "Vault 测试邮件"
    
#     # 输入邮件内容
#     print("请输入邮件内容（输入多行，输入空行结束）:")
#     content_lines = []
#     while True:
#         line = input()
#         if line == "":
#             break
#         content_lines.append(line)
    
#     content = "\n".join(content_lines) if content_lines else "这是一封使用 Vault 配置的测试邮件。"
    
#     print()
#     print("=" * 50)
#     print("邮件信息")
#     print("=" * 50)
#     print(f"发件人: {manager.default_from}")  # 从配置读取，不再使用环境变量
#     print(f"收件人: {test_email}")
#     print(f"主题: {subject}")
#     print(f"内容: {content}")
#     print()
    
#     # 确认发送
#     confirm = input("确认发送邮件？(y/n): ").strip().lower()
#     if confirm != 'y':
#         print("已取消发送")
#         exit()
    
#     print()
#     print("正在发送邮件...")
#     result = manager.send_email(
#         to=test_email,
#         subject=subject,
#         content=content
#     )
    
#     # 检查结果
#     print()
#     if result.get("success"):
#         print("=" * 50)
#         print("[成功] 邮件发送成功！")
#         print("=" * 50)
#         print(f"消息ID: {result.get('message_id')}")
#         print(f"状态码: {result.get('status_code')}")
#         print()
#         print(f"邮件已发送到: {test_email}")
#         print("请检查该邮箱的收件箱（包括垃圾邮件文件夹）")
#         print()
#         print("提示：密钥是从 Vault 读取的，配置路径: config/api_config.yaml")
#     else:
#         print("=" * 50)
#         print("[失败] 邮件发送失败！")
#         print("=" * 50)
#         print(f"错误信息: {result.get('error')}")
#         print()
#         print("可能的原因：")
#         print("1. Vault 服务器未运行（运行 docker ps 检查）")
#         print("2. Vault 中未存储密钥（检查路径: secret/email/sendgrid_key）")
#         print("3. Vault Token 不正确（检查配置文件中的 token）")
#         print("4. API Key 无效（检查 Vault 中存储的密钥值）")
    
# except ImportError:
#     print("[失败] 适配器未实现，请先实现 SendGridAdapter")
# except Exception as e:
#     print(f"[失败] 发生错误: {str(e)}")
#     print()
#     print("可能的原因：")
#     print("1. Vault 服务器未运行")
#     print("2. Vault 配置不正确（检查 config/api_config.yaml）")
#     print("3. 密钥路径不存在（检查 Vault 中的密钥路径）")