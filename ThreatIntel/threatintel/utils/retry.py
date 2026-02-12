"""Retry utilities with exponential backoff for API calls and HTTP requests."""

from functools import wraps
from typing import Callable, Type, Tuple
import time

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
import logging

from .logger import get_logger

logger = get_logger(__name__)


def retry_with_backoff(
    max_attempts: int = 3,
    min_wait: float = 1.0,
    max_wait: float = 10.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> Callable:
    """Decorator for retrying functions with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        min_wait: Minimum wait time between retries (seconds)
        max_wait: Maximum wait time between retries (seconds)
        exceptions: Tuple of exception types to retry on

    Returns:
        Decorated function with retry logic

    Example:
        @retry_with_backoff(max_attempts=3, exceptions=(requests.RequestException,))
        def fetch_data(url):
            return requests.get(url)
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
        retry=retry_if_exception_type(exceptions),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )


def simple_retry(func: Callable, max_attempts: int = 3, delay: float = 1.0) -> Callable:
    """Simple retry decorator without dependencies (backup option).

    Args:
        func: Function to wrap
        max_attempts: Maximum number of attempts
        delay: Delay between retries in seconds

    Returns:
        Wrapped function with retry logic
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        last_exception = None
        for attempt in range(max_attempts):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < max_attempts - 1:
                    logger.warning(
                        f"Attempt {attempt + 1}/{max_attempts} failed: {str(e)}. "
                        f"Retrying in {delay}s..."
                    )
                    time.sleep(delay * (attempt + 1))  # Exponential backoff
                else:
                    logger.error(f"All {max_attempts} attempts failed.")
        raise last_exception

    return wrapper
