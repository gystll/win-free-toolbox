"""图片小助手页面（批量格式转换、简单体积压缩）。"""

from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.image_tools import IMAGE_FILE_TYPES, compress_images, convert_images_format
from core.win_tools import ToolboxError, format_size
from ui import theme
from ui.widgets import MessageDialog, ResultDialog, SectionCard, TeachMeDialog


class ImagePage(ctk.CTkScrollableFrame):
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
            text="🖼️  图片小助手",
            font=theme.font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="💡 教我自己用系统改图",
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

        self._status_label = ctk.CTkLabel(
            self,
            text="",
            font=theme.font(13, "bold"),
            text_color=theme.ACCENT_BLUE,
            anchor="w",
        )
        self._status_label.pack(fill="x", padx=8, pady=(0, 6))

        # 1. 批量格式转换
        card1 = SectionCard(
            self,
            title="1. 批量图片格式转换（WebP / PNG / BMP → 通用 JPG）",
            subtitle="网上下载的图片常是 .webp 格式导致 Word/微信/报名网站传不上去？一键批量转成通用 JPG（不会覆盖原图）。",
            teach_command=self._show_teach_dialog,
        )
        card1.pack(fill="x", padx=4, pady=(0, 14))

        fmt_row = ctk.CTkFrame(card1.body, fg_color="transparent")
        fmt_row.pack(fill="x", pady=(2, 10))
        ctk.CTkLabel(
            fmt_row,
            text="目标格式：",
            font=theme.font(13, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left", padx=(0, 10))

        self._target_fmt_var = ctk.StringVar(value="JPG")
        ctk.CTkRadioButton(
            fmt_row,
            text="转为通用 JPG（推荐 · 兼容所有网站和微信）",
            variable=self._target_fmt_var,
            value="JPG",
            font=theme.font(13),
        ).pack(side="left", padx=(0, 16))
        ctk.CTkRadioButton(
            fmt_row,
            text="转为高清 PNG（保留透明背景）",
            variable=self._target_fmt_var,
            value="PNG",
            font=theme.font(13),
        ).pack(side="left")

        self._convert_btn = ctk.CTkButton(
            card1.body,
            text="🔄  选择一张或多张图片并转换格式",
            font=theme.font(15, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_convert_click,
        )
        self._convert_btn.pack(fill="x")

        # 2. 一键图片压缩
        card2 = SectionCard(
            self,
            title="2. 简单图片压缩（方便微信发送或网页限制大小上传）",
            subtitle="手机原图动辄 5~10 MB 传不上报名系统？选择压缩档位后一键瘦身，并在完成后自动对比压缩前后体积。",
            teach_command=self._show_teach_dialog,
        )
        card2.pack(fill="x", padx=4, pady=(0, 14))

        self._preset_var = ctk.StringVar(value="standard")
        presets = [
            ("standard", "⚖️ 标准压缩（推荐）：画质清晰，长边限制 1920px，体积通常减小 70%~85%"),
            ("small", "🪶 极限瘦身（网页报名表）：长边限制 1280px，尽量压到 100~300KB 左右"),
            ("light", "✨ 轻度压缩（画质优先）：不缩小尺寸，仅优化文件编码"),
        ]
        for val, label in presets:
            ctk.CTkRadioButton(
                card2.body,
                text=label,
                variable=self._preset_var,
                value=val,
                font=theme.font(13),
            ).pack(anchor="w", pady=3)

        self._compress_btn = ctk.CTkButton(
            card2.body,
            text="🗜️  选择图片并一键压缩瘦身",
            font=theme.font(15, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_GREEN,
            hover_color=theme.ACCENT_GREEN_HOVER,
            command=self._on_compress_click,
        )
        self._compress_btn.pack(fill="x", pady=(10, 0))

    def _set_busy(self, busy: bool, status: str = "") -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        self._convert_btn.configure(state=state)
        self._compress_btn.configure(state=state)
        self._status_label.configure(text=status)

    def _on_convert_click(self) -> None:
        if self._busy:
            return
        files = filedialog.askopenfilenames(
            title="选择需要转换格式的图片（可多选）",
            filetypes=IMAGE_FILE_TYPES,
        )
        if not files:
            return

        target_fmt = self._target_fmt_var.get()
        self._set_busy(True, f"⏳ 正在批量转换为 {target_fmt}，请稍候...")

        def worker() -> None:
            try:
                results, out_dir = convert_images_format(
                    list(files),
                    target_format=target_fmt,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(0, lambda: self._on_convert_success(results, out_dir, target_fmt))
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("转换失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("转换出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_convert_success(self, results: list[Path], out_dir: Path, fmt: str) -> None:
        self._set_busy(False, "")
        ResultDialog(
            self.root_app,
            "图片格式转换完成",
            f"已成功将 {len(results)} 张图片转换为 {fmt} 格式，保存在：\n{out_dir}",
            folder_target=out_dir,
            file_target=results[0] if len(results) == 1 else None,
        )

    def _on_compress_click(self) -> None:
        if self._busy:
            return
        files = filedialog.askopenfilenames(
            title="选择需要压缩的图片（可多选）",
            filetypes=IMAGE_FILE_TYPES,
        )
        if not files:
            return

        preset = self._preset_var.get()
        if preset == "small":
            quality, max_dim = 55, 1280
        elif preset == "light":
            quality, max_dim = 88, None
        else:
            quality, max_dim = 75, 1920

        self._set_busy(True, "⏳ 正在压缩图片，请稍候...")

        def worker() -> None:
            try:
                results, out_dir, before_b, after_b = compress_images(
                    list(files),
                    quality=quality,
                    max_dimension=max_dim,
                    convert_to_jpg=True,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(0, lambda: self._on_compress_success(results, out_dir, before_b, after_b))
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("压缩失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("压缩出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_compress_success(
        self, results: list[Path], out_dir: Path, before_b: int, after_b: int
    ) -> None:
        self._set_busy(False, "")
        ratio = 0.0 if before_b <= 0 else max(0.0, (before_b - after_b) / before_b * 100)
        ResultDialog(
            self.root_app,
            "图片压缩完成",
            f"已成功压缩 {len(results)} 张图片！\n"
            f"总大小变化：{format_size(before_b)}  →  {format_size(after_b)}（节省 {ratio:.0f}%）\n\n"
            f"输出文件夹：{out_dir}",
            folder_target=out_dir,
            file_target=results[0] if len(results) == 1 else None,
        )

    def _on_worker_error(self, title: str, message: str) -> None:
        self._set_busy(False, "")
        MessageDialog(self.root_app, title, message, kind="error")

    def _show_teach_dialog(self) -> None:
        TeachMeDialog(
            self.root_app,
            title="教我自己做：Windows 自带图片改格式与压缩",
            intro="处理单张图片时，Windows 自带的「照片」和「画图」就能搞定，不用专门下美图/付费改图软件：",
            steps=[
                (
                    "方法一：Windows「照片」一键调小尺寸",
                    "双击用系统自带「照片」打开图片 → 右键图片（或点顶部三个点「...」）→ 选择「调整图像大小」→ 降低“质量”滑块或缩小分辨率并保存。",
                ),
                (
                    "方法二：系统「画图」转 JPG / PNG",
                    "右键图片 →「打开方式」→「画图」→ 左上角「文件」→「另存为」→ 选择「JPEG 图片」或「PNG 图片」即可完成格式转换。",
                ),
            ],
            anti_pitfall="很多号称“在线高清无损转 JPG/压缩”的网页会要求登录扫码或限制每天免费 2 次；用系统自带或本工具本地批量转换，既快又隐私安全。",
        )
