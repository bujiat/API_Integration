"""
Retry Processor
Implement an automatic retry mechanism for API calls
"""

import time
from typing import Callable, Any, Optional
from functools import wraps


class RetryHandler:
    def __init__(self, max_attempts: int = 3, initial_delay: float = 1.0):
        self.max_attempts = max_attempts
        self.initial_delay = initial_delay
    
    def retry_with_backoff(
            self,
            func: Callable,
            *args,
            **kwargs
    ) -> Any:
        """
        Use an exponential backoff strategy to retry function calls
        
        Parameters:
            func: The function to be retried
            *args: Positional arguments of the function
            **kwargs: Keyword arguments of the function
        
        Returns:
            The return value of the function
        
        Exceptions:
            If all retries fail, the last exception is thrown
        """
        last_exception = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                result = func(*args, **kwargs)
                if attempt > 1:
                    print(f"[重试成功] 第 {attempt} 次尝试成功")
                return result
                
            except Exception as e:
                last_exception = e
                
                if attempt == self.max_attempts:
                    print(f"[重试失败] 已重试 {attempt} 次，全部失败")
                    break
                
                if not self._should_retry(e, attempt):
                    print(f"[不重试] 错误类型不可重试: {str(e)[:50]}")
                    raise e
                
                delay = self.initial_delay * (2 ** (attempt - 1))
                print(f"[重试] 第 {attempt} 次尝试失败，{delay} 秒后重试... 错误: {str(e)[:50]}")
                time.sleep(delay)
        
        raise last_exception
    
    def _should_retry(self, exception: Exception, attempt: int) -> bool:
        """
        Determine whether a retry should be performed

        Parameters:
            exception: The caught exception
            attempt: The current number of attempts
        
        Return:
            bool: Whether a retry should be performed
        """
        if attempt >= self.max_attempts:
            return False
        
        error_str = str(exception).lower()
        error_type = type(exception).__name__
        
        retryable_errors = [
            'timeout',
            'connection',
            'network',
            '503',  # Service Unavailable
            '502',  # Bad Gateway
            '500',  # Internal Server Error
            '429',  # Too Many Requests
        ]
        
        for retryable in retryable_errors:
            if retryable in error_str or retryable in error_type.lower():
                return True
        
        return False
        