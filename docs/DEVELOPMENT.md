# 开发文档

## 1. 开发环境搭建

### 1.1 系统要求

- Python 3.8+
- pip
- Git

### 1.2 安装依赖

```bash
# 克隆项目
git clone <repository_url>
cd third_party_api

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirement.txt
```

### 1.3 配置环境变量

创建 `.env` 文件（项目根目录）：

```env
# 邮件服务
SENDGRID_API_KEY=your_sendgrid_api_key
FROM_EMAIL=your_email@example.com

# 电子签名
PANDADOC_API_KEY=your_pandadoc_api_key
DOCUSIGN_ACCESS_TOKEN=your_docusign_token

# 对象存储
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key

# 搜索服务
GOOGLE_API_KEY=your_google_api_key
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_id

# 实体信件
LOB_API_KEY=your_lob_api_key
```

### 1.4 配置服务商

编辑 `config/api_config.yaml`：

```yaml
email:
  provider: sendgrid  # 主服务商
  fallback: mailgun   # 备用服务商
  api_key_env: SENDGRID_API_KEY
  default_from: your_email@example.com
```

## 2. 项目结构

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
├── examples/              # 示例代码
│   ├── email_demo.py
│   ├── signature_demo.py
│   ├── storage_demo.py
│   ├── search_demo.py
│   └── letter_demo.py
├── tests/                 # 单元测试
│   ├── test_*.py
│   └── conftest.py
├── docs/                  # 文档
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT.md
│   ├── TESTING.md
│   └── DEPLOYMENT.md
├── requirement.txt        # 依赖库
└── README.md             # 项目说明
```

## 3. 核心概念

### 3.1 适配器（Adapter）

**作用**：屏蔽不同服务商 API 的差异

**实现**：
1. 继承自 `Base*Adapter` 抽象基类
2. 实现统一接口方法（如 `send()`、`upload_file()` 等）
3. 封装服务商特定的 API 调用逻辑

**示例**（邮件适配器）：

```python
from core.base_email import BaseEmailAdapter

class SendGridAdapter(BaseEmailAdapter):
    def __init__(self, api_key, from_email):
        self.api_key = api_key
        self.from_email = from_email
        # 初始化 SendGrid 客户端
        self.client = SendGridAPIClient(api_key)
    
    def send(self, to, subject, content, content_type="text", attachments=None):
        # 实现 SendGrid 特定的发送逻辑
        message = Mail(
            from_email=self.from_email,
            to_emails=to,
            subject=subject,
            plain_text_content=content if content_type == "text" else None,
            html_content=content if content_type == "html" else None
        )
        response = self.client.send(message)
        return {
            "success": response.status_code == 202,
            "message_id": response.headers.get("X-Message-Id"),
            "status_code": response.status_code
        }
```

### 3.2 API Manager

**作用**：统一管理 API 调用流程（配置加载、密钥获取、重试、降级、日志）

**职责**：
1. 加载配置文件
2. 获取密钥（Vault 或环境变量）
3. 创建适配器实例
4. 处理重试逻辑
5. 处理降级逻辑
6. 记录调用日志

**示例**（使用 EmailApiManager）：

```python
from core.email_api_manager import EmailApiManager

manager = EmailApiManager()
result = manager.send_email(
    to="recipient@example.com",
    subject="测试邮件",
    content="这是一封测试邮件"
)

if result["success"]:
    print(f"邮件发送成功，消息ID: {result['message_id']}")
else:
    print(f"邮件发送失败: {result['error']}")
```

### 3.3 密钥获取（SecretGetter）

**优先级**：
1. Vault（如果配置了 `vault_path` 且 Vault 客户端可用）
2. 环境变量（如果配置了 `env_name`）

**自动加载 .env 文件**：
- 如果环境变量不存在，自动查找并加载 `.env` 文件
- 从当前目录向上查找，直到找到 `.env` 文件或到达根目录

**示例**：

```python
from utils.secret_getter import SecretGetter
from utils.vault_client import VaultClient

# 方式1：使用 Vault
vault_client = VaultClient(url="http://localhost:8200", token="myroot")
getter = SecretGetter(vault_client=vault_client)
api_key = getter.get_secret(vault_path="email/sendgrid_key")

# 方式2：使用环境变量
getter = SecretGetter(vault_client=None)
api_key = getter.get_secret(env_name="SENDGRID_API_KEY")
```

### 3.4 重试机制（RetryHandler）

**策略**：指数退避（1s, 2s, 4s）

**最大重试次数**：3 次

**可重试错误**：
- 网络错误（ConnectionError、Timeout）
- 5xx 错误（500, 502, 503）
- 429 错误（Too Many Requests）

**示例**：

```python
from utils.retry_handler import RetryHandler

handler = RetryHandler(max_attempts=3, initial_delay=1.0)

def api_call():
    # API 调用逻辑
    return result

try:
    result = handler.retry_with_backoff(api_call)
except Exception as e:
    print(f"重试失败: {e}")
```

### 3.5 日志记录（ApiLogger）

**格式**：JSONL（每行一个 JSON 对象）

**内容**：
- 时间戳
- API 类型
- 服务商
- 操作
- 请求参数
- 响应结果
- 耗时（毫秒）
- 重试次数
- 成功/失败
- 错误信息

**示例**：

```python
from utils.api_logger import ApiLogger

logger = ApiLogger(log_file="api_call_logs.jsonl")

