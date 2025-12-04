# 部署文档

## 1. 部署概述

本文档介绍如何将第三方 API 统一集成引擎部署到不同环境。

### 1.1 部署环境

- **开发环境**：本地开发，使用环境变量
- **测试环境**：测试服务器，使用环境变量或 Vault
- **生产环境**：生产服务器，使用 Vault

### 1.2 部署方式

- **直接部署**：在服务器上直接运行 Python 代码
- **Docker 部署**：使用 Docker 容器化部署（推荐）
- **云服务部署**：部署到云平台（AWS、Azure、GCP 等）

## 2. 环境准备

### 2.1 系统要求

- **操作系统**：Linux（推荐 Ubuntu 20.04+）、Windows Server、macOS
- **Python**：3.8+
- **内存**：至少 512MB
- **磁盘**：至少 1GB 可用空间

### 2.2 依赖安装

```bash
# 安装 Python 依赖
pip install -r requirement.txt

# 或使用虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirement.txt
```

## 3. 配置文件

### 3.1 配置文件位置

配置文件：`config/api_config.yaml`

### 3.2 配置示例

**开发环境配置**（使用环境变量）：

```yaml
vault:
  url: http://localhost:8200
  token: null  # 不使用 Vault

email:
  provider: sendgrid
  fallback: mailgun
  api_key_env: SENDGRID_API_KEY
  default_from: dev@example.com
```

**生产环境配置**（使用 Vault）：

```yaml
vault:
  url: http://vault.example.com:8200
  token: ${VAULT_TOKEN}  # 从环境变量读取

email:
  provider: sendgrid
  fallback: mailgun
  vault_path: email/sendgrid_key  # 从 Vault 读取
  default_from: noreply@example.com
```

### 3.3 环境变量配置

**开发环境**（`.env` 文件）：

```env
SENDGRID_API_KEY=your_sendgrid_api_key
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
```

**生产环境**（系统环境变量或 Vault）：

```bash
# 设置环境变量（不推荐用于生产环境）
export SENDGRID_API_KEY=your_sendgrid_api_key
export VAULT_TOKEN=your_vault_token
```

## 4. Vault 配置

### 4.1 启动 Vault 服务器

**开发模式**（仅用于开发/测试）：

```bash
docker run -d --name vault-dev \
  -p 8200:8200 \
  -e VAULT_DEV_ROOT_TOKEN_ID=myroot \
  hashicorp/vault:latest
```

**生产模式**（需要配置文件）：

```bash
# 1. 创建 Vault 配置文件
cat > vault.hcl <<EOF
storage "file" {
  path = "/vault/data"
}

listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = 1
}

ui = true
EOF

# 2. 启动 Vault
vault server -config=vault.hcl
```

### 4.2 存储密钥到 Vault

**使用 UI**：
1. 访问 `http://localhost:8200/ui`
2. 登录（使用 Token）
3. 导航到 `secret/email/sendgrid_key`
4. 创建密钥：键名 `value` 或 `SENDGRID_API_KEY`，值为 API Key

**使用 CLI**：

```bash
# 设置 Vault 地址和 Token
export VAULT_ADDR='http://localhost:8200'
export VAULT_TOKEN='myroot'

# 存储密钥
vault kv put secret/email/sendgrid_key value=your_api_key

# 或使用自定义键名
vault kv put secret/email/sendgrid_key SENDGRID_API_KEY=your_api_key
```

### 4.3 Vault 权限配置

**创建策略**：

```hcl
# email-policy.hcl
path "secret/data/email/*" {
  capabilities = ["read"]
}

path "secret/data/storage/*" {
  capabilities = ["read"]
}
```

**应用策略**：

```bash
vault policy write api-policy email-policy.hcl
vault token create -policy=api-policy
```

## 5. 部署方式

### 5.1 直接部署

**步骤**：

1. **克隆代码**：

```bash
git clone <repository_url>
cd third_party_api
```

2. **安装依赖**：

```bash
pip install -r requirement.txt
```

3. **配置环境**：

```bash
# 复制配置文件
cp config/api_config.yaml.example config/api_config.yaml
# 编辑配置文件
vim config/api_config.yaml

# 创建 .env 文件（开发环境）
cp .env.example .env
# 编辑 .env 文件
vim .env
```

4. **运行应用**：

```bash
# 运行示例
python examples/email_demo.py

# 或集成到你的应用
python your_app.py
```

### 5.2 Docker 部署

**创建 Dockerfile**：

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# 复制依赖文件
COPY requirement.txt .

# 安装依赖
RUN pip install --no-cache-dir -r requirement.txt

# 复制代码
COPY . .

# 设置环境变量
ENV PYTHONUNBUFFERED=1

# 运行应用
CMD ["python", "examples/email_demo.py"]
```

**构建镜像**：

```bash
docker build -t third-party-api:latest .
```

**运行容器**：

```bash
docker run -d \
  --name third-party-api \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/.env:/app/.env \
  -e VAULT_ADDR=http://vault:8200 \
  -e VAULT_TOKEN=your_token \
  third-party-api:latest
```

**使用 Docker Compose**：

```yaml
version: '3.8'

services:
  vault:
    image: hashicorp/vault:latest
    ports:
      - "8200:8200"
    environment:
      VAULT_DEV_ROOT_TOKEN_ID: myroot
    volumes:
      - vault-data:/vault/data

  api:
    build: .
    depends_on:
      - vault
    volumes:
      - ./config:/app/config
      - ./api_call_logs.jsonl:/app/api_call_logs.jsonl
    environment:
      VAULT_ADDR: http://vault:8200
      VAULT_TOKEN: myroot
    command: python examples/email_demo.py

