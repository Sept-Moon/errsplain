@echo off
rem 双击我就能启动「报错翻译 桌面版」。窗口关掉不会退出，程序留在右下角托盘。
cd /d "%~dp0"

where pythonw.exe >nul 2>nul
if errorlevel 1 (
    echo 没有找到 pythonw.exe，请确认 Python 已安装并加入 PATH。
    pause
    exit /b 1
)

start "" pythonw.exe -m esd
exit /b 0