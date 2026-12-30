"""文件解压与压缩页面。"""

from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.archive_tools import ARCHIVE_FILE_TYPES, create_zip_archive, extract_archive
from core.win_tools import ToolboxError, open_path
from ui import theme
from ui.widgets import MessageDialog, ResultDialog, SectionCard, TeachMeDialog


class ArchivePage(ctk.CTkScrollableFrame):
    def __init__(self, parent: ctk.CTkBaseClass, root_app: ctk.CTk) -> None:
        super().__init__(parent, fg_color="transparent")
        self.root_app = root_app
        self._busy = False
        self._build_ui()

    def _build_ui(self) -> None:
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=4, pady=(0, 14))

        ctk.CTkLabel(
            top_row,
            text="📦  文件解压与压缩",
            font=theme.font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="💡 教我自己右键解压/压缩",
            font=theme.font(13, "bold"),
            height=34,
            corner_radius=10,
            fg_color=theme.BG_TIP,
            text_color=theme.ACCENT_BLUE,
            border_width=1,
            border_color=theme.BORDER_TIP,
            hover_color=("#DBEAFE", "#1E40AF"),
            command=self._show_teach_dialog,
        ).pack(side="right")

        # 状态提示栏
        self._status_label = ctk.CTkLabel(
            self,
            text="",
            font=theme.font(13, "bold"),
            text_color=theme.ACCENT_BLUE,
            anchor="w",
        )
        self._status_label.pack(fill="x", padx=8, pady=(0, 6))

        # 1. 一键解压
        card1 = SectionCard(
            self,
            title="1. 一键智能解压（自动防中文乱码 · 不弹广告）",
            subtitle="支持 .zip、.7z、.tar / .tar.gz 等格式。自动在压缩包旁边新建同名文件夹解压，并在完成后自动打开该文件夹。",
            teach_command=self._show_teach_dialog,
        )
        card1.pack(fill="x", padx=4, pady=(0, 14))

        self._extract_btn = ctk.CTkButton(
            card1.body,
            text="📂  选择压缩包并一键解压",
            font=theme.font(15, "bold"),
            height=48,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_extract_click,
        )
        self._extract_btn.pack(fill="x", pady=(4, 4))

        ctk.CTkLabel(
            card1.body,
            text="✨ 特别优化：自动识别 Windows 老式压缩包里的 GBK 中文文件名，告别“乱码文件夹”。",
            font=theme.font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        # 2. 一键打包为 ZIP
        card2 = SectionCard(
            self,
            title="2. 一键打包为标准 ZIP 文件（发微信/邮件最通用）",
            subtitle="把整个文件夹或多个零散文件打包成单个 .zip 压缩包，发给别人直接就能打开。",
            teach_command=self._show_teach_dialog,
        )
        card2.pack(fill="x", padx=4, pady=(0, 14))

        save_opt_row = ctk.CTkFrame(card2.body, fg_color="transparent")
        save_opt_row.pack(fill="x", pady=(2, 10))
        ctk.CTkLabel(
            save_opt_row,
            text="保存位置：",
            font=theme.font(13, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left", padx=(0, 10))

        self._save_dest_var = ctk.StringVar(value="original")
        ctk.CTkRadioButton(
            save_opt_row,
            text="保存到原文件同级目录",
            variable=self._save_dest_var,
            value="original",
            font=theme.font(13),
        ).pack(side="left", padx=(0, 16))
        ctk.CTkRadioButton(
            save_opt_row,
            text="直接保存到桌面",
            variable=self._save_dest_var,
            value="desktop",
            font=theme.font(13),
        ).pack(side="left")

        btn_row = ctk.CTkFrame(card2.body, fg_color="transparent")
        btn_row.pack(fill="x", pady=(2, 0))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        self._zip_folder_btn = ctk.CTkButton(
            btn_row,
            text="📁  选择文件夹打包为 ZIP",
            font=theme.font(14, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_GREEN,
            hover_color=theme.ACCENT_GREEN_HOVER,
            command=self._on_zip_folder_click,
        )
        self._zip_folder_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._zip_files_btn = ctk.CTkButton(
            btn_row,
            text="📄  选择多个文件打包为 ZIP",
            font=theme.font(14, "bold"),
            height=46,
            corner_radius=10,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._on_zip_files_click,
        )
        self._zip_files_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def _set_busy(self, busy: bool, status: str = "") -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        self._extract_btn.configure(state=state)
        self._zip_folder_btn.configure(state=state)
        self._zip_files_btn.configure(state=state)
        self._status_label.configure(text=status)

    def _on_extract_click(self) -> None:
        if self._busy:
            return
        file_path = filedialog.askopenfilename(
            title="选择要解压的压缩包",
            filetypes=ARCHIVE_FILE_TYPES,
        )
        if not file_path:
            return

        self._set_busy(True, f"⏳ 正在解压「{Path(file_path).name}」，请稍候...")

        def worker() -> None:
            try:
                dest_dir, count = extract_archive(
                    file_path,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(0, lambda: self._on_extract_success(dest_dir, count))
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("解压失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("解压出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_extract_success(self, dest_dir: Path, count: int) -> None:
        self._set_busy(False, "")
        try:
            open_path(dest_dir)
        except ToolboxError:
            pass
        ResultDialog(
            self.root_app,
            "解压完成",
            f"已成功解压 {count} 个文件到同名文件夹：\n{dest_dir}",
            folder_target=dest_dir,
        )

    def _on_zip_folder_click(self) -> None:
        if self._busy:
            return
        folder = filedialog.askdirectory(title="选择要打包成 ZIP 的文件夹")
        if not folder:
            return
        self._start_zip_worker([folder])

    def _on_zip_files_click(self) -> None:
        if self._busy:
            return
        files = filedialog.askopenfilenames(title="选择要打包的多个文件")
        if not files:
            return
        self._start_zip_worker(list(files))

    def _start_zip_worker(self, sources: list[str]) -> None:
        save_to_desktop = self._save_dest_var.get() == "desktop"
        self._set_busy(True, "⏳ 正在打包 ZIP 压缩包，请稍候...")

        def worker() -> None:
            try:
                zip_path, count = create_zip_archive(
                    sources,
                    save_to_desktop=save_to_desktop,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(0, lambda: self._on_zip_success(zip_path, count))
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("打包失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("打包出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_zip_success(self, zip_path: Path, count: int) -> None:
        self._set_busy(False, "")
        ResultDialog(
            self.root_app,
            "ZIP 打包完成",
            f"已将 {count} 个文件打包为标准 ZIP：\n{zip_path}",
            folder_target=zip_path.parent,
            file_target=zip_path,
        )

    def _on_worker_error(self, title: str, message: str) -> None:
        self._set_busy(False, "")
        MessageDialog(self.root_app, title, message, kind="error")

    def _show_teach_dialog(self) -> None:
        TeachMeDialog(
            self.root_app,
            title="教我自己做：Windows 自带解压与压缩",
            intro="其实 Windows 10 和 11 已经内置了解压和压缩功能，日常收到 .zip 文件根本不用安装任何解压软件：",
            steps=[
                (
                    "方法一：右键「全部解压缩」（最干净）",
                    "找到 .zip 文件 → 鼠标右键点击它 → 选择「全部解压缩...」→ 点击右下角「提取」，系统就会自动解压并打开文件夹。\n"
                    "（注意：Windows 11 23H2 及以上版本，右键已原生支持解压 .7z 和 .rar！）",
                ),
                (
                    "方法二：直接右键「压缩为 ZIP 文件」",
                    "选中你想打包的文件夹或多个文件 → 鼠标右键 →\n"
                    "• Windows 11：直接点击「压缩为 -> ZIP 文件」\n"
                    "• Windows 10：鼠标移到「发送到」→ 点击「压缩(zipped)文件夹」",
                ),
            ],
            anti_pitfall="网上不少“某某压缩/极速解压”软件会在安装时捆绑桌面壁纸、安全卫士或弹窗广告，甚至以“会员费”名义诱导付费。遇到 .zip 优先用系统右键或本百宝箱！",
        )
