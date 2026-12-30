"""可复用的现代卡片、弹窗、可排序文件列表等 CustomTkinter 组件。"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import customtkinter as ctk

from core.win_tools import ToolboxError, open_folder_and_select, open_path
from ui import theme


def center_window(win: ctk.CTkToplevel, parent: ctk.CTk | ctk.CTkToplevel, width: int, height: int) -> None:
    win.update_idletasks()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = px + max(0, (pw - width) // 2)
    y = py + max(0, (ph - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


class MessageDialog(ctk.CTkToplevel):
    """统一的圆角中文提示框（替代老旧系统弹窗）。"""

    def __init__(
        self,
        parent: ctk.CTk,
        title: str,
        message: str,
        kind: str = "info",
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=theme.BG_APP)
        self.transient(parent)

        icon_map = {
            "info": ("💡", theme.ACCENT_BLUE),
            "success": ("✅", theme.ACCENT_GREEN),
            "error": ("⚠️", theme.ACCENT_RED),
        }
        icon, accent = icon_map.get(kind, icon_map["info"])

        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 8))

        ctk.CTkLabel(header, text=icon, font=theme.font(24)).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            header,
            text=title,
            font=theme.font(17, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            card,
            text=message,
            font=theme.font(14),
            text_color=theme.TEXT_SECONDARY,
            justify="left",
            wraplength=410,
            anchor="w",
        ).pack(fill="x", padx=22, pady=(4, 18))

        ctk.CTkButton(
            card,
            text="我知道了",
            font=theme.font(14, "bold"),
            height=38,
            width=120,
            corner_radius=10,
            fg_color=accent,
            command=self.destroy,
        ).pack(pady=(0, 18))

        center_window(self, parent, 480, 240)
        self.grab_set()
        self.focus_set()


class TeachMeDialog(ctk.CTkToplevel):
    """「教我自己做」科普弹窗，展示 Windows 原生操作步骤与快捷键。"""

    def __init__(
        self,
        parent: ctk.CTk,
        title: str,
        intro: str,
        steps: list[tuple[str, str]],
        anti_pitfall: str = "",
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=theme.BG_APP)
        self.transient(parent)

        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=16,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            card,
            text=f"🎓  {title}",
            font=theme.font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=22, pady=(18, 6))

        ctk.CTkLabel(
            card,
            text=intro,
            font=theme.font(13),
            text_color=theme.TEXT_SECONDARY,
            justify="left",
            wraplength=480,
            anchor="w",
        ).pack(fill="x", padx=22, pady=(0, 12))

        scroll = ctk.CTkScrollableFrame(card, fg_color="transparent", height=250)
        scroll.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        for badge, desc in steps:
            row = ctk.CTkFrame(
                scroll,
                fg_color=theme.BG_TIP,
                corner_radius=10,
                border_width=1,
                border_color=theme.BORDER_TIP,
            )
            row.pack(fill="x", padx=6, pady=5)

            ctk.CTkLabel(
                row,
                text=badge,
                font=theme.font(13, "bold"),
                text_color=theme.ACCENT_BLUE,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(10, 2))

            ctk.CTkLabel(
                row,
                text=desc,
                font=theme.font(13),
                text_color=theme.TEXT_PRIMARY,
                justify="left",
                wraplength=440,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(0, 10))

        if anti_pitfall:
            warn_box = ctk.CTkFrame(card, fg_color=theme.BG_WARN, corner_radius=10)
            warn_box.pack(fill="x", padx=22, pady=(2, 12))
            ctk.CTkLabel(
                warn_box,
                text=f"🛡️ 防坑提醒：{anti_pitfall}",
                font=theme.font(13),
                text_color=theme.TEXT_PRIMARY,
                justify="left",
                wraplength=460,
                anchor="w",
            ).pack(fill="x", padx=12, pady=10)

        ctk.CTkButton(
            card,
            text="学会了，关闭",
            font=theme.font(14, "bold"),
            height=38,
            width=140,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self.destroy,
        ).pack(pady=(4, 16))

        center_window(self, parent, 560, 500)
        self.grab_set()
        self.focus_set()


class ResultDialog(ctk.CTkToplevel):
    """处理完成弹窗，支持一键「打开所在文件夹」和「打开文件」。"""

    def __init__(
        self,
        parent: ctk.CTk,
        title: str,
        summary: str,
        folder_target: Path | None = None,
        file_target: Path | None = None,
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=theme.BG_APP)
        self.transient(parent)

        self._folder_target = folder_target
        self._file_target = file_target

        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=16,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            card,
            text=f"✅  {title}",
            font=theme.font(18, "bold"),
            text_color=theme.ACCENT_GREEN,
            anchor="w",
        ).pack(fill="x", padx=22, pady=(20, 8))

        ctk.CTkLabel(
            card,
            text=summary,
            font=theme.font(14),
            text_color=theme.TEXT_PRIMARY,
            justify="left",
            wraplength=440,
            anchor="w",
        ).pack(fill="x", padx=22, pady=(0, 18))

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=22, pady=(0, 20))

        if self._folder_target is not None or self._file_target is not None:
            ctk.CTkButton(
                btn_row,
                text="📂 打开所在文件夹",
                font=theme.font(14, "bold"),
                height=40,
                corner_radius=10,
                fg_color=theme.ACCENT_BLUE,
                hover_color=theme.ACCENT_BLUE_HOVER,
                command=self._on_open_folder,
            ).pack(side="left", padx=(0, 10))

        if self._file_target is not None and self._file_target.is_file():
            ctk.CTkButton(
                btn_row,
                text="📄 直接打开文件",
                font=theme.font(14),
                height=40,
                corner_radius=10,
                fg_color=theme.ACCENT_GREEN,
                hover_color=theme.ACCENT_GREEN_HOVER,
                command=self._on_open_file,
            ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="完成",
            font=theme.font(14),
            height=40,
            width=84,
            corner_radius=10,
            fg_color=("gray85", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray75", "gray40"),
            command=self.destroy,
        ).pack(side="right")

        center_window(self, parent, 510, 250)
        self.grab_set()
        self.focus_set()

    def _on_open_folder(self) -> None:
        target = self._file_target or self._folder_target
        if target is None:
            return
        try:
            open_folder_and_select(target)
        except ToolboxError as exc:
            MessageDialog(self.master, "打开失败", str(exc), kind="error")

    def _on_open_file(self) -> None:
        if self._file_target is None:
            return
        try:
            open_path(self._file_target)
        except ToolboxError as exc:
            MessageDialog(self.master, "打开失败", str(exc), kind="error")


class SectionCard(ctk.CTkFrame):
    """统一的白底圆角功能卡片，支持右上角嵌入「教我自己做」按钮。"""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        title: str,
        subtitle: str = "",
        teach_command: Callable[[], None] | None = None,
        teach_text: str = "💡 教我自己做",
    ) -> None:
        super().__init__(
            parent,
            fg_color=theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 6))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text=title,
            font=theme.font(17, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")

        if subtitle:
            ctk.CTkLabel(
                title_col,
                text=subtitle,
                font=theme.font(13),
                text_color=theme.TEXT_MUTED,
                justify="left",
                wraplength=560,
                anchor="w",
            ).pack(fill="x", pady=(3, 0))

        if teach_command is not None:
            ctk.CTkButton(
                header,
                text=teach_text,
                font=theme.font(13, "bold"),
                height=32,
                width=124,
                corner_radius=8,
                fg_color=theme.BG_TIP,
                text_color=theme.ACCENT_BLUE,
                border_width=1,
                border_color=theme.BORDER_TIP,
                hover_color=("#DBEAFE", "#1E40AF"),
                command=teach_command,
            ).pack(side="right", padx=(12, 0), anchor="n")

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="x", padx=20, pady=(6, 18))


class FileOrderList(ctk.CTkFrame):
    """支持添加、上下调整顺序、删除的直观文件列表组件（用于图片转 PDF / 合并 PDF）。"""

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        add_callback: Callable[[], list[str]],
        empty_hint: str = "暂未选择文件，请点击下方「添加文件」",
        height: int = 160,
    ) -> None:
        super().__init__(
            parent,
            fg_color=theme.BG_SUBTLE,
            corner_radius=10,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        self._add_callback = add_callback
        self._empty_hint = empty_hint
        self._items: list[Path] = []
        self._selected_index: int | None = None

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=(8, 4))

        ctk.CTkButton(
            toolbar,
            text="➕ 添加文件",
            font=theme.font(13, "bold"),
            height=30,
            width=105,
            corner_radius=8,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_add,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            toolbar,
            text="⬆️ 上移",
            font=theme.font(12),
            height=30,
            width=74,
            corner_radius=8,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._move_up,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            toolbar,
            text="⬇️ 下移",
            font=theme.font(12),
            height=30,
            width=74,
            corner_radius=8,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._move_down,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            toolbar,
            text="🗑️ 移除",
            font=theme.font(12),
            height=30,
            width=74,
            corner_radius=8,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._remove_selected,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            toolbar,
            text="清空",
            font=theme.font(12),
            height=30,
            width=60,
            corner_radius=8,
            fg_color="transparent",
            text_color=theme.TEXT_MUTED,
            hover_color=("gray88", "gray30"),
            command=self.clear,
        ).pack(side="right")

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=height)
        self._scroll.pack(fill="both", expand=True, padx=6, pady=(0, 8))
        self._render()

    def get_paths(self) -> list[Path]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()
        self._selected_index = None
        self._render()

    def _on_add(self) -> None:
        picked = self._add_callback()
        if not picked:
            return
        for p in picked:
            path = Path(p)
            self._items.append(path)
        if self._selected_index is None and self._items:
            self._selected_index = 0
        self._render()

    def _select(self, idx: int) -> None:
        self._selected_index = idx
        self._render()

    def _move_up(self) -> None:
        if self._selected_index is None or self._selected_index <= 0:
            return
        i = self._selected_index
        self._items[i - 1], self._items[i] = self._items[i], self._items[i - 1]
        self._selected_index = i - 1
        self._render()

    def _move_down(self) -> None:
        if self._selected_index is None or self._selected_index >= len(self._items) - 1:
            return
        i = self._selected_index
        self._items[i + 1], self._items[i] = self._items[i], self._items[i + 1]
        self._selected_index = i + 1
        self._render()

    def _remove_selected(self) -> None:
        if self._selected_index is None or not (0 <= self._selected_index < len(self._items)):
            return
        self._items.pop(self._selected_index)
        if not self._items:
            self._selected_index = None
        elif self._selected_index >= len(self._items):
            self._selected_index = len(self._items) - 1
        self._render()

    def _render(self) -> None:
        for child in self._scroll.winfo_children():
            child.destroy()

        if not self._items:
            ctk.CTkLabel(
                self._scroll,
                text=self._empty_hint,
                font=theme.font(13),
                text_color=theme.TEXT_MUTED,
            ).pack(pady=42)
            return

        for idx, path in enumerate(self._items):
            is_sel = idx == self._selected_index
            btn = ctk.CTkButton(
                self._scroll,
                text=f"  {idx + 1}.  {path.name}",
                font=theme.font(13, "bold" if is_sel else "normal"),
                height=32,
                anchor="w",
                corner_radius=8,
                fg_color=theme.NAV_ACTIVE_BG if is_sel else "transparent",
                text_color=theme.NAV_ACTIVE_TEXT if is_sel else theme.TEXT_PRIMARY,
                hover_color=theme.NAV_HOVER_BG,
                command=lambda i=idx: self._select(i),
            )
            btn.pack(fill="x", padx=4, pady=2)
