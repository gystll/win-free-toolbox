"""Windows 平台系统调用、快捷键模拟与路径辅助模块。"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Sequence

from PIL import ImageGrab


class ToolboxError(Exception):
    """面向新手的友好中文异常，所有可预期错误统一包装为此异常。"""


def is_windows() -> bool:
    return sys.platform == "win32"


def resource_path(relative_path: str) -> Path:
    """兼容开发环境与 PyInstaller --onefile 打包后的资源路径。"""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative_path


def get_desktop_dir() -> Path:
    """获取桌面目录（兼容 Windows OneDrive 重定向桌面）。"""
    if is_windows():
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw_val, _ = winreg.QueryValueEx(key, "Desktop")
                expanded = Path(os.path.expandvars(str(raw_val)))
                if expanded.exists():
                    return expanded
        except Exception:
            pass
    desktop = Path.home() / "Desktop"
    if desktop.exists():
        return desktop
    return Path.home()


def make_unique_path(target: Path) -> Path:
    """若目标文件/文件夹已存在，自动追加 (1), (2)... 避免误覆盖。"""
    if not target.exists():
        return target
    parent = target.parent
    stem = target.stem
    suffix = target.suffix
    idx = 1
    while True:
        candidate = parent / f"{stem} ({idx}){suffix}"
        if not candidate.exists():
            return candidate
        idx += 1


def format_size(size_bytes: int) -> str:
    """将字节数格式化为易读的文件大小。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def open_path(target: str | Path) -> None:
    """使用系统默认方式打开文件或文件夹。"""
    path = Path(target)
    if not path.exists():
        raise ToolboxError(f"找不到路径：{path}")
    try:
        if is_windows():
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as exc:
        raise ToolboxError(f"无法打开路径：{path}\n原因：{exc}") from exc


def open_folder_and_select(target: str | Path) -> None:
    """在文件管理器中打开所在文件夹，在 Windows 下自动高亮选中目标文件。"""
    path = Path(target)
    if not path.exists():
        parent = path.parent
        if parent.exists():
            open_path(parent)
            return
        raise ToolboxError(f"找不到文件或目录：{path}")

    if path.is_dir():
        open_path(path)
        return

    try:
        if is_windows():
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            open_path(path.parent)
    except Exception:
        open_path(path.parent)


def open_windows_uri(uri: str) -> None:
    """打开 Windows ms-* 系统协议 URI。"""
    if not is_windows():
        raise ToolboxError(f"当前运行在非 Windows 系统，无法调用系统协议：{uri}\n请在 Windows 10/11 电脑上运行。")
    try:
        os.startfile(uri)  # type: ignore[attr-defined]
    except Exception as exc:
        raise ToolboxError(f"无法调用系统功能（{uri}）：{exc}") from exc


# --- Windows SendInput 快捷键模拟 ---
_VK_LWIN = 0x5B
_VK_SHIFT = 0x10
_VK_MENU = 0x12  # Alt
_VK_G = 0x47
_VK_R = 0x52
_VK_S = 0x53
_KEYEVENTF_KEYUP = 0x0002
_INPUT_KEYBOARD = 1


def _send_hotkey_win32(vk_codes: Sequence[int]) -> None:
    """使用 Windows 原生 user32 SendInput 模拟组合键，不依赖第三方钩子库。"""
    if not is_windows():
        raise ToolboxError("快捷键模拟仅支持在 Windows 10/11 电脑上运行。")

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", ctypes.c_ushort),
            ("wScan", ctypes.c_ushort),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_ulong),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", ctypes.c_ulong),
            ("wParamL", ctypes.c_ushort),
            ("wParamH", ctypes.c_ushort),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", _INPUT_UNION)]

    extra = ctypes.c_ulong(0)
    inputs: list[INPUT] = []
    # 按下所有键
    for vk in vk_codes:
        ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=ctypes.pointer(extra))
        inputs.append(INPUT(type=_INPUT_KEYBOARD, union=_INPUT_UNION(ki=ki)))
    # 逆序松开所有键
    for vk in reversed(vk_codes):
        ki = KEYBDINPUT(
            wVk=vk, wScan=0, dwFlags=_KEYEVENTF_KEYUP, time=0, dwExtraInfo=ctypes.pointer(extra)
        )
        inputs.append(INPUT(type=_INPUT_KEYBOARD, union=_INPUT_UNION(ki=ki)))

    arr = (INPUT * len(inputs))(*inputs)
    sent = ctypes.windll.user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))
    if sent != len(inputs):
        raise ToolboxError("模拟快捷键失败，可能被安全软件拦截，请尝试直接手动按下快捷键。")


