@echo off
rem Chay toan bo kiem thu hoi quy. Moi test mo cua so Tk vai giay roi tu dong.
cd /d "%~dp0"
set FAIL=0
for %%T in (fix_test wheel_test switch_test settings_test basic_test scene_test tray_test fullscreen_test package_test fun_test care_test) do (
  echo === %%T ===
  python -X utf8 %%T.py || set FAIL=1
)
echo.
if %FAIL%==0 (echo TAT CA DA CHAY XONG) else (echo CO TEST LOI)
exit /b %FAIL%
