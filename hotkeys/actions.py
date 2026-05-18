"""
hotkeys/actions.py
------------------
Concrete action functions triggered by global hotkeys.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from core.logger import get_logger

if TYPE_CHECKING:
    from tabs.tab_history import TabHistory
    from tabs.tab_creator import TabCreator
    from tabs.com_helper   import get_explorer_windows
    from hook.hook_manager  import HookManager

log = get_logger(__name__)


def make_actions(hook_manager, tab_creator, tab_history, get_windows_fn):
    """
    Factory that returns a dict of action callables.
    This avoids circular imports by accepting dependencies as arguments.
    """

    def toggle_hook() -> None:
        log.info("Hotkey: toggle_hook")
        hook_manager.toggle()

    def duplicate_tab() -> None:
        log.info("Hotkey: duplicate_tab")
        try:
            windows = get_windows_fn()
            if not windows:
                log.warning("duplicate_tab: no Explorer window found.")
                return
            target = windows[-1]
            path = target.path
            if not path:
                log.warning("duplicate_tab: could not determine active tab path.")
                return
            tab_creator.open_in_new_tab(target.hwnd, path)
        except Exception as exc:
            log.error("duplicate_tab error: %s", exc, exc_info=True)

    def reopen_closed() -> None:
        log.info("Hotkey: reopen_closed_tab")
        path = tab_history.pop()
        if not path:
            log.info("reopen_closed: history is empty.")
            return
        windows = get_windows_fn()
        if not windows:
            log.warning("reopen_closed: no Explorer window available.")
            # Put it back
            tab_history.push(path)
            return
        tab_creator.open_in_new_tab(windows[-1].hwnd, path)

    return {
        "toggle_hook":   toggle_hook,
        "duplicate_tab": duplicate_tab,
        "reopen_closed": reopen_closed,
    }
