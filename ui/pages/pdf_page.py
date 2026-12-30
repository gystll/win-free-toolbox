"""PDF 免费工具箱页面（图片转 PDF、合并 PDF、拆分 PDF）。"""

from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.pdf_tools import (
    IMAGE_TO_PDF_TYPES,
    PDF_FILE_TYPES,
    get_pdf_page_count,
    images_to_pdf,
    merge_pdfs,
    split_pdf,
)
from core.win_tools import ToolboxError
from ui import theme
from ui.widgets import FileOrderList, MessageDialog, ResultDialog, SectionCard, TeachMeDialog


class PdfPage(ctk.CTkScrollableFrame):
    def __init__(self, parent: ctk.CTkBaseClass, root_app: ctk.CTk) -> None:
        super().__init__(parent, fg_color="transparent")
        self.root_app = root_app
        self._busy = False
        self._split_pdf_path: Path | None = None
        self._split_total_pages: int = 0
        self._build_ui()

    def _build_ui(self) -> None:
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=4, pady=(0, 14))

        ctk.CTkLabel(
            top_row,
            text="📄  PDF 免费工具箱",
            font=theme.font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="💡 教我自己免费转 PDF",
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

        # 1. 多张图片转 PDF
        card1 = SectionCard(
            self,
            title="1. 多张图片合并为高清 PDF",
            subtitle="支持 PNG / JPG / JPEG / WebP。可先添加多张图片并上下调整页面顺序，自动处理透明背景，不报错。",
            teach_command=self._show_teach_dialog,
        )
        card1.pack(fill="x", padx=4, pady=(0, 14))

        self._img_list = FileOrderList(
            card1.body,
            add_callback=lambda: list(
                filedialog.askopenfilenames(title="选择要转为 PDF 的图片", filetypes=IMAGE_TO_PDF_TYPES)
            ),
            empty_hint="点击「➕ 添加文件」选择多张图片，选中后可点上移/下移调整页序",
            height=135,
        )
        self._img_list.pack(fill="x", pady=(2, 10))

        self._img2pdf_btn = ctk.CTkButton(
            card1.body,
            text="📑  一键将以上图片合成为 PDF",
            font=theme.font(15, "bold"),
            height=44,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_images_to_pdf,
        )
        self._img2pdf_btn.pack(fill="x")

        # 2. 合并多个 PDF
        card2 = SectionCard(
            self,
            title="2. 合并多个 PDF 文件",
            subtitle="网上合并 PDF 动辄限制只能免费拼 2 个文件或收 VIP 费？这里完全本地离线免费合并，不限文件数与页数。",
        )
        card2.pack(fill="x", padx=4, pady=(0, 14))

        self._pdf_list = FileOrderList(
            card2.body,
            add_callback=lambda: list(
                filedialog.askopenfilenames(title="选择要合并的 PDF 文件", filetypes=PDF_FILE_TYPES)
            ),
            empty_hint="点击「➕ 添加文件」选择至少 2 个 PDF，可上下调整合并先后顺序",
            height=135,
        )
        self._pdf_list.pack(fill="x", pady=(2, 10))

        self._merge_pdf_btn = ctk.CTkButton(
            card2.body,
            text="🔗  一键合并为一个新 PDF",
            font=theme.font(15, "bold"),
            height=44,
            corner_radius=10,
            fg_color=theme.ACCENT_GREEN,
            hover_color=theme.ACCENT_GREEN_HOVER,
            command=self._on_merge_pdfs,
        )
        self._merge_pdf_btn.pack(fill="x")

        # 3. 拆分 PDF
        card3 = SectionCard(
            self,
            title="3. 拆分 PDF（按页码范围提取需要的那几页）",
            subtitle="例如从 50 页的合同或扫描件里，只提取第 1-3 页和第 5 页保存为一个新 PDF。",
            teach_command=self._show_teach_dialog,
        )
        card3.pack(fill="x", padx=4, pady=(0, 14))

        pick_row = ctk.CTkFrame(card3.body, fg_color="transparent")
        pick_row.pack(fill="x", pady=(2, 10))

        self._pick_split_btn = ctk.CTkButton(
            pick_row,
            text="📂 选择要拆分的 PDF",
            font=theme.font(13, "bold"),
            height=36,
            width=160,
            corner_radius=8,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._on_pick_split_pdf,
        )
        self._pick_split_btn.pack(side="left", padx=(0, 12))

        self._split_file_label = ctk.CTkLabel(
            pick_row,
            text="尚未选择 PDF 文件",
            font=theme.font(13),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self._split_file_label.pack(side="left", fill="x", expand=True)

        range_row = ctk.CTkFrame(card3.body, fg_color="transparent")
        range_row.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            range_row,
            text="要提取的页码：",
            font=theme.font(13, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left", padx=(0, 10))

        self._range_entry = ctk.CTkEntry(
            range_row,
            placeholder_text="例如：1-3, 5, 8-10 （支持中文逗号）",
            font=theme.font(14),
            height=38,
            corner_radius=8,
        )
        self._range_entry.pack(side="left", fill="x", expand=True)

        self._split_btn = ctk.CTkButton(
            card3.body,
            text="✂️  提取指定页码并保存为新 PDF",
            font=theme.font(15, "bold"),
            height=44,
            corner_radius=10,
            fg_color=theme.ACCENT_AMBER,
            hover_color=theme.ACCENT_AMBER_HOVER,
            command=self._on_split_pdf,
        )
        self._split_btn.pack(fill="x")

    def _set_busy(self, busy: bool, status: str = "") -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        self._img2pdf_btn.configure(state=state)
        self._merge_pdf_btn.configure(state=state)
        self._pick_split_btn.configure(state=state)
        self._split_btn.configure(state=state)
        self._status_label.configure(text=status)

    def _on_images_to_pdf(self) -> None:
        if self._busy:
            return
        paths = self._img_list.get_paths()
        if not paths:
            MessageDialog(self.root_app, "请先添加图片", "请先点击「➕ 添加文件」选择至少 1 张图片。", kind="info")
            return

        default_name = f"{paths[0].stem}_合成.pdf"
        out_path = filedialog.asksaveasfilename(
            title="选择 PDF 保存位置",
            initialdir=str(paths[0].parent),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=PDF_FILE_TYPES,
        )
        if not out_path:
            return

        self._set_busy(True, "⏳ 正在生成 PDF，请稍候...")

        def worker() -> None:
            try:
                saved, pages = images_to_pdf(
                    paths,
                    out_path,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(
                    0,
                    lambda: self._on_pdf_success(
                        "图片转 PDF 完成",
                        f"已将 {pages} 张图片成功合成为高清 PDF：\n{saved}",
                        saved,
                    ),
                )
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("转换失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("转换出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_merge_pdfs(self) -> None:
        if self._busy:
            return
        paths = self._pdf_list.get_paths()
        if len(paths) < 2:
            MessageDialog(self.root_app, "提示", "请先添加至少 2 个 PDF 文件再进行合并。", kind="info")
            return

        default_name = f"{paths[0].stem}_等{len(paths)}个合并.pdf"
        out_path = filedialog.asksaveasfilename(
            title="保存合并后的 PDF",
            initialdir=str(paths[0].parent),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=PDF_FILE_TYPES,
        )
        if not out_path:
            return

        self._set_busy(True, "⏳ 正在合并 PDF，请稍候...")

        def worker() -> None:
            try:
                saved, total_pages = merge_pdfs(
                    paths,
                    out_path,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(
                    0,
                    lambda: self._on_pdf_success(
                        "PDF 合并完成",
                        f"已将 {len(paths)} 个文件（共 {total_pages} 页）合并为：\n{saved}",
                        saved,
                    ),
                )
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("合并失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("合并出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_pick_split_pdf(self) -> None:
        if self._busy:
            return
        picked = filedialog.askopenfilename(title="选择要拆分的 PDF 文件", filetypes=PDF_FILE_TYPES)
        if not picked:
            return
        path = Path(picked)
        try:
            count = get_pdf_page_count(path)
        except ToolboxError as exc:
            MessageDialog(self.root_app, "读取 PDF 失败", str(exc), kind="error")
            return

        self._split_pdf_path = path
        self._split_total_pages = count
        self._split_file_label.configure(
            text=f"{path.name}  （共 {count} 页）",
            text_color=theme.TEXT_PRIMARY,
        )

    def _on_split_pdf(self) -> None:
        if self._busy:
            return
        if self._split_pdf_path is None:
            MessageDialog(self.root_app, "请先选择 PDF", "请先点击「📂 选择要拆分的 PDF」选中原文件。", kind="info")
            return

        range_str = self._range_entry.get().strip()
        if not range_str:
            MessageDialog(
                self.root_app,
                "请输入页码范围",
                f"该 PDF 共有 {self._split_total_pages} 页。\n请输入要提取的页码，例如：1-3, 5",
                kind="info",
            )
            return

        default_name = f"{self._split_pdf_path.stem}_拆分提取.pdf"
        out_path = filedialog.asksaveasfilename(
            title="保存拆分后的新 PDF",
            initialdir=str(self._split_pdf_path.parent),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=PDF_FILE_TYPES,
        )
        if not out_path:
            return

        src_pdf = self._split_pdf_path
        self._set_busy(True, "⏳ 正在拆分提取页面，请稍候...")

        def worker() -> None:
            try:
                saved, extracted_pages = split_pdf(
                    src_pdf,
                    range_str,
                    out_path,
                    progress_cb=lambda msg: self.after(0, lambda m=msg: self._status_label.configure(text=f"⏳ {m}")),
                )
                self.after(
                    0,
                    lambda: self._on_pdf_success(
                        "PDF 拆分完成",
                        f"已成功提取 {extracted_pages} 页并保存为新文件：\n{saved}",
                        saved,
                    ),
                )
            except ToolboxError as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("拆分失败", e))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_worker_error("拆分出错", f"发生意外错误：{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_pdf_success(self, title: str, summary: str, saved_path: Path) -> None:
        self._set_busy(False, "")
        ResultDialog(
            self.root_app,
            title,
            summary,
            folder_target=saved_path.parent,
            file_target=saved_path,
        )

    def _on_worker_error(self, title: str, message: str) -> None:
        self._set_busy(False, "")
        MessageDialog(self.root_app, title, message, kind="error")

    def _show_teach_dialog(self) -> None:
        TeachMeDialog(
            self.root_app,
            title="教我自己做：Windows 免费处理 PDF",
            intro="很多办公/浏览器自带了免费 PDF 功能，不用去网站充会员、也不用上传隐私文件：",
            steps=[
                (
                    "技巧一：用 Edge 浏览器免费拆分/提取 PDF 页码",
                    "把 PDF 拖进 Windows 自带的 Edge 浏览器 → 点击右上角「打印」(或按 Ctrl+P) → 目标打印机选「另存为 PDF」→ 在“页面”里输入页码（如 1-3, 5）→ 保存即可！",
                ),
                (
                    "技巧二：图片/网页免费另存为 PDF",
                    "在图片查看器、Word 或浏览器中按 Ctrl+P 打印 → 打印机选择「Microsoft Print to PDF」，就能把任何能打印的内容保存为标准 PDF。",
                ),
            ],
            anti_pitfall="很多网页端“免费 PDF 转换/合并”其实在下载结果时才会弹出付费扫码窗口，且文件上传到陌生服务器有隐私泄露风险（尤其是身份证、合同）。本工具纯本地离线处理，最安全！",
        )
