"""
电子签名测试脚本

演示如何使用 SignatureApiManager 创建签名信封、查询状态、下载文档

支持两种模式：
1. 环境变量模式（当前）：从环境变量读取 API Key
2. Vault 模式（已注释）：从 Vault 读取 API Key
"""

import sys
import os
import io
from pathlib import Path

# 设置输出编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.signature_api_manager import SignatureApiManager

print("=" * 70)
print("电子签名 API 测试")
print("=" * 70)
print()

# ========== 检查环境变量 ==========
print("=" * 70)
print("环境变量检查")
print("=" * 70)

api_key = os.getenv("PANDADOC_API_KEY") or os.getenv("DOCUSIGN_ACCESS_TOKEN")

if not api_key:
    print("[警告] 未设置 API Key 环境变量")
    print("请设置以下环境变量之一：")
    print("  - PANDADOC_API_KEY（用于 PandaDoc）")
    print("  - DOCUSIGN_ACCESS_TOKEN（用于 DocuSign）")
    print()
    print("提示：可以创建 .env 文件，添加：")
    print("  PANDADOC_API_KEY=your-api-key-here")
    print()
else:
    print(f"[成功] API Key 已设置: {api_key[:10]}...")
    print()

# ========== 初始化管理器 ==========
print("=" * 70)
print("初始化 SignatureApiManager")
print("=" * 70)

try:
    manager = SignatureApiManager()
    print("[成功] SignatureApiManager 初始化成功！")
    print(f"   当前服务商: {manager.signature_config.get('provider', 'unknown')}")
    print(f"   备用服务商: {manager.signature_config.get('fallback', 'none')}")
    print(f"   密钥来源: 环境变量或 Vault")
    print()
except Exception as e:
    print(f"[失败] 初始化失败: {e}")
    print()
    print("可能的原因：")
    print("1. 配置文件不存在或不正确")
    print("2. Vault 服务器未运行（如果使用 Vault）")
    print("3. 环境变量未设置（如果使用环境变量）")
    exit(1)

# ========== 创建签名信封 ==========
print("=" * 70)
print("创建签名信封")
print("=" * 70)
print()

# 输入文档路径
document_path = input("请输入文档路径（PDF 文件，回车跳过）: ").strip()

if not document_path:
    print("跳过创建签名信封测试")
    print()
    print("=" * 70)
    print("电子签名 API 使用示例")
    print("=" * 70)
    print()
    print("代码示例：")
    print()
    print("from core.signature_api_manager import SignatureApiManager")
    print()
    print("# 初始化管理器")
    print("manager = SignatureApiManager()")
    print()
    print("# 创建签名信封")
    print("signers = [")
    print("    {")
    print("        'email': 'signer1@example.com',")
    print("        'name': '张三',")
    print("        'role': 'signer',")
    print("        'routing_order': 1")
    print("    }")
    print("]")
    print()
    print("result = manager.create_envelope(")
    print("    document_path='path/to/document.pdf',")
    print("    signers=signers,")
    print("    subject='请签署合同',")
    print("    email_message='请查看并签署附件中的合同'")
    print(")")
    print()
    print("if result['success']:")
    print("    print(f\"信封ID: {result['envelope_id']}\")")
    print("    print(f\"状态: {result['status']}\")")
    print()
    exit(0)

# 检查文档是否存在
if not os.path.exists(document_path):
    print(f"[失败] 文档文件不存在: {document_path}")
    exit(1)

print(f"文档路径: {document_path}")
print()

# 输入签名人信息
print("请输入签名人信息（至少一个）：")
signers = []

signer_count = 0
while True:
    signer_count += 1
    print(f"\n签名人 {signer_count}:")
    
    email = input("  邮箱地址（回车结束）: ").strip()
    if not email:
        break
    
    name = input("  姓名: ").strip() or f"签名人{signer_count}"
    routing_order = int(input("  签名顺序（1表示第一个签）: ").strip() or str(signer_count))
    
    signers.append({
        "email": email,
        "name": name,
        "role": "signer",
        "routing_order": routing_order
    })
    
    more = input("  继续添加签名人？(y/n): ").strip().lower()
    if more != 'y':
        break

if not signers:
    print("[失败] 至少需要一个签名人")
    exit(1)

print()
print(f"签名人列表: {len(signers)} 人")
for i, signer in enumerate(signers, 1):
    print(f"  {i}. {signer['name']} ({signer['email']}) - 顺序: {signer['routing_order']}")
print()

# 输入邮件主题
subject = input("请输入邮件主题（回车使用默认）: ").strip()
if not subject:
    subject = "请签署文档"

# 输入邮件内容
email_message = input("请输入邮件内容（回车使用默认）: ").strip()
if not email_message:
    email_message = "请查看并签署附件中的文档"

print()
print("=" * 70)
print("确认信息")
print("=" * 70)
print(f"文档: {document_path}")
print(f"主题: {subject}")
print(f"签名人: {len(signers)} 人")
print()

confirm = input("确认创建签名信封？(y/n): ").strip().lower()
if confirm != 'y':
    print("已取消")
    exit(0)

print()
print("正在创建签名信封...")
print("（这会被记录到日志文件中）")
print()

# 创建签名信封
try:
    result = manager.create_envelope(
        document_path=document_path,
        signers=signers,
        subject=subject,
        email_message=email_message
    )
    
    print()
    if result.get("success"):
        print("=" * 70)
        print("[成功] 签名信封创建成功！")
        print("=" * 70)
        print(f"信封ID: {result.get('envelope_id')}")
        print(f"状态: {result.get('status')}")
        print()
        print("提示：")
        print("1. 签名人将收到邮件，包含签名链接")
        print("2. 可以使用以下代码查询状态：")
        print(f"   manager.get_envelope_status('{result.get('envelope_id')}')")
        print("3. 签名完成后，可以使用以下代码下载文档：")
        print(f"   manager.download_signed_document('{result.get('envelope_id')}', 'signed_document.pdf')")
    else:
        print("=" * 70)
        print("[失败] 签名信封创建失败！")
        print("=" * 70)
        print(f"错误信息: {result.get('error')}")
        print()
        print("可能的原因：")
        print("1. API Key 无效")
        print("2. 文档格式不支持")
        print("3. 签名人邮箱格式错误")
        print("4. 网络连接问题")

except Exception as e:
    print()
    print(f"[失败] 发生错误: {str(e)}")
    print()
    print("可能的原因：")
    print("1. 配置文件不正确")
    print("2. 适配器实现有问题")
    print("3. API Key 未设置或无效")

print()

