# 第三方 API 统一集成引擎

一个通用的第三方 API 调用框架，整合 5 类主流 API（邮件、电子签名、对象存储、搜索、实体信件），提供标准化调用接口与配置化管理。


## ✨ 核心特性

- **统一接口**：为同类 API 定义通用方法，屏蔽服务商差异
- **配置化管理**：通过 YAML 文件管理服务商、密钥、默认参数
- **密钥安全**：支持 HashiCorp Vault 和环境变量（自动加载 .env 文件）
- **容错机制**：自动重试（最多 3 次，指数退避）+ 自动降级到备用服务商
- **调用日志**：JSONL 格式记录所有 API 调用（请求、响应、耗时、错误）

## 📦 支持的 API 类型

### 1. 邮件通信
- **SendGrid** - 邮件发送服务
- **Mailgun** - 邮件发送服务
- **Microsoft Graph** - Office 365 邮件服务

### 2. 电子签名
- **DocuSign** - 电子签名服务（OAuth 2.0 认证）
- **PandaDoc** - 电子签名服务（API Key 认证）

### 3. 对象存储
- **AWS S3** - 亚马逊对象存储服务
- **MinIO** - S3 兼容的对象存储服务

### 4. 搜索
- **Google Custom Search** - Google 自定义搜索 API

### 5. 实体信件
- **Lob.com** - 实体信件发送服务

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <repository_url>
cd third_party_api
```

### 2. 创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirement.txt
```

### 4. 配置环境变量

创建 `.env` 文件（项目根目录）：

```env
# 邮件服务
SENDGRID_API_KEY=your_sendgrid_api_key
FROM_EMAIL=your_email@example.com

# 电子签名
PANDADOC_API_KEY=your_pandadoc_api_key

# 对象存储
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key

# 搜索服务
GOOGLE_API_KEY=your_google_api_key
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_id

# 实体信件
LOB_API_KEY=your_lob_api_key
```

**注意**：`.env` 文件包含敏感信息，不要提交到 Git。项目已配置 `.gitignore` 忽略此文件。

### 5. 配置服务商

编辑 `config/api_config.yaml`：

```yaml
email:
  provider: sendgrid  # 主服务商
  fallback: mailgun   # 备用服务商
  api_key_env: SENDGRID_API_KEY
  default_from: your_email@example.com

signature:
  provider: pandadoc
  fallback: docusign
  api_key_env: PANDADOC_API_KEY

storage:
  provider: s3
  fallback: minio
  access_key_env: AWS_ACCESS_KEY_ID
  secret_key_env: AWS_SECRET_ACCESS_KEY
  default_bucket: "my-bucket"
  region: "us-east-1"

search:
  provider: google
  api_key_env: GOOGLE_API_KEY
  default_search_engine_id: your_search_engine_id

letter:
  provider: lob
  api_key_env: LOB_API_KEY
```

### 6. 运行示例

```bash
# 测试邮件发送
python examples/email_demo.py

# 测试电子签名
python examples/signature_demo.py

# 测试对象存储
python examples/storage_demo.py

# 测试搜索
python examples/search_demo.py

# 测试实体信件
python examples/letter_demo.py
```

### 7. 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并显示覆盖率
pytest --cov=core --cov=utils --cov-report=html
```

### 8. 使用示例

#### 发送邮件

```python
from core.email_api_manager import EmailApiManager

manager = EmailApiManager()
result = manager.send_email(
    to="recipient@example.com",
    subject="测试邮件",
    content="这是一封测试邮件"
)
```

#### 创建电子签名

```python
from core.signature_api_manager import SignatureApiManager

manager = SignatureApiManager()
result = manager.create_envelope(
    document_path="contract.pdf",
    signers=[
        {
            "email": "signer@example.com",
            "name": "张三",
            "routing_order": 1
        }
    ],
    subject="请签署合同"
)
```

#### 上传文件到对象存储

```python
from core.storage_api_manager import StorageApiManager

manager = StorageApiManager()
result = manager.upload_file(
    bucket_name="my-bucket",
    object_key="folder/file.txt",
    file_path="local_file.txt"
)
```

#### 搜索

```python
from core.search_api_manager import SearchApiManager

manager = SearchApiManager()
result = manager.search(
    query="Python 教程",
    num_results=10,
    language="zh-CN"
)
```

#### 发送实体信件

```python
from core.letter_api_manager import LetterApiManager

