"""
Time utilities for waits and timeouts.
"""
import time
from typing import Callable, Optional


def sleep_seconds(seconds: float) -> None:
    """Block for the given number of seconds."""
    time.sleep(seconds)


def wait_until(
    condition: Callable[[], bool],
    timeout_seconds: float = 10.0,
    poll_interval: float = 0.5,
) -> bool:
    """
    Wait until condition() returns True or timeout.
    Returns True if condition was met, False on timeout.
    """
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(poll_interval)
    return False
