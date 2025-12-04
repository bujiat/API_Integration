"""
测试 API 日志记录器
"""

import pytest
import json
import tempfile
from pathlib import Path
from utils.api_logger import ApiLogger


class TestApiLogger:
    """测试 ApiLogger 类"""
    
    def test_log_call(self):
        """测试记录 API 调用开始"""
        logger = ApiLogger(log_file="test_logs.jsonl")
        
        log_entry = logger.log_call(
            api_type="email",
            provider="sendgrid",
            action="send_email",
            request={"to": "test@example.com"},
            retry_count=0
        )
        
        assert log_entry["api_type"] == "email"
        assert log_entry["provider"] == "sendgrid"
        assert log_entry["action"] == "send_email"
        assert log_entry["request"]["to"] == "test@example.com"
        assert "timestamp" in log_entry
        assert "start_time" in log_entry
    
    def test_log_result(self, temp_config_dir):
        """测试记录 API 调用结果"""
        log_file = Path(temp_config_dir) / "test_logs.jsonl"
        logger = ApiLogger(log_file=str(log_file))
        
        log_entry = logger.log_call(
            api_type="email",
            provider="sendgrid",
            action="send_email",
            request={"to": "test@example.com"},
            retry_count=0
        )
        
        logger.log_result(
            log_entry=log_entry,
            response={"success": True, "message_id": "msg123"},
            error=None
        )
        
        # 验证日志文件已创建
        assert log_file.exists()
        
        # 读取并验证日志内容
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 1
            
            log_data = json.loads(lines[0])
            assert log_data["api_type"] == "email"
            assert log_data["success"] is True
            assert log_data["response"]["message_id"] == "msg123"
            assert "duration_ms" in log_data
            assert log_data["error"] is None
    
    def test_log_result_with_error(self, temp_config_dir):
        """测试记录错误结果"""
        log_file = Path(temp_config_dir) / "test_logs.jsonl"
        logger = ApiLogger(log_file=str(log_file))
        
        log_entry = logger.log_call(
            api_type="email",
            provider="sendgrid",
            action="send_email",
            request={"to": "test@example.com"},
            retry_count=0
        )
        
        logger.log_result(
            log_entry=log_entry,
            response={"success": False},
            error="Connection timeout"
        )
        
        # 验证日志内容
        with open(log_file, "r", encoding="utf-8") as f:
            log_data = json.loads(f.readline())
            assert log_data["success"] is False
            assert log_data["error"] == "Connection timeout"
    
    def test_log_multiple_calls(self, temp_config_dir):
        """测试记录多次调用"""
        log_file = Path(temp_config_dir) / "test_logs.jsonl"
        logger = ApiLogger(log_file=str(log_file))
        
        # 记录多次调用
        for i in range(3):
            log_entry = logger.log_call(
                api_type="email",
                provider="sendgrid",
                action="send_email",
                request={"to": f"test{i}@example.com"},
                retry_count=0
            )
            logger.log_result(
                log_entry=log_entry,
                response={"success": True},
                error=None
            )
        
        # 验证日志文件包含3条记录
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 3
            
            for i, line in enumerate(lines):
                log_data = json.loads(line)
                assert log_data["request"]["to"] == f"test{i}@example.com"

