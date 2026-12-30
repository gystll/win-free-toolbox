"""Windows 免费百宝箱（防坑版）程序入口。"""

from __future__ import annotations

import sys

from ui.app import ToolboxApp


def _enable_windows_dpi_awareness() -> None:
    """在高分屏（如 2K/4K 或 125%/150% 缩放笔记本）上保持字体清晰不发虚。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> None:
    _enable_windows_dpi_awareness()
    app = ToolboxApp()
    app.mainloop()


if __name__ == "__main__":
    main()
