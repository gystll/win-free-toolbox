# Windows 免费百宝箱（防坑版）

面向 Windows 电脑新手的纯本地离线免费工具箱：不联网、不上传文件、无广告、无弹窗，并在每个功能旁附带「教我自己做」Windows 自带快捷键/原生技巧科普，帮助朋友彻底避开收费解压、收费 PDF 转换和捆绑流氓软件。

## 目录结构

```text
win_free_toolbox/
├── main.py                  # 程序入口（含 Windows 高分屏 DPI 适配）
├── requirements.txt         # 运行与打包依赖清单
├── build.bat                # Windows 一键 PyInstaller 打包脚本（单文件无黑框 .exe）
├── assets/
│   └── app.ico              # 程序图标
├── core/                    # 本地离线核心处理模块
│   ├── __init__.py
│   ├── win_tools.py         # Windows 原生截图/录屏/设置呼出与安全路径辅助
│   ├── archive_tools.py     # ZIP(防中文乱码)/7Z/TAR 解压与 ZIP 打包
│   ├── pdf_tools.py         # 图片转 PDF、合并 PDF、按页码拆分 PDF
│   └── image_tools.py       # 批量图片格式转换与体积压缩
├── ui/                      # CustomTkinter 现代圆角卡片界面
│   ├── __init__.py
│   ├── theme.py             # 浅色/深色主题配色与字体
│   ├── widgets.py           # 圆角卡片、弹窗、可排序文件列表组件
│   ├── app.py               # 主窗口与左侧导航栏
│   └── pages/               # 五大功能页面
│       ├── capture_page.py  # 截屏与录屏
│       ├── archive_page.py  # 文件解压与压缩
│       ├── pdf_page.py      # PDF 免费工具箱
│       ├── image_page.py    # 图片小助手
│       └── tips_page.py     # 新手避坑与宝藏快捷键
└── tests/
    └── test_core.py         # 核心模块自动化单元测试
```

## 本地运行（开发调试）

```bash
pip install -r requirements.txt
python main.py
```

## 在 Windows 上一键打包为独立 `.exe`

1. 将整个 `win_free_toolbox` 文件夹复制到一台已安装 Python（3.10 ~ 3.12）的 Windows 电脑。
2. 双击运行 **`build.bat`**。
3. 等待自动安装依赖并打包完成后，会生成并自动打开：
   `dist\Windows免费百宝箱(防坑版).exe`
4. 直接把这一个 `.exe` 文件发给朋友，对方电脑**无需安装 Python**，双击即可打开使用。
