
from typing import Callable, Any
import logging

logger = logging.getLogger(__name__)


def safe_execute(fn: Callable[[], Any]) -> Any:
    """Execute a callable and convert exceptions into controlled errors.

    This wrapper logs exceptions for debugging and re-raises them.
    """
    try:
        return fn()
    except Exception as exc:
        logger.exception("safe_execute caught exception")
        raise
