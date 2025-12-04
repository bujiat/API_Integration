"""
测试密钥获取器
"""

import pytest
import os
import tempfile
from pathlib import Path
from utils.secret_getter import SecretGetter


class TestSecretGetter:
    """测试 SecretGetter 类"""
    
    def test_get_secret_from_vault(self, mock_vault_client):
        """测试从 Vault 获取密钥"""
        getter = SecretGetter(vault_client=mock_vault_client)
        secret = getter.get_secret(vault_path="test/path", env_name="TEST_KEY")
        assert secret == "test_secret_value"
        mock_vault_client.get_secret.assert_called_once_with("test/path")
    
    def test_get_secret_from_env(self, mock_env_vars):
        """测试从环境变量获取密钥"""
        getter = SecretGetter(vault_client=None)
        secret = getter.get_secret(env_name="SENDGRID_API_KEY")
        assert secret == "test_sendgrid_key"
    
    def test_get_secret_vault_fallback_to_env(self, mock_vault_client, mock_env_vars):
        """测试 Vault 失败后降级到环境变量"""
        # 模拟 Vault 失败
        mock_vault_client.get_secret.side_effect = Exception("Vault error")
        
        getter = SecretGetter(vault_client=mock_vault_client)
        secret = getter.get_secret(
            vault_path="test/path",
            env_name="SENDGRID_API_KEY"
        )
        assert secret == "test_sendgrid_key"
    
    def test_get_secret_no_source(self, clean_env):
        """测试没有密钥源时抛出异常"""
        getter = SecretGetter(vault_client=None)
        with pytest.raises(ValueError) as exc_info:
            getter.get_secret(env_name="NONEXISTENT_KEY")
        assert "not set" in str(exc_info.value)
    
    def test_get_secret_no_vault_no_env(self, clean_env):
        """测试既没有 Vault 也没有环境变量"""
        getter = SecretGetter(vault_client=None)
        with pytest.raises(ValueError) as exc_info:
            getter.get_secret()
        assert "Unable to obtain" in str(exc_info.value)
    
    def test_load_env_file(self, temp_config_dir, clean_env):
        """测试自动加载 .env 文件"""
        # 创建 .env 文件
        env_file = Path(temp_config_dir) / ".env"
        env_file.write_text("TEST_KEY=test_value_from_env_file\n", encoding="utf-8")
        
        # 切换到临时目录
        original_cwd = os.getcwd()
        try:
            os.chdir(temp_config_dir)
            # 重置类变量以允许重新加载
            SecretGetter._env_file_checked = False
            
            getter = SecretGetter(vault_client=None)
            # 手动触发加载（通过 get_secret）
            # 注意：由于类变量，可能需要手动调用
            SecretGetter._load_env_file_if_needed()
            
            # 验证环境变量已加载
            assert os.getenv("TEST_KEY") == "test_value_from_env_file"
        finally:
            os.chdir(original_cwd)
            SecretGetter._env_file_checked = False

