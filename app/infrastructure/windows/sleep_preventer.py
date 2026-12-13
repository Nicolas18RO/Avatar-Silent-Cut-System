from __future__ import annotations

import sys

# Windows SDK: keep system/display awake while processing (no permanent power changes).
_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001
_ES_DISPLAY_REQUIRED = 0x00000002
_ACTIVE_FLAGS = _ES_CONTINUOUS | _ES_SYSTEM_REQUIRED | _ES_DISPLAY_REQUIRED


class SleepPreventer:
    """Request that Windows stays awake during active processing."""

    def __init__(self) -> None:
        self._active = False

    @property
    def is_active(self) -> bool:
        return self._active

    def acquire(self) -> None:
        if sys.platform != "win32" or self._active:
            return
        from ctypes import windll

        windll.kernel32.SetThreadExecutionState(_ACTIVE_FLAGS)
        self._active = True

    def release(self) -> None:
        if sys.platform != "win32" or not self._active:
            return
        from ctypes import windll

        windll.kernel32.SetThreadExecutionState(_ES_CONTINUOUS)
        self._active = False
