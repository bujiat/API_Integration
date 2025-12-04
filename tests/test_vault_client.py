"""
测试 Vault 客户端
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from utils.vault_client import VaultClient


class TestVaultClient:
    """测试 VaultClient 类"""
    
    @patch('utils.vault_client.hvac.Client')
    def test_init_success(self, mock_hvac_client):
        """测试成功初始化"""
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = True
        mock_client.sys.list_mounted_secrets_engines.return_value = {
            'data': {
                'secret': {'type': 'kv', 'options': {'version': '2'}},
                'kv': {'type': 'kv', 'options': {'version': '2'}}
            }
        }
        mock_hvac_client.return_value = mock_client
        
        vault_client = VaultClient(
            vault_url="http://localhost:8200",
            vault_token="test_token"
        )
        
        assert vault_client.client == mock_client
        mock_client.token = "test_token"
    
    @patch('utils.vault_client.hvac.Client')
    def test_init_authentication_failed(self, mock_hvac_client):
        """测试认证失败"""
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = False
        mock_hvac_client.return_value = mock_client
        
        with pytest.raises(Exception) as exc_info:
            VaultClient(
                vault_url="http://localhost:8200",
                vault_token="invalid_token"
            )
        assert "无法连接" in str(exc_info.value) or "Token 无效" in str(exc_info.value)
    
    @patch('utils.vault_client.hvac.Client')
    def test_get_secret_success(self, mock_hvac_client):
        """测试成功获取密钥"""
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = True
        mock_client.sys.list_mounted_secrets_engines.return_value = {
            'data': {
                'secret': {'type': 'kv', 'options': {'version': '2'}}
            }
        }
        mock_client.secrets.kv.v2.read_secret_version.return_value = {
            'data': {
                'data': {
                    'value': 'test_secret_value'
                }
            }
        }
        mock_hvac_client.return_value = mock_client
        
        vault_client = VaultClient(
            vault_url="http://localhost:8200",
            vault_token="test_token"
        )
        
        secret = vault_client.get_secret("test/path")
        assert secret == "test_secret_value"
    
    @patch('utils.vault_client.hvac.Client')
    def test_get_secret_with_first_key(self, mock_hvac_client):
        """测试获取密钥（使用第一个键的值）"""
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = True
        mock_client.sys.list_mounted_secrets_engines.return_value = {
            'data': {
                'secret': {'type': 'kv', 'options': {'version': '2'}}
            }
        }
        mock_client.secrets.kv.v2.read_secret_version.return_value = {
            'data': {
                'data': {
                    'SENDGRID_API_KEY': 'test_api_key_value'
                }
            }
        }
        mock_hvac_client.return_value = mock_client
        
        vault_client = VaultClient(
            vault_url="http://localhost:8200",
            vault_token="test_token"
        )
        
        secret = vault_client.get_secret("test/path")
        assert secret == "test_api_key_value"
    
    @patch('utils.vault_client.hvac.Client')
    def test_get_secret_path_not_found(self, mock_hvac_client):
        """测试路径不存在"""
        import hvac
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = True
        mock_client.sys.list_mounted_secrets_engines.return_value = {
            'data': {
                'secret': {'type': 'kv', 'options': {'version': '2'}}
            }
        }
        mock_client.secrets.kv.v2.read_secret_version.side_effect = hvac.exceptions.InvalidPath()
        mock_hvac_client.return_value = mock_client
        
        vault_client = VaultClient(
            vault_url="http://localhost:8200",
            vault_token="test_token"
        )
        
        with pytest.raises(Exception) as exc_info:
            vault_client.get_secret("nonexistent/path")
        assert "不存在" in str(exc_info.value)
    
    @patch('utils.vault_client.hvac.Client')
    def test_detect_mount_point(self, mock_hvac_client):
        """测试自动检测挂载点"""
        mock_client = MagicMock()
        mock_client.is_authenticated.return_value = True
        mock_client.sys.list_mounted_secrets_engines.return_value = {
            'data': {
                'kv': {'type': 'kv', 'options': {'version': '2'}},
                'secret': {'type': 'kv', 'options': {'version': '1'}}
            }
        }
        mock_hvac_client.return_value = mock_client
        
        vault_client = VaultClient(
            vault_url="http://localhost:8200",
            vault_token="test_token"
        )
        
        # 应该优先选择 kv v2
        assert vault_client.mount_point == "kv"

