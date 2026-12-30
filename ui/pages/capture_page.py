"""截屏与录屏页面。"""

from __future__ import annotations

import customtkinter as ctk

from core.win_tools import (
    ToolboxError,
    capture_fullscreen_to_desktop,
    trigger_direct_record_toggle,
    trigger_gamebar_recording,
    trigger_instant_screenshot,
    trigger_snipping_tool_app,
)
from ui import theme
from ui.widgets import MessageDialog, ResultDialog, SectionCard, TeachMeDialog


class CapturePage(ctk.CTkScrollableFrame):
    def __init__(self, parent: ctk.CTkBaseClass, root_app: ctk.CTk) -> None:
        super().__init__(parent, fg_color="transparent")
        self.root_app = root_app
        self._counting_down = False
        self._build_ui()

    def _build_ui(self) -> None:
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=4, pady=(0, 14))

        ctk.CTkLabel(
            top_row,
            text="📸  截屏与录屏",
            font=theme.font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="💡 教我自己用系统快捷键",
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

        # 1. 一键区域截图
        card1 = SectionCard(
            self,
            title="1. 一键区域截图（调用 Windows 自带截图）",
            subtitle="不装任何带广告的截图软件！框选区域后会自动复制到剪贴板，直接在微信/QQ/Word 按 Ctrl+V 粘贴即可。",
            teach_command=self._show_teach_dialog,
        )
        card1.pack(fill="x", padx=4, pady=(0, 14))

        ctk.CTkButton(
            card1.body,
            text="✂️  一键框选截图（复制到剪贴板）",
            font=theme.font(15, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_instant_screenshot,
        ).pack(fill="x", pady=(4, 0))

        # 2. 延时 3 秒全屏截图
        card2 = SectionCard(
            self,
            title="2. 延时 3 秒全屏截屏（专治下拉菜单/右键菜单截不到）",
            subtitle="点击后倒计时 3 秒，期间你可以从容打开右键菜单或下拉列表，3 秒后自动抓取全屏并保存到桌面。",
        )
        card2.pack(fill="x", padx=4, pady=(0, 14))

        self._hide_win_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            card2.body,
            text="截图前自动最小化本工具窗口（推荐，防止遮挡画面）",
            variable=self._hide_win_var,
            font=theme.font(13),
            text_color=theme.TEXT_SECONDARY,
        ).pack(anchor="w", pady=(2, 10))

        self._delay_btn = ctk.CTkButton(
            card2.body,
            text="⏱️  开始 3 秒倒计时全屏截图（自动存到桌面）",
            font=theme.font(15, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_GREEN,
            hover_color=theme.ACCENT_GREEN_HOVER,
            command=self._on_delayed_screenshot,
        )
        self._delay_btn.pack(fill="x")

        # 3. 一键录屏
        card3 = SectionCard(
            self,
            title="3. 免费电脑录屏（Windows 原生自带 · 无水印不限时）",
            subtitle="再也不用下载“录屏大师”等会员软件！Windows 10/11 自带 Xbox Game Bar 与新版截图工具均可免费高清录屏。",
            teach_command=self._show_teach_dialog,
        )
        card3.pack(fill="x", padx=4, pady=(0, 14))

        btn_grid = ctk.CTkFrame(card3.body, fg_color="transparent")
        btn_grid.pack(fill="x", pady=(4, 8))
        btn_grid.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_grid,
            text="🎬  打开 Xbox 录屏面板 (Win+G)",
            font=theme.font(14, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_BLUE,
            hover_color=theme.ACCENT_BLUE_HOVER,
            command=self._on_open_gamebar,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_grid,
            text="📹  打开系统「截图工具」录屏 (Win11)",
            font=theme.font(14, "bold"),
            height=46,
            corner_radius=10,
            fg_color=("gray88", "gray30"),
            text_color=theme.TEXT_PRIMARY,
            hover_color=("gray78", "gray40"),
            command=self._on_open_snipping_tool,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ctk.CTkButton(
            card3.body,
            text="🔴  一键直接开始 / 停止录屏（模拟 Win + Alt + R）",
            font=theme.font(13, "bold"),
            height=38,
            corner_radius=10,
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            border_width=1,
            border_color=theme.BORDER_CARD,
            hover_color=theme.NAV_HOVER_BG,
            command=self._on_direct_record,
        ).pack(fill="x", pady=(2, 0))

        tip_box = ctk.CTkFrame(card3.body, fg_color=theme.BG_WARN, corner_radius=10)
        tip_box.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(
            tip_box,
            text="💡 小提醒：Xbox Game Bar 默认只录制“当前选中的程序窗口”（如浏览器、PPT、游戏），不会录到桌面壁纸，非常适合录网课或软件演示！录好的视频自动保存在「此电脑 -> 视频 -> 捕获」文件夹。",
            font=theme.font(12),
            text_color=theme.TEXT_SECONDARY,
            justify="left",
            wraplength=610,
            anchor="w",
        ).pack(fill="x", padx=12, pady=8)

    def _on_instant_screenshot(self) -> None:
        try:
            trigger_instant_screenshot()
            MessageDialog(
                self.root_app,
                "已呼出系统截图",
                "Windows 截图工具已启动！\n\n"
                "1. 用鼠标拖动框选你要截取的区域。\n"
                "2. 松开鼠标后，图片会自动复制到剪贴板。\n"
                "3. 打开微信、QQ 或 Word，按 Ctrl + V 即可直接粘贴发送！",
                kind="success",
            )
        except ToolboxError as exc:
            MessageDialog(self.root_app, "截图提示", str(exc), kind="error")

    def _on_delayed_screenshot(self) -> None:
        if self._counting_down:
            return
        self._counting_down = True
        self._delay_btn.configure(state="disabled")
        self._run_countdown(3)

    def _run_countdown(self, remaining: int) -> None:
        if remaining > 0:
            self._delay_btn.configure(text=f"⏳  {remaining} 秒后全屏截图（请切到要截取的画面）...")
            self.after(1000, lambda: self._run_countdown(remaining - 1))
            return

        hide_win = self._hide_win_var.get()
        if hide_win:
            self.root_app.iconify()
            self.after(280, self._finish_delayed_capture)
        else:
            self._finish_delayed_capture()

    def _finish_delayed_capture(self) -> None:
        try:
            saved_path = capture_fullscreen_to_desktop()
            self.root_app.deiconify()
            self.root_app.lift()
            ResultDialog(
                self.root_app,
                "延时全屏截图成功",
                f"已为你保存全屏截图到桌面：\n{saved_path.name}",
                folder_target=saved_path.parent,
                file_target=saved_path,
            )
        except ToolboxError as exc:
            self.root_app.deiconify()
            MessageDialog(self.root_app, "截图失败", str(exc), kind="error")
        finally:
            self._counting_down = False
            self._delay_btn.configure(
                state="normal",
                text="⏱️  开始 3 秒倒计时全屏截图（自动存到桌面）",
            )

    def _on_open_gamebar(self) -> None:
        try:
            trigger_gamebar_recording()
            MessageDialog(
                self.root_app,
                "已打开 Xbox 录屏面板",
                "如果屏幕上方出现了半透明控制栏，点击左上角「捕获」卡片中的圆形录制按钮即可开始录屏。\n\n"
                "以后你也可以随时直接按快捷键 Win + Alt + R 开始/停止录制！",
                kind="info",
            )
        except ToolboxError as exc:
            MessageDialog(self.root_app, "录屏提示", str(exc), kind="error")

    def _on_open_snipping_tool(self) -> None:
        try:
            trigger_snipping_tool_app()
            MessageDialog(
                self.root_app,
                "已打开系统截图工具",
                "在 Windows 11 的「截图工具」顶部切换到摄像机图标（录制），点击「新建」即可框选任意屏幕区域进行免费无水印录屏！",
                kind="info",
            )
        except ToolboxError as exc:
            MessageDialog(self.root_app, "打开提示", str(exc), kind="error")

    def _on_direct_record(self) -> None:
        try:
            trigger_direct_record_toggle()
            MessageDialog(
                self.root_app,
                "已触发快捷录屏指令",
                "已模拟按下 Win + Alt + R。\n\n"
                "• 如果正在窗口内，屏幕右上角会出现录制计时条。\n"
                "• 再次点击此按钮（或按 Win + Alt + R）即可停止并保存到「视频 -> 捕获」文件夹。\n"
                "• 若在桌面空白处无效，请先点击你要录制的软件窗口再按 Win + Alt + R。",
                kind="info",
            )
        except ToolboxError as exc:
            MessageDialog(self.root_app, "录屏提示", str(exc), kind="error")

    def _show_teach_dialog(self) -> None:
        TeachMeDialog(
            self.root_app,
            title="教我自己用：Windows 自带截屏与录屏",
            intro="记住下面 3 组系统自带快捷键，以后在任何电脑上都不用装第三方截图/录屏软件：",
            steps=[
                (
                    "Win + Shift + S   （区域截图神器）",
                    "同时按住键盘左下角 🪟Win 键 + Shift + S，屏幕变暗后拖动鼠标框选区域，松手即自动复制。\n"
                    "接着在微信/QQ/Word 中按 Ctrl + V 粘贴；点击右下角弹出通知还能用画笔标注！",
                ),
                (
                    "Win + G   （呼出 Xbox 录屏控制中心）",
                    "在浏览器、PPT 或软件窗口中按下 🪟Win + G，可打开免费录屏面板、调节麦克风开关，并查看已录好的视频位置。",
                ),
                (
                    "Win + Alt + R   （一键直接开始 / 停止录屏）",
                    "在需要录制的软件窗口中直接按 🪟Win + Alt + R，右上角立刻开始计时录制；再按一次即结束，自动保存到「此电脑 → 视频 → 捕获」。",
                ),
            ],
            anti_pitfall="网上搜索“免费截图/免费录屏”排在前面的常有会员收费版或带弹窗广告的工具，且常常限制 3 分钟或加水印。系统自带的完全免费无水印！",
        )
