"""
网络重试装饰器
"""

import time
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def with_retry(retries=3, delay=2, backoff=2):
    """
    网络请求重试装饰器
    retries: 重试次数
    delay: 初始等待秒数
    backoff: 退避倍数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_err = None
            for i in range(retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_err = e
                    if i < retries - 1:
                        wait = delay * (backoff ** i)
                        logger.warning(f"{func.__name__} 第{i+1}次失败: {e}, {wait}秒后重试")
                        time.sleep(wait)
                    else:
                        logger.error(f"{func.__name__} 最终失败: {e}")
            raise last_err
        return wrapper
    return decorator
