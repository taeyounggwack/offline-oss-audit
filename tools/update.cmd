@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "main=%~dp0tools\update.py"
if not exist "%main%" set "main=%~dp0update.py"
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if errorlevel 1 goto fallback
py -3 -B -X utf8 -u "%main%" --zip %*
goto finish
:fallback
python -B -X utf8 -u "%main%" --zip %*
:finish
set "rc=%ERRORLEVEL%"
if not "%rc%"=="0" echo Python 3.11 이상과 인터넷 연결, 위 오류 메시지를 확인하세요.
if "%~1"=="" pause
exit /b %rc%
