"""Utility decorators for error handling and retries."""

import time
import functools
from typing import Any, Callable, Optional, Type, Tuple
from src.utils.logger import logger


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_failure: Optional[Callable] = None
):
    """
    Retry decorator with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff: Multiplier for delay (exponential backoff)
        exceptions: Tuple of exceptions to catch
        on_failure: Callback function to execute on final failure
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            last_exception = None

            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts:
                        logger.error(
                            f"Function {func.__name__} failed after {max_attempts} attempts: {str(e)}"
                        )
                        if on_failure:
                            on_failure(e)
                        raise

                    logger.warning(
                        f"Attempt {attempt}/{max_attempts} for {func.__name__} failed: {str(e)}. "
                        f"Retrying in {current_delay}s..."
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff

            raise last_exception

        return wrapper
    return decorator


def log_execution(func: Callable) -> Callable:
    """Log function execution time and status."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        logger.info(f"Starting {func.__name__}")
        start_time = time.time()

        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start_time
            logger.success(f"Completed {func.__name__} in {elapsed:.2f}s")
            return result
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"Failed {func.__name__} after {elapsed:.2f}s: {str(e)}")
            raise

    return wrapper


def rate_limit(calls: int = 10, period: float = 60.0):
    """
    Rate limiting decorator.

    Args:
        calls: Number of calls allowed
        period: Time period in seconds
    """
    def decorator(func: Callable) -> Callable:
        timestamps = []

        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            nonlocal timestamps
            now = time.time()

            # Remove old timestamps
            timestamps = [ts for ts in timestamps if now - ts < period]

            if len(timestamps) >= calls:
                sleep_time = period - (now - timestamps[0])
                logger.warning(f"Rate limit reached. Sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
                timestamps = []

            timestamps.append(time.time())
            return func(*args, **kwargs)

        return wrapper
    return decorator
