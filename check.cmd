@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "runner=%~dp0runtime\python.exe"
if exist "%runner%" goto portable
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if errorlevel 1 goto fallback
py -3 -B -X utf8 "%~dp0scan.py" %*
goto finish
:fallback
python -B -X utf8 "%~dp0scan.py" %*
goto finish
:portable
"%runner%" -B -X utf8 "%~dp0scan.py" %*
:finish
set "rc=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %rc%