# 记录调用开始
log_entry = logger.log_call(
    api_type="email",
    provider="sendgrid",
    action="send_email",
    request={"to": "test@example.com"},
    retry_count=0
)

# 执行 API 调用
result = adapter.send(...)

# 记录调用结果
logger.log_result(
    log_entry=log_entry,
    response=result,
    error=None if result["success"] else result.get("error")
)
```

## 4. 开发指南

### 4.1 添加新服务商

**步骤**：

1. **创建适配器类**（继承自 `Base*Adapter`）

```python
# adapters/email/new_provider_adapter.py
from core.base_email import BaseEmailAdapter

class NewProviderAdapter(BaseEmailAdapter):
    def __init__(self, api_key, from_email, **kwargs):
        self.api_key = api_key
        self.from_email = from_email
        # 初始化客户端
    
    def send(self, to, subject, content, content_type="text", attachments=None):
        # 实现发送逻辑
        pass
    
    def send_batch(self, recipients, subject, content, content_type="text"):
        # 实现批量发送逻辑
        pass
```

2. **在 API Manager 中添加创建逻辑**

```python
# core/email_api_manager.py
from adapters.email.new_provider_adapter import NewProviderAdapter

def _create_adapter(self, provider: str):
    # ...
    elif provider == "new_provider":
        return NewProviderAdapter(
            api_key=api_key,
            from_email=self.default_from
        )
```

3. **在配置文件中添加配置**

```yaml
email:
  provider: new_provider
  api_key_env: NEW_PROVIDER_API_KEY
```

### 4.2 添加新的 API 类型

**步骤**：

1. **创建抽象基类**

```python
# core/base_new_api.py
from abc import ABC, abstractmethod

class BaseNewApiAdapter(ABC):
    @abstractmethod
    def do_something(self, param1, param2):
        """统一接口方法"""
        pass
```

2. **创建适配器实现**

```python
# adapters/new_api/provider_adapter.py
from core.base_new_api import BaseNewApiAdapter

class ProviderAdapter(BaseNewApiAdapter):
    def do_something(self, param1, param2):
        # 实现逻辑
        pass
```

3. **创建 API Manager**

```python
# core/new_api_manager.py
from core.config_loader import ConfigLoader
from utils.secret_getter import SecretGetter
from utils.retry_handler import RetryHandler
from utils.api_logger import ApiLogger
from adapters.new_api.provider_adapter import ProviderAdapter

class NewApiManager:
    def __init__(self, config_path="config/api_config.yaml"):
        # 初始化逻辑（参考 EmailApiManager）
        pass
    
    def do_something(self, param1, param2):
        # 实现统一接口
        pass
```

4. **在配置文件中添加配置节**

```yaml
new_api:
  provider: provider
  api_key_env: NEW_API_KEY
```

### 4.3 代码规范

**命名规范**：
- 类名：大驼峰（`EmailApiManager`）
- 函数名：小写下划线（`send_email`）
- 变量名：小写下划线（`api_key`）
- 常量：大写下划线（`MAX_RETRIES`）

**文档字符串**：
- 所有类和方法必须有文档字符串
- 使用 Google 风格

**类型提示**：
- 函数参数和返回值使用类型提示

**错误处理**：
- 使用具体的异常类型
- 提供有意义的错误消息

## 5. 调试技巧

### 5.1 查看日志

```bash
# 查看最新的 API 调用日志
tail -f api_call_logs.jsonl

# 使用 jq 格式化查看（如果安装了 jq）
cat api_call_logs.jsonl | jq .
```

### 5.2 启用调试模式

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 5.3 测试单个组件

```python
# 测试配置加载
from core.config_loader import ConfigLoader
loader = ConfigLoader()
print(loader.get_section("email"))

# 测试密钥获取
from utils.secret_getter import SecretGetter
getter = SecretGetter()
print(getter.get_secret(env_name="SENDGRID_API_KEY"))
```

## 6. 常见问题

### 6.1 密钥获取失败

**问题**：`Unable to obtain the key`

**解决方案**：
1. 检查 Vault 是否运行（如果使用 Vault）
2. 检查环境变量是否设置（如果使用环境变量）
3. 检查 `.env` 文件是否存在且格式正确

### 6.2 配置文件找不到

**问题**：`The configuration file does not exist`

**解决方案**：
1. 确认 `config/api_config.yaml` 存在
2. 检查工作目录是否正确
3. 使用绝对路径指定配置文件

### 6.3 适配器创建失败

**问题**：`Unsupported service provider`

**解决方案**：
1. 检查配置文件中 `provider` 字段是否正确
2. 确认适配器类已正确导入
3. 检查适配器类名是否与配置一致

## 7. 最佳实践

1. **使用虚拟环境**：避免依赖冲突
2. **配置文件版本控制**：将 `api_config.yaml.example` 提交到 Git，实际配置使用 `.env` 或 Vault
3. **密钥管理**：生产环境使用 Vault，开发环境使用 `.env` 文件
4. **错误处理**：始终检查 API 调用的返回结果
5. **日志记录**：利用 `ApiLogger` 记录所有 API 调用
6. **单元测试**：为新功能编写单元测试
7. **代码审查**：提交代码前进行代码审查

## 8. 参考资料

- [Python 官方文档](https://docs.python.org/3/)
- [pytest 文档](https://docs.pytest.org/)
- [HashiCorp Vault 文档](https://www.vaultproject.io/docs)
- [SendGrid API 文档](https://docs.sendgrid.com/)
- [AWS S3 文档](https://docs.aws.amazon.com/s3/)

