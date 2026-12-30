"""新手避坑与 Windows 自带宝藏快捷键页面。"""

from __future__ import annotations

import customtkinter as ctk

from core.win_tools import ToolboxError, open_installed_apps_settings
from ui import theme
from ui.widgets import MessageDialog, SectionCard


class TipsPage(ctk.CTkScrollableFrame):
    def __init__(self, parent: ctk.CTkBaseClass, root_app: ctk.CTk) -> None:
        super().__init__(parent, fg_color="transparent")
        self.root_app = root_app
        self._build_ui()

    def _build_ui(self) -> None:
        ctk.CTkLabel(
            self,
            text="🛡️  新手避坑与 Windows 宝藏快捷键",
            font=theme.font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=4, pady=(0, 14))

        # 1. 一键打开已安装应用清理流氓软件
        uninstall_card = SectionCard(
            self,
            title="🧹 发现桌面多了奇怪软件/弹窗广告？一键去卸载",
            subtitle="直接打开 Windows 官方「已安装的应用」列表。看到不认识的“驱动加速、桌面壁纸、极速压缩、XX卫士”，点右侧「... -> 卸载」即可清理。",
        )
        uninstall_card.pack(fill="x", padx=4, pady=(0, 14))

        ctk.CTkButton(
            uninstall_card.body,
            text="⚙️  一键打开 Windows「已安装的应用」设置页",
            font=theme.font(15, "bold"),
            height=46,
            corner_radius=10,
            fg_color=theme.ACCENT_RED,
            hover_color=theme.ACCENT_RED_HOVER,
            command=self._on_open_apps_settings,
        ).pack(fill="x", pady=(4, 0))

        # 2. 宝藏快捷键卡片网格
        shortcuts_card = SectionCard(
            self,
            title="⌨️  Windows 自带 4 大宝藏快捷键（记住受用终身）",
            subtitle="键盘左下角的「🪟 Win 键」（四个小方格图标）配合下面按键，效率翻倍：",
        )
        shortcuts_card.pack(fill="x", padx=4, pady=(0, 14))

        shortcuts = [
            (
                "Win + V",
                "剪贴板历史（神级功能！）",
                "以前复制了新文字，上一条就没了？按 Win + V（首次按一下「打开」），你最近复制过的几十条文字和截图全都能一键找回！",
                theme.BG_TIP,
                theme.BORDER_TIP,
            ),
            (
                "Win + L",
                "离开座位一键锁屏",
                "在办公室或教室临时离开电脑，按一下 Win + L 瞬间锁屏保护隐私，还能防止猫或同事误触，回来输密码即可继续。",
                theme.BG_SUCCESS_SOFT,
                ("#A7F3D0", "#059669"),
            ),
            (
                "Win + E",
                "秒开「文件资源管理器」",
                "桌面找不到「此电脑」图标时，随时按 Win + E 立即打开文件管理器，轻松查找桌面、下载、文档和 U 盘里的文件。",
                theme.BG_TIP,
                theme.BORDER_TIP,
            ),
            (
                "Ctrl + Shift + Esc",
                "电脑卡死急救：直达任务管理器",
                "遇到某个软件卡住不动、点叉叉关不掉时，直接按这三个键打开「任务管理器」，选中无响应的软件点「结束任务」即可！",
                theme.BG_WARN,
                ("#FDE68A", "#D97706"),
            ),
        ]

        grid = ctk.CTkFrame(shortcuts_card.body, fg_color="transparent")
        grid.pack(fill="x", pady=(4, 0))
        grid.grid_columnconfigure((0, 1), weight=1)

        for idx, (keys, name, desc, bg_col, border_col) in enumerate(shortcuts):
            r, c = divmod(idx, 2)
            tile = ctk.CTkFrame(
                grid,
                fg_color=bg_col,
                corner_radius=12,
                border_width=1,
                border_color=border_col,
            )
            tile.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)

            badge = ctk.CTkLabel(
                tile,
                text=f"  {keys}  ",
                font=theme.font(14, "bold"),
                fg_color=theme.BG_CARD,
                text_color=theme.ACCENT_BLUE,
                corner_radius=8,
            )
            badge.pack(anchor="w", padx=14, pady=(12, 6))

            ctk.CTkLabel(
                tile,
                text=name,
                font=theme.font(15, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(0, 4))

            ctk.CTkLabel(
                tile,
                text=desc,
                font=theme.font(12),
                text_color=theme.TEXT_SECONDARY,
                justify="left",
                wraplength=260,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(0, 12))

        # 3. 新手防坑 3 原则
        pitfall_card = SectionCard(
            self,
            title="🚨  电脑新手下载软件防坑 3 原则",
            subtitle="做到这三点，99% 的流氓软件、弹窗广告和收费套路都近不了你的电脑：",
        )
        pitfall_card.pack(fill="x", padx=4, pady=(0, 14))

        rules = [
            ("1. 别点搜索引擎前排带「广告」和「高速下载」的按钮",
             "很多下载站会把“高速下载器”伪装成大按钮，点下去先装一堆全家桶。要认准官网，或直接用电脑自带的「Microsoft Store 微软应用商店」安装。"),
            ("2. 安装软件时别光顾着闭眼狂点「下一步」",
             "注意看安装界面左下角或底部有没有默认打勾的小字（如“同时安装 XX 浏览器/桌面整理/屏保”），一定要取消勾选再点安装！"),
            ("3. 基础功能优先用系统自带，不花冤枉钱",
             "截图、录屏、解压 ZIP、图片转 PDF、压缩图片，Windows 和本百宝箱全部都能本地免费完成，遇到索要“开通 VIP 才能解压/导出”的软件立刻卸载！"),
        ]

        for title, body in rules:
            box = ctk.CTkFrame(pitfall_card.body, fg_color=theme.BG_SUBTLE, corner_radius=10)
            box.pack(fill="x", pady=4)
            ctk.CTkLabel(
                box,
                text=title,
                font=theme.font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(
                box,
                text=body,
                font=theme.font(13),
                text_color=theme.TEXT_SECONDARY,
                justify="left",
                wraplength=610,
                anchor="w",
            ).pack(fill="x", padx=14, pady=(0, 10))

    def _on_open_apps_settings(self) -> None:
        try:
            open_installed_apps_settings()
        except ToolboxError as exc:
            MessageDialog(self.root_app, "打开设置页提示", str(exc), kind="error")
