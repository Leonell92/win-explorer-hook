"""
tabs/tab_history.py
-------------------
Thread-safe ring buffer tracking closed tab paths.
Maximum TAB_HISTORY_MAX entries; oldest are evicted silently.
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Optional

from core.constants import TAB_HISTORY_MAX
from core.logger import get_logger

log = get_logger(__name__)


class TabHistory:
    def __init__(self, max_size: int = TAB_HISTORY_MAX) -> None:
        self._max  = max_size
        self._lock = threading.Lock()
        self._buf: deque[str] = deque()

    def push(self, path: str) -> None:
        """Record a closed (or superseded) tab path."""
        if not path:
            return
        with self._lock:
            if len(self._buf) >= self._max:
                self._buf.popleft()
            self._buf.append(path)
            log.debug("TabHistory push: '%s' (size=%d)", path, len(self._buf))

    def pop(self) -> Optional[str]:
        """Return and remove the most recently closed path, or None."""
        with self._lock:
            if self._buf:
                path = self._buf.pop()
                log.debug("TabHistory pop: '%s'", path)
                return path
        return None

    def peek(self) -> Optional[str]:
        """Return but do NOT remove the most recently closed path."""
        with self._lock:
            return self._buf[-1] if self._buf else None

    def load_from_list(self, paths: list[str]) -> None:
        with self._lock:
            self._buf = deque(paths[-self._max:])

    def to_list(self) -> list[str]:
        with self._lock:
            return list(self._buf)

    def __len__(self) -> int:
        with self._lock:
            return len(self._buf)