def trigger_instant_screenshot() -> None:
    """触发 Windows 自带区域截图（优先 ms-screenclip:，失败则模拟 Win+Shift+S）。"""
    if not is_windows():
        raise ToolboxError("当前为非 Windows 环境，无法呼出 Windows 自带截图工具。\n打包为 .exe 在 Windows 上运行时将自动唤醒截图。")
    try:
        os.startfile("ms-screenclip:")  # type: ignore[attr-defined]
    except Exception:
        _send_hotkey_win32((_VK_LWIN, _VK_SHIFT, _VK_S))


def trigger_gamebar_recording() -> None:
    """唤醒 Windows 自带 Xbox Game Bar 录屏面板（Win+G）。"""
    if not is_windows():
        raise ToolboxError("当前为非 Windows 环境，无法唤醒 Xbox Game Bar。\n在 Windows 上可直接按 Win + G 或使用 .exe 按钮。")
    try:
        _send_hotkey_win32((_VK_LWIN, _VK_G))
    except Exception:
        open_windows_uri("ms-gamebar:")


def trigger_snipping_tool_app() -> None:
    """打开 Windows 自带「截图工具」应用（Win11 原生支持录屏）。"""
    if not is_windows():
        raise ToolboxError("当前为非 Windows 环境，无法打开 Windows「截图工具」。")
    for cmd in (["SnippingTool.exe"], ["explorer.exe", "ms-screenclip:"]):
        try:
            subprocess.Popen(cmd)
            return
        except Exception:
            continue
    raise ToolboxError("未能打开系统「截图工具」，请尝试在开始菜单搜索「截图工具」或按 Win + G。")


def trigger_direct_record_toggle() -> None:
    """模拟 Win + Alt + R 直接开始或停止 Xbox Game Bar 录屏。"""
    if not is_windows():
        raise ToolboxError("当前为非 Windows 环境，无法执行 Win + Alt + R。")
    _send_hotkey_win32((_VK_LWIN, _VK_MENU, _VK_R))


def capture_fullscreen_to_desktop() -> Path:
    """截取当前全屏并保存到桌面，返回保存后的文件路径。"""
    desktop = get_desktop_dir()
    desktop.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = make_unique_path(desktop / f"延时截屏_{timestamp}.png")

    try:
        time.sleep(0.05)
        img = ImageGrab.grab(all_screens=True)
    except TypeError:
        img = ImageGrab.grab()
    except Exception as exc:
        raise ToolboxError(
            f"全屏截取失败：{exc}\n请确认当前处于桌面会话中。"
        ) from exc

    try:
        img.save(output_path, format="PNG")
    except PermissionError as exc:
        raise ToolboxError(f"没有权限将截图保存到桌面：{output_path}") from exc
    except Exception as exc:
        raise ToolboxError(f"保存截图文件失败：{exc}") from exc

    return output_path


def open_installed_apps_settings() -> None:
    """打开 Windows 设置 -> 应用 -> 已安装的应用，方便卸载流氓软件。"""
    if not is_windows():
        raise ToolboxError("当前为非 Windows 环境，无法打开 Windows「已安装的应用」设置页。")
    try:
        os.startfile("ms-settings:appsfeatures")  # type: ignore[attr-defined]
    except Exception:
        try:
            subprocess.Popen(["control", "appwiz.cpl"])
        except Exception as exc:
            raise ToolboxError(f"无法打开应用管理页面：{exc}") from exc
