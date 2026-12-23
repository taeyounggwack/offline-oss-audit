@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
title VersionCheck - Local Web
if exist "%~dp0runtime\python.exe" if exist "%~dp0runtime\web\_socket.pyd" if exist "%~dp0runtime\web\select.pyd" goto portable
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if not errorlevel 1 goto launcher
python -B -X utf8 -u "%~dp0webapp.py" --open
goto finish
:launcher
py -3 -B -X utf8 -u "%~dp0webapp.py" --open
goto finish
:portable
"%~dp0runtime\python.exe" -B -X utf8 -u "%~dp0webapp.py" --open
:finish
set "rc=%ERRORLEVEL%"
if not "%rc%"=="0" (
  echo.
  echo Python 3.11 이상이 설치되어 있는지, 압축을 모두 풀었는지 확인하세요.
  pause
)
exit /b %rc%
