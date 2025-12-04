"""
测试配置加载器
"""

import pytest
import tempfile
import os
from pathlib import Path
from core.config_loader import ConfigLoader


class TestConfigLoader:
    """测试 ConfigLoader 类"""
    
    def test_load_config_success(self, temp_config_dir, sample_config_yaml):
        """测试成功加载配置文件"""
        config_file = Path(temp_config_dir) / "test_config.yaml"
        config_file.write_text(sample_config_yaml, encoding="utf-8")
        
        loader = ConfigLoader(str(config_file))
        assert loader.config is not None
        assert loader.get_section("email")["provider"] == "sendgrid"
    
    def test_load_config_file_not_found(self):
        """测试配置文件不存在"""
        with pytest.raises(Exception) as exc_info:
            ConfigLoader("nonexistent_config.yaml")
        assert "does not exist" in str(exc_info.value).lower()
    
    def test_get_section(self, temp_config_dir, sample_config_yaml):
        """测试获取配置节"""
        config_file = Path(temp_config_dir) / "test_config.yaml"
        config_file.write_text(sample_config_yaml, encoding="utf-8")
        
        loader = ConfigLoader(str(config_file))
        email_config = loader.get_section("email")
        assert email_config["provider"] == "sendgrid"
        assert email_config["fallback"] == "mailgun"
    
    def test_get_nested_key(self, temp_config_dir, sample_config_yaml):
        """测试获取嵌套键"""
        config_file = Path(temp_config_dir) / "test_config.yaml"
        config_file.write_text(sample_config_yaml, encoding="utf-8")
        
        loader = ConfigLoader(str(config_file))
        # ConfigLoader 不支持点号分隔的嵌套键，测试 get_section
        vault_config = loader.get_section("vault")
        assert vault_config["url"] == "http://localhost:8200"
    
    def test_get_default_value(self, temp_config_dir, sample_config_yaml):
        """测试获取默认值"""
        config_file = Path(temp_config_dir) / "test_config.yaml"
        config_file.write_text(sample_config_yaml, encoding="utf-8")
        
        loader = ConfigLoader(str(config_file))
        nonexistent = loader.get("nonexistent", "default")
        assert nonexistent == "default"
    
    def test_reload_config(self, temp_config_dir, sample_config_yaml):
        """测试重新加载配置"""
        config_file = Path(temp_config_dir) / "test_config.yaml"
        config_file.write_text(sample_config_yaml, encoding="utf-8")
        
        loader = ConfigLoader(str(config_file))
        original_provider = loader.get_section("email")["provider"]
        
        # 修改配置文件
        new_config = sample_config_yaml.replace("sendgrid", "mailgun")
        config_file.write_text(new_config, encoding="utf-8")
        
        # 重新加载
        loader.reload()
        new_provider = loader.get_section("email")["provider"]
        assert new_provider == "mailgun"
        assert new_provider != original_provider

