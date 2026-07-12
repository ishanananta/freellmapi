import logging
import time
from functools import wraps
from typing import Callable, TypeVar

T = TypeVar("T")

logger = logging.getLogger("trading.execution")


def retry_with_backoff(
    max_attempts: int = 4,
    base_delay_seconds: float = 1.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
):
    """Retry a call with exponential backoff (1s, 2s, 4s, ...) — covers
    transient connection drops and broker API rate limits without crashing
    the live trading loop. Re-raises the last exception once attempts are
    exhausted so the caller can decide how to handle a persistent failure."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt == max_attempts:
                        break
                    delay = base_delay_seconds * (2 ** (attempt - 1))
                    logger.warning(
                        "%s failed (attempt %d/%d): %s — retrying in %.1fs",
                        func.__name__,
                        attempt,
                        max_attempts,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator
