"""
pytest 配置文件
提供测试用的 fixtures 和配置
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, MagicMock


@pytest.fixture
def temp_config_dir():
    """创建临时配置目录"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_config_yaml():
    """示例配置文件内容"""
    return """
vault:
  url: http://localhost:8200
  token: test_token

email:
  provider: sendgrid
  fallback: mailgun
  api_key_env: SENDGRID_API_KEY
  default_from: test@example.com

storage:
  provider: s3
  fallback: minio
  access_key_env: AWS_ACCESS_KEY_ID
  secret_key_env: AWS_SECRET_ACCESS_KEY
  default_bucket: test-bucket
  region: us-east-1

search:
  provider: google
  api_key_env: GOOGLE_API_KEY
  default_search_engine_id: test_engine_id

signature:
  provider: pandadoc
  fallback: docusign
  api_key_env: PANDADOC_API_KEY

letter:
  provider: lob
  api_key_env: LOB_API_KEY
"""


@pytest.fixture
def mock_vault_client():
    """模拟 Vault 客户端"""
    mock_client = Mock()
    mock_client.get_secret = Mock(return_value="test_secret_value")
    return mock_client


@pytest.fixture
def mock_env_vars(monkeypatch):
    """设置模拟环境变量"""
    env_vars = {
        "SENDGRID_API_KEY": "test_sendgrid_key",
        "AWS_ACCESS_KEY_ID": "test_aws_access_key",
        "AWS_SECRET_ACCESS_KEY": "test_aws_secret_key",
        "GOOGLE_API_KEY": "test_google_key",
        "GOOGLE_SEARCH_ENGINE_ID": "test_engine_id",
        "PANDADOC_API_KEY": "test_pandadoc_key",
        "LOB_API_KEY": "test_lob_key",
    }
    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)
    return env_vars


@pytest.fixture
def clean_env(monkeypatch):
    """清理环境变量"""
    env_vars_to_remove = [
        "SENDGRID_API_KEY",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_SEARCH_ENGINE_ID",
        "PANDADOC_API_KEY",
        "LOB_API_KEY",
    ]
    for key in env_vars_to_remove:
        monkeypatch.delenv(key, raising=False)