volumes:
  vault-data:
```

**运行**：

```bash
docker-compose up -d
```

### 5.3 云服务部署

#### 5.3.1 AWS 部署

**使用 AWS Lambda**：

```python
# lambda_handler.py
from core.email_api_manager import EmailApiManager

def lambda_handler(event, context):
    manager = EmailApiManager()
    result = manager.send_email(
        to=event['to'],
        subject=event['subject'],
        content=event['content']
    )
    return result
```

**使用 AWS ECS**：

1. 创建 ECS 任务定义
2. 配置环境变量或使用 AWS Secrets Manager
3. 部署到 ECS 集群

#### 5.3.2 Azure 部署

**使用 Azure Functions**：

```python
# function_app.py
import azure.functions as func
from core.email_api_manager import EmailApiManager

def main(req: func.HttpRequest) -> func.HttpResponse:
    manager = EmailApiManager()
    # ...
```

**使用 Azure Container Instances**：

```bash
az container create \
  --resource-group myResourceGroup \
  --name third-party-api \
  --image third-party-api:latest \
  --environment-variables VAULT_ADDR=http://vault:8200
```

## 6. 监控和日志

### 6.1 日志配置

**日志文件位置**：`api_call_logs.jsonl`

**日志格式**：JSONL（每行一个 JSON 对象）

**日志内容**：
- 时间戳
- API 类型
- 服务商
- 操作
- 请求参数
- 响应结果
- 耗时
- 错误信息

### 6.2 日志收集

**使用 ELK Stack**：

```yaml
# filebeat.yml
filebeat.inputs:
  - type: log
    paths:
      - /app/api_call_logs.jsonl
    json.keys_under_root: true
    json.add_error_key: true

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
```

**使用 Splunk**：

```bash
# 配置 Splunk Forwarder
# 监控 api_call_logs.jsonl 文件
```

### 6.3 监控指标

**关键指标**：
- API 调用成功率
- API 调用耗时
- 重试次数
- 降级次数
- 错误率

**使用 Prometheus**：

```python
# 添加 Prometheus 指标
from prometheus_client import Counter, Histogram

api_calls_total = Counter('api_calls_total', 'Total API calls', ['api_type', 'provider'])
api_call_duration = Histogram('api_call_duration_seconds', 'API call duration', ['api_type'])
```

## 7. 安全考虑

### 7.1 密钥管理

- **生产环境**：使用 Vault
- **开发环境**：使用 `.env` 文件（不提交到 Git）
- **配置文件**：不包含敏感信息

### 7.2 网络安全

- **Vault 通信**：使用 TLS（生产环境）
- **API 通信**：使用 HTTPS
- **防火墙**：限制访问端口

### 7.3 访问控制

- **Vault Token**：使用最小权限策略
- **文件权限**：限制配置文件访问权限
- **日志安全**：不记录敏感信息（密钥、Token）

## 8. 故障排查

### 8.1 常见问题

**问题 1**：Vault 连接失败

```bash
# 检查 Vault 是否运行
docker ps | grep vault

# 检查 Vault 地址和 Token
echo $VAULT_ADDR
echo $VAULT_TOKEN

# 测试连接
curl http://localhost:8200/v1/sys/health
```

**问题 2**：密钥获取失败

```bash
# 检查密钥是否存在
vault kv get secret/email/sendgrid_key

# 检查环境变量
env | grep SENDGRID_API_KEY
```

**问题 3**：配置文件找不到

```bash
# 检查配置文件是否存在
ls -la config/api_config.yaml

# 检查工作目录
pwd
```

### 8.2 日志分析

```bash
# 查看最新日志
tail -f api_call_logs.jsonl

# 统计错误
grep '"success":false' api_call_logs.jsonl | wc -l

# 查看特定 API 类型的日志
grep '"api_type":"email"' api_call_logs.jsonl
```

## 9. 备份和恢复

### 9.1 配置文件备份

```bash
# 备份配置文件
cp config/api_config.yaml config/api_config.yaml.backup

# 备份 .env 文件（开发环境）
cp .env .env.backup
```

### 9.2 Vault 备份

```bash
# 备份 Vault 数据
vault operator unseal
vault operator backup backup.vault
```

### 9.3 日志备份

```bash
# 定期备份日志文件
tar -czf api_call_logs_$(date +%Y%m%d).tar.gz api_call_logs.jsonl
```

## 10. 性能优化

### 10.1 连接池

- 使用 HTTP 连接池（`requests.Session`）
- 复用适配器实例

### 10.2 缓存

- 配置缓存（避免重复读取）
- 密钥缓存（短期缓存，注意安全）

### 10.3 异步处理

- 使用异步框架（`asyncio`、`aiohttp`）
- 批量处理（批量发送邮件）

## 11. 总结

部署要点：

1. **环境配置**：根据环境选择合适的密钥管理方式
2. **Vault 配置**：生产环境使用 Vault，开发环境使用 `.env`
3. **监控日志**：配置日志收集和监控
4. **安全考虑**：密钥不落地，使用 TLS
5. **故障排查**：熟悉常见问题和排查方法

通过以上部署指南，可以顺利将项目部署到不同环境。

