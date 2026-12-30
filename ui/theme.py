"""主题配色与跨平台中文字体配置。"""

from __future__ import annotations

import sys
import customtkinter as ctk

# 现代浅色卡片配色（同时兼容深色模式元组）
BG_APP = ("#F3F6FA", "#111827")
BG_SIDEBAR = ("#FFFFFF", "#1F2937")
BG_CARD = ("#FFFFFF", "#1E293B")
BG_SUBTLE = ("#F8FAFC", "#0F172A")
BG_TIP = ("#EFF6FF", "#172554")
BG_WARN = ("#FFFBEB", "#451A03")
BG_SUCCESS_SOFT = ("#ECFDF5", "#064E3B")

BORDER_CARD = ("#E2E8F0", "#334155")
BORDER_TIP = ("#BFDBFE", "#1D4ED8")

TEXT_PRIMARY = ("#0F172A", "#F8FAFC")
TEXT_SECONDARY = ("#475569", "#CBD5E1")
TEXT_MUTED = ("#64748B", "#94A3B8")

ACCENT_BLUE = ("#2563EB", "#3B82F6")
ACCENT_BLUE_HOVER = ("#1D4ED8", "#2563EB")
ACCENT_GREEN = ("#059669", "#10B981")
ACCENT_GREEN_HOVER = ("#047857", "#059669")
ACCENT_AMBER = ("#D97706", "#F59E0B")
ACCENT_AMBER_HOVER = ("#B45309", "#D97706")
ACCENT_RED = ("#DC2626", "#EF4444")
ACCENT_RED_HOVER = ("#B91C1C", "#DC2626")

NAV_ACTIVE_BG = ("#EFF6FF", "#1E3A8A")
NAV_ACTIVE_TEXT = ("#1D4ED8", "#93C5FD")
NAV_IDLE_TEXT = ("#334155", "#E2E8F0")
NAV_HOVER_BG = ("#F1F5F9", "#334155")


def get_font_family() -> str:
    if sys.platform == "win32":
        return "Microsoft YaHei UI"
    if sys.platform == "darwin":
        return "PingFang SC"
    return "Noto Sans CJK SC"


def font(size: int = 14, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=get_font_family(), size=size, weight=weight)
