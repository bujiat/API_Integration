"""
测试邮件 API 管理器
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from core.email_api_manager import EmailApiManager


class TestEmailApiManager:
    """测试 EmailApiManager 类"""
    
    @patch('core.email_api_manager.ConfigLoader')
    @patch('core.email_api_manager.SecretGetter')
    def test_init_with_env_vars(self, mock_secret_getter, mock_config_loader):
        """测试使用环境变量初始化"""
        # 模拟配置
        mock_config = Mock()
        mock_config.get_section.return_value = {
            "provider": "sendgrid",
            "fallback": None,
            "api_key_env": "SENDGRID_API_KEY",
            "default_from": "test@example.com"
        }
        mock_config_loader.return_value = mock_config
        
        # 模拟密钥获取器
        mock_getter = Mock()
        mock_getter.get_secret.return_value = "test_api_key"
        mock_secret_getter.return_value = mock_getter
        
        manager = EmailApiManager()
        assert manager.default_from == "test@example.com"
    
    @patch('core.email_api_manager.ConfigLoader')
    @patch('core.email_api_manager.SecretGetter')
    @patch('core.email_api_manager.SendGridAdapter')
    def test_send_email_success(self, mock_adapter_class, mock_secret_getter, mock_config_loader):
        """测试成功发送邮件"""
        # 模拟配置
        mock_config = Mock()
        mock_config.get_section.return_value = {
            "provider": "sendgrid",
            "fallback": None,
            "api_key_env": "SENDGRID_API_KEY",
            "default_from": "test@example.com"
        }
        mock_config_loader.return_value = mock_config
        
        # 模拟适配器
        mock_adapter = Mock()
        mock_adapter.send.return_value = {
            "success": True,
            "message_id": "msg123",
            "status_code": 202
        }
        mock_adapter_class.return_value = mock_adapter
        
        # 模拟密钥获取器
        mock_getter = Mock()
        mock_getter.get_secret.return_value = "test_api_key"
        mock_secret_getter.return_value = mock_getter
        
        manager = EmailApiManager()
        result = manager.send_email(
            to="recipient@example.com",
            subject="Test",
            content="Test content"
        )
        
        assert result["success"] is True
        assert result["message_id"] == "msg123"
        mock_adapter.send.assert_called_once()
    
    @patch('core.email_api_manager.ConfigLoader')
    @patch('core.email_api_manager.SecretGetter')
    @patch('core.email_api_manager.SendGridAdapter')
    @patch('core.email_api_manager.MailgunAdapter')
    def test_send_email_fallback(self, mock_mailgun_class, mock_sendgrid_class, 
                                 mock_secret_getter, mock_config_loader):
        """测试主服务商失败后切换到备用服务商"""
        # 模拟配置
        mock_config = Mock()
        mock_config.get_section.return_value = {
            "provider": "sendgrid",
            "fallback": "mailgun",
            "api_key_env": "SENDGRID_API_KEY",
            "default_from": "test@example.com"
        }
        mock_config_loader.return_value = mock_config
        
        # 模拟 SendGrid 失败
        mock_sendgrid = Mock()
        mock_sendgrid.send.side_effect = Exception("SendGrid failed")
        mock_sendgrid_class.return_value = mock_sendgrid
        
        # 模拟 Mailgun 成功
        mock_mailgun = Mock()
        mock_mailgun.send.return_value = {
            "success": True,
            "message_id": "msg456",
            "status_code": 200
        }
        mock_mailgun_class.return_value = mock_mailgun
        
        # 模拟密钥获取器
        mock_getter = Mock()
        mock_getter.get_secret.return_value = "test_api_key"
        mock_secret_getter.return_value = mock_getter
        
        manager = EmailApiManager()
        result = manager.send_email(
            to="recipient@example.com",
            subject="Test",
            content="Test content"
        )
        
        assert result["success"] is True
        assert result["message_id"] == "msg456"
        mock_mailgun.send.assert_called_once()

