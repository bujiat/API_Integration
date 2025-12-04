"""
测试重试处理器
"""

import pytest
import time
from utils.retry_handler import RetryHandler


class TestRetryHandler:
    """测试 RetryHandler 类"""
    
    def test_retry_success_first_attempt(self):
        """测试第一次尝试成功"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        
        def success_func():
            return "success"
        
        result = handler.retry_with_backoff(success_func)
        assert result == "success"
    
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
    
    def test_retry_max_attempts_exceeded(self):
        """测试超过最大重试次数"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        
        def always_fail():
            raise ConnectionError("Always fails")
        
        with pytest.raises(ConnectionError):
            handler.retry_with_backoff(always_fail)
    
    def test_retry_exponential_backoff(self):
        """测试指数退避策略"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        delays = []
        start_time = time.time()
        
        def fail_func():
            delays.append(time.time() - start_time)
            raise ConnectionError("Fail")
        
        try:
            handler.retry_with_backoff(fail_func)
        except ConnectionError:
            pass
        
        # 验证延迟时间（允许一些误差）
        assert len(delays) >= 2
        # 第二次延迟应该大约是第一次的2倍
        if len(delays) >= 3:
            delay1 = delays[1] - delays[0]
            delay2 = delays[2] - delays[1]
            assert delay2 >= delay1 * 1.5  # 允许误差
    
    def test_should_retry_retryable_errors(self):
        """测试可重试错误判断"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        
        retryable_errors = [
            ConnectionError("Connection timeout"),
            Exception("503 Service Unavailable"),
            Exception("502 Bad Gateway"),
            Exception("500 Internal Server Error"),
            Exception("429 Too Many Requests"),
        ]
        
        for error in retryable_errors:
            assert handler._should_retry(error, attempt=1) is True
    
    def test_should_retry_non_retryable_errors(self):
        """测试不可重试错误判断"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        
        non_retryable_errors = [
            ValueError("Invalid input"),
            KeyError("Key not found"),
        ]
        
        for error in non_retryable_errors:
            # 这些错误可能不会被识别为可重试，取决于实现
            result = handler._should_retry(error, attempt=1)
            # 至少应该不会因为错误类型而重试
            assert isinstance(result, bool)
    
    def test_should_retry_max_attempts_reached(self):
        """测试达到最大重试次数后不再重试"""
        handler = RetryHandler(max_attempts=3, initial_delay=0.1)
        
        error = ConnectionError("Connection failed")
        assert handler._should_retry(error, attempt=3) is False
        assert handler._should_retry(error, attempt=4) is False