manager = LetterApiManager()
result = manager.send_letter(
    to_address={
        "name": "收件人",
        "street": "街道地址",
        "city": "北京",
        "state": "北京",
        "zip": "100000",
        "country": "CN"
    },
    content="<html><body><h1>信件内容</h1></body></html>"
)
```

## 📁 项目结构

```
third_party_api/
├── adapters/              # 适配器（屏蔽服务商差异）
│   ├── email/            # 邮件适配器
│   ├── signature/        # 电子签名适配器
│   ├── storage/          # 对象存储适配器
│   ├── search/           # 搜索适配器
│   └── letter/           # 实体信件适配器
├── core/                  # 核心组件
│   ├── base_*.py        # 抽象基类（定义统一接口）
│   ├── *_api_manager.py # API 管理器（处理重试、降级、日志）
│   └── config_loader.py # 配置加载器
├── utils/                 # 工具类
│   ├── secret_getter.py  # 密钥获取器（Vault + 环境变量）
│   ├── retry_handler.py  # 重试处理器
│   ├── api_logger.py     # API 调用日志记录器
│   └── vault_client.py   # Vault 客户端
├── config/                # 配置文件
│   └── api_config.yaml   # 服务商配置
├── examples/              # 测试脚本
│   ├── email_demo.py
│   ├── signature_demo.py
│   ├── storage_demo.py
│   ├── search_demo.py
│   └── letter_demo.py
├── requirement.txt        # 依赖库
└── README.md             # 项目说明
```

## 🔧 配置说明

### 密钥管理方式

支持两种方式（优先级：Vault > 环境变量）：

1. **Vault**（生产环境推荐）
   ```yaml
   vault:
     url: http://localhost:8200
     token: your_vault_token
   
   email:
     vault_path: email/sendgrid_key
   ```

2. **环境变量**（开发/测试环境）
   ```yaml
   email:
     api_key_env: SENDGRID_API_KEY
   ```
   - 支持 `.env` 文件（自动加载）
   - 支持系统环境变量

### 服务商切换

切换服务商只需修改配置文件，**无需修改代码**：

```yaml
# 从 SendGrid 切换到 Mailgun
email:
  provider: mailgun  # 修改这一行即可
  fallback: sendgrid
```

## 🛡️ 容错机制

### 自动重试
- 最多重试 3 次
- 指数退避策略（1s, 2s, 4s）
- 智能判断可重试错误（网络错误、5xx 错误等）

### 自动降级
- 主服务商失败时，自动切换到备用服务商
- 在配置文件中设置 `fallback` 参数

### 调用日志
- 所有 API 调用记录到 `api_call_logs.jsonl`
- 包含：请求参数、响应结果、耗时、错误信息

## 📝 日志格式

```json
{
  "timestamp": "2024-01-01T12:00:00",
  "api_type": "email",
  "provider": "sendgrid",
  "action": "send_email",
  "request": {...},
  "response": {...},
  "duration_ms": 150,
  "retry_count": 0,
  "success": true,
  "error": null
}
```

## 🧪 测试

### 运行单元测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_config_loader.py

# 运行测试并显示覆盖率
pytest --cov=core --cov=utils --cov-report=html

# 查看覆盖率报告（HTML）
# Windows: start htmlcov/index.html
# Linux/Mac: open htmlcov/index.html
```

### 运行示例脚本

```bash
# 测试邮件发送
python examples/email_demo.py

# 测试电子签名
python examples/signature_demo.py

# 测试对象存储
python examples/storage_demo.py

# 测试搜索
python examples/search_demo.py

# 测试实体信件
python examples/letter_demo.py
```

## 📋 依赖库

详见 `requirement.txt`，主要依赖：

- `requests` - HTTP 请求
- `python-dotenv` - 环境变量管理
- `pyyaml` - YAML 配置解析
- `hvac` - Vault 客户端
- `sendgrid` - SendGrid SDK
- `msal` - Microsoft Graph 认证
- `boto3` - AWS S3 SDK
- `pytest` - 测试框架
- `pytest-cov` - 测试覆盖率

## 📚 文档

详细文档请参考 `docs/` 目录：

- [架构设计文档](docs/ARCHITECTURE.md) - 系统架构、设计模式、数据流
- [开发文档](docs/DEVELOPMENT.md) - 开发环境搭建、开发指南、代码规范
- [测试文档](docs/TESTING.md) - 测试框架、测试用例、最佳实践
- [部署文档](docs/DEPLOYMENT.md) - 部署方式、配置说明、故障排查

## 🎯 核心优势

1. **接口统一性**：切换服务商只需修改配置（0 行代码修改）
2. **高可用性**：自动重试 + 自动降级，保障服务稳定性
3. **安全性**：密钥不落地，支持 Vault 统一管理
4. **可维护性**：清晰的架构，易于扩展新服务商
5. **可追溯性**：完整的调用日志，便于审计和排错

## 📄 许可证

本项目为学习项目，仅供参考使用。


