@echo off
chcp 65001 >nul
setlocal

echo ========================================================
echo   Windows 免费百宝箱（防坑版） - 一键打包工具
echo ========================================================
echo.

cd /d "%~dp0"

set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [错误] 未检测到 Python，请先安装 Python 3.10 ~ 3.12：
    echo        https://www.python.org/downloads/windows/
    echo        （安装时务必勾选底部的 "Add Python to PATH"）
    pause
    exit /b 1
)

echo 检测到 Python 命令：%PY_CMD%
echo.
echo [1/3] 正在检查并安装依赖包...
%PY_CMD% -m pip install --upgrade pip >nul 2>nul
%PY_CMD% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [提示] 默认源安装较慢或失败，正在自动切换清华镜像源重试...
    %PY_CMD% -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络连接后重试。
        pause
        exit /b 1
    )
)

echo.
echo [2/3] 正在清理旧的打包缓存...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "Windows免费百宝箱(防坑版).spec" del /f /q "Windows免费百宝箱(防坑版).spec"

echo.
echo [3/3] 正在使用 PyInstaller 打包单文件 .exe（无黑框）...
%PY_CMD% -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --noconsole ^
    --name "Windows免费百宝箱(防坑版)" ^
    --icon "assets\app.ico" ^
    --add-data "assets;assets" ^
    --collect-all customtkinter ^
    --collect-submodules py7zr ^
    --hidden-import PIL._tkinter_imagetk ^
    main.py

if errorlevel 1 (
    echo.
    echo [错误] 打包失败，请查看上方报错信息。
    pause
    exit /b 1
)

echo.
echo [4/4] 正在检查是否安装 Inno Setup（用于生成安装向导）...
set "ISCC_CMD="
where iscc >nul 2>nul
if %errorlevel%==0 (
    set "ISCC_CMD=iscc"
) else if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    set "ISCC_CMD=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
)
if not "%ISCC_CMD%"=="" (
    "%ISCC_CMD%" installer.iss
) else (
    echo [提示] 未检测到 Inno Setup 6，已跳过安装向导生成（单文件 .exe 已可直接使用）。
)

echo.
echo ========================================================
echo   打包成功！
echo   独立绿色版 .exe：%~dp0dist\Windows免费百宝箱(防坑版).exe
if exist "%~dp0dist\Windows免费百宝箱(防坑版)_安装包.exe" (
echo   Windows 安装包：%~dp0dist\Windows免费百宝箱(防坑版)_安装包.exe
)
echo   直接发给朋友即可双击运行（无需安装 Python）！
echo ========================================================
echo.
explorer "%~dp0dist"
pause
