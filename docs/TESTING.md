# 测试文档

## 1. 测试概述

本项目使用 **pytest** 作为测试框架，提供全面的单元测试覆盖。

### 1.1 测试目标

- **功能正确性**：确保所有 API 接口功能正确
- **逻辑正确性**：确保重试、降级、日志等逻辑正确
- **边界情况**：测试异常情况、错误处理
- **代码质量**：确保代码简洁、无冗余

### 1.2 测试覆盖率

- **核心组件**：100% 覆盖
- **适配器**：主要适配器覆盖
- **工具类**：100% 覆盖

## 2. 测试环境搭建

### 2.1 安装测试依赖

```bash
pip install -r requirement.txt
```

测试依赖已包含在 `requirement.txt` 中：
- `pytest>=7.0.0`
- `pytest-cov>=4.0.0`

### 2.2 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_config_loader.py

# 运行特定测试类
pytest tests/test_config_loader.py::TestConfigLoader

# 运行特定测试方法
pytest tests/test_config_loader.py::TestConfigLoader::test_load_config_success

# 显示详细输出
pytest -v

# 显示打印输出
pytest -s

# 生成覆盖率报告
pytest --cov=core --cov=utils --cov-report=html
```

## 3. 测试结构

### 3.1 测试目录结构

```
tests/
├── __init__.py
├── conftest.py              # pytest 配置和 fixtures
├── test_config_loader.py   # 配置加载器测试
├── test_secret_getter.py    # 密钥获取器测试
├── test_retry_handler.py    # 重试处理器测试
├── test_api_logger.py       # API 日志记录器测试
├── test_vault_client.py     # Vault 客户端测试
└── test_email_api_manager.py # 邮件 API 管理器测试
```

### 3.2 测试文件命名规范

- 测试文件：`test_*.py`
- 测试类：`Test*`
- 测试方法：`test_*`

## 4. 测试用例详解

### 4.1 配置加载器测试（test_config_loader.py）

**测试内容**：
- 成功加载配置文件
- 配置文件不存在
- 获取配置节
- 获取嵌套键
- 获取默认值
- 重新加载配置

**关键测试**：

```python
def test_load_config_success(self, temp_config_dir, sample_config_yaml):
    """测试成功加载配置文件"""
    config_file = Path(temp_config_dir) / "test_config.yaml"
    config_file.write_text(sample_config_yaml, encoding="utf-8")
    
    loader = ConfigLoader(str(config_file))
    assert loader.config is not None
    assert loader.get_section("email")["provider"] == "sendgrid"
```

### 4.2 密钥获取器测试（test_secret_getter.py）

**测试内容**：
- 从 Vault 获取密钥
- 从环境变量获取密钥
- Vault 失败后降级到环境变量
- 没有密钥源时抛出异常
- 自动加载 .env 文件

**关键测试**：

```python
def test_get_secret_from_vault(self, mock_vault_client):
    """测试从 Vault 获取密钥"""
    getter = SecretGetter(vault_client=mock_vault_client)
    secret = getter.get_secret(vault_path="test/path", env_name="TEST_KEY")
    assert secret == "test_secret_value"
    mock_vault_client.get_secret.assert_called_once_with("test/path")
```

### 4.3 重试处理器测试（test_retry_handler.py）

**测试内容**：
- 第一次尝试成功
- 失败后重试成功
- 超过最大重试次数
- 指数退避策略
- 可重试错误判断
- 不可重试错误判断

**关键测试**：

```python
def test_retry_success_after_failures(self):
    """测试失败后重试成功"""
    handler = RetryHandler(max_attempts=3, initial_delay=0.1)
    attempt_count = [0]
    
    def fail_then_success():
        attempt_count[0] += 1
        if attempt_count[0] < 2:
            raise ConnectionError("Connection failed")
        return "success"
    
    result = handler.retry_with_backoff(fail_then_success)
    assert result == "success"
    assert attempt_count[0] == 2
```

### 4.4 API 日志记录器测试（test_api_logger.py）

**测试内容**：
- 记录 API 调用开始
- 记录 API 调用结果
- 记录错误结果
- 记录多次调用

**关键测试**：

```python
def test_log_result(self, temp_config_dir):
    """测试记录 API 调用结果"""
    log_file = Path(temp_config_dir) / "test_logs.jsonl"
    logger = ApiLogger(log_file=str(log_file))
    
    log_entry = logger.log_call(...)
    logger.log_result(log_entry=log_entry, response={...}, error=None)
    
    assert log_file.exists()
    # 验证日志内容
```

### 4.5 Vault 客户端测试（test_vault_client.py）

**测试内容**：
- 成功初始化
- 认证失败
- 成功获取密钥
- 路径不存在
- 自动检测挂载点

**关键测试**：

```python
@patch('utils.vault_client.hvac.Client')
def test_get_secret_success(self, mock_hvac_client):
    """测试成功获取密钥"""
    # 模拟 Vault 客户端
    # ...
    secret = vault_client.get_secret("test/path")
    assert secret == "test_secret_value"
