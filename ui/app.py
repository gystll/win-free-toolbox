"""主窗口与左侧导航栏框架。"""

from __future__ import annotations

import customtkinter as ctk

from core.win_tools import is_windows, resource_path
from ui import theme
from ui.pages.archive_page import ArchivePage
from ui.pages.capture_page import CapturePage
from ui.pages.image_page import ImagePage
from ui.pages.pdf_page import PdfPage
from ui.pages.tips_page import TipsPage


class ToolboxApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("Light")
        ctk.set_default_color_theme("blue")

        self.title("Windows 免费百宝箱（防坑版）")
        self.geometry("1040x720")
        self.minsize(900, 600)
        self.configure(fg_color=theme.BG_APP)

        self._apply_window_icon()
        self._center_on_screen(1040, 720)

        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._pages: dict[str, ctk.CTkScrollableFrame] = {}
        self._current_key: str = ""

        self._build_layout()
        self.select_page("capture")

    def _apply_window_icon(self) -> None:
        if not is_windows():
            return
        ico = resource_path("assets/app.ico")
        if ico.exists():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass

    def _center_on_screen(self, width: int, height: int) -> None:
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(0, (sw - width) // 2)
        y = max(0, (sh - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- 左侧导航栏 ---
        sidebar = ctk.CTkFrame(
            self,
            width=242,
            corner_radius=0,
            fg_color=theme.BG_SIDEBAR,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(22, 16))

        ctk.CTkLabel(
            brand,
            text="🧰 免费百宝箱",
            font=theme.font(20, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")

        badge = ctk.CTkLabel(
            brand,
            text="防坑版 · 纯本地离线 · 无广告",
            font=theme.font(11, "bold"),
            fg_color=theme.BG_TIP,
            text_color=theme.ACCENT_BLUE,
            corner_radius=8,
            height=26,
        )
        badge.pack(fill="x", pady=(8, 0))

        # 导航菜单
        nav_container = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav_container.pack(fill="x", padx=12, pady=(4, 12))

        nav_items = [
            ("capture", "📸  截屏与录屏"),
            ("archive", "📦  文件解压与压缩"),
            ("pdf", "📄  PDF 免费工具箱"),
            ("image", "🖼️  图片小助手"),
            ("tips", "🛡️  防坑与宝藏快捷键"),
        ]

        for key, label in nav_items:
            btn = ctk.CTkButton(
                nav_container,
                text=label,
                font=theme.font(14, "bold"),
                height=44,
                corner_radius=10,
                anchor="w",
                fg_color="transparent",
                text_color=theme.NAV_IDLE_TEXT,
                hover_color=theme.NAV_HOVER_BG,
                command=lambda k=key: self.select_page(k),
            )
            btn.pack(fill="x", pady=4)
            self._nav_buttons[key] = btn

        # 底部离线承诺 & 外观切换
        footer = ctk.CTkFrame(sidebar, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=14, pady=18)

        safe_box = ctk.CTkFrame(footer, fg_color=theme.BG_SUCCESS_SOFT, corner_radius=10)
        safe_box.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            safe_box,
            text="🔒 100% 本地离线运行\n不联网 · 不上传文件 · 永久免费",
            font=theme.font(11),
            text_color=theme.ACCENT_GREEN,
            justify="left",
        ).pack(padx=10, pady=8, anchor="w")

        mode_row = ctk.CTkFrame(footer, fg_color="transparent")
        mode_row.pack(fill="x")
        ctk.CTkLabel(
            mode_row,
            text="界面外观：",
            font=theme.font(12),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left")

        mode_seg = ctk.CTkSegmentedButton(
            mode_row,
            values=["浅色", "深色"],
            font=theme.font(12),
            height=28,
            command=self._on_theme_change,
        )
        mode_seg.set("浅色")
        mode_seg.pack(side="right")

        # --- 右侧内容区域 ---
        self._content_area = ctk.CTkFrame(self, fg_color="transparent")
        self._content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)

        self._pages["capture"] = CapturePage(self._content_area, self)
        self._pages["archive"] = ArchivePage(self._content_area, self)
        self._pages["pdf"] = PdfPage(self._content_area, self)
        self._pages["image"] = ImagePage(self._content_area, self)
        self._pages["tips"] = TipsPage(self._content_area, self)

    def select_page(self, key: str) -> None:
        if key == self._current_key:
            return
        if self._current_key in self._pages:
            self._pages[self._current_key].pack_forget()

        self._current_key = key
        self._pages[key].pack(fill="both", expand=True)

        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(fg_color=theme.NAV_ACTIVE_BG, text_color=theme.NAV_ACTIVE_TEXT)
            else:
                btn.configure(fg_color="transparent", text_color=theme.NAV_IDLE_TEXT)

    def _on_theme_change(self, choice: str) -> None:
        ctk.set_appearance_mode("Dark" if choice == "深色" else "Light")
