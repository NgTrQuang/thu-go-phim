@echo off
rem Dong goi thanh dist\ThuGoPhim.exe (can PyInstaller: pip install pyinstaller)
cd /d "%~dp0"
python tools\build.py
pause