```

### 4.6 邮件 API 管理器测试（test_email_api_manager.py）

**测试内容**：
- 使用环境变量初始化
- 成功发送邮件
- 主服务商失败后切换到备用服务商

**关键测试**：

```python
@patch('core.email_api_manager.SendGridAdapter')
def test_send_email_success(self, mock_adapter_class, ...):
    """测试成功发送邮件"""
    # 模拟适配器
    mock_adapter = Mock()
    mock_adapter.send.return_value = {"success": True, ...}
    mock_adapter_class.return_value = mock_adapter
    
    manager = EmailApiManager()
    result = manager.send_email(...)
    
    assert result["success"] is True
```

## 5. Fixtures（测试夹具）

### 5.1 conftest.py

**提供的 Fixtures**：

1. **temp_config_dir**：临时配置目录
2. **sample_config_yaml**：示例配置文件内容
3. **mock_vault_client**：模拟 Vault 客户端
4. **mock_env_vars**：设置模拟环境变量
5. **clean_env**：清理环境变量

**使用示例**：

```python
def test_something(self, temp_config_dir, mock_env_vars):
    # 使用临时目录和环境变量
    pass
```

## 6. Mock 和 Patch

### 6.1 为什么使用 Mock

- **隔离测试**：不依赖外部服务（Vault、API）
- **快速执行**：避免网络请求
- **可控性**：模拟各种场景（成功、失败）

### 6.2 常用 Mock 模式

```python
# Mock 类
@patch('module.ClassName')
def test_something(self, mock_class):
    mock_instance = Mock()
    mock_instance.method.return_value = "result"
    mock_class.return_value = mock_instance
    # ...

# Mock 方法
@patch('module.function_name')
def test_something(self, mock_function):
    mock_function.return_value = "result"
    # ...
```

## 7. 测试最佳实践

### 7.1 测试原则

1. **独立性**：每个测试应该独立运行
2. **可重复性**：测试结果应该一致
3. **快速性**：测试应该快速执行
4. **清晰性**：测试名称和断言应该清晰

### 7.2 测试命名

- **测试方法名**：描述测试内容
- **使用 `test_` 前缀**
- **使用描述性名称**：`test_get_secret_from_vault`

### 7.3 断言

- **使用具体的断言**：`assert result["success"] is True`
- **提供有意义的错误消息**：`assert value == expected, f"Expected {expected}, got {value}"`

### 7.4 测试数据

- **使用 Fixtures**：避免硬编码测试数据
- **使用临时文件**：避免污染文件系统
- **清理资源**：测试后清理临时文件

## 8. 持续集成（CI）

### 8.1 GitHub Actions 示例

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.8'
      - name: Install dependencies
        run: |
          pip install -r requirement.txt
      - name: Run tests
        run: |
          pytest --cov=core --cov=utils --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

## 9. 测试覆盖率

### 9.1 生成覆盖率报告

```bash
# HTML 报告
pytest --cov=core --cov=utils --cov-report=html

# 打开报告
# Windows:
start htmlcov/index.html
# Linux/Mac:
open htmlcov/index.html
```

### 9.2 覆盖率目标

- **核心组件**：100%
- **适配器**：主要适配器 > 80%
- **工具类**：100%

## 10. 常见问题

### 10.1 测试失败：找不到模块

**问题**：`ModuleNotFoundError: No module named 'core'`

**解决方案**：
1. 确认在项目根目录运行测试
2. 确认 `PYTHONPATH` 设置正确
3. 使用 `python -m pytest` 运行

### 10.2 测试失败：环境变量未设置

**问题**：`ValueError: The environment variable ... is not set`

**解决方案**：
1. 使用 `mock_env_vars` fixture
2. 使用 `monkeypatch.setenv()` 设置环境变量

### 10.3 测试失败：Vault 连接失败

**问题**：`无法连接到 Vault`

**解决方案**：
1. 使用 `mock_vault_client` fixture
2. 使用 `@patch` 装饰器模拟 Vault 客户端

## 11. 运行测试示例

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_config_loader.py

# 运行并显示覆盖率
pytest --cov=core --cov=utils --cov-report=term-missing

# 运行并生成 HTML 覆盖率报告
pytest --cov=core --cov=utils --cov-report=html
```

## 12. 总结

本项目的测试策略：

1. **全面覆盖**：核心组件 100% 覆盖
2. **隔离测试**：使用 Mock 隔离外部依赖
3. **快速执行**：避免网络请求和文件 I/O
4. **清晰明确**：测试名称和断言清晰
5. **可维护性**：使用 Fixtures 和 Mock 提高可维护性

通过以上测试策略，确保代码质量和功能正确性。

