@echo off
setlocal DisableDelayedExpansion
rem The system executable path does not use the workspace or PATH.
if /i "%~1"=="--check-python" goto check_python
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -File "%~dp0source\windows\orbit_setup_launcher.ps1"
set "ORBIT_SETUP_STATUS=%ERRORLEVEL%"
if not "%ORBIT_SETUP_STATUS%"=="0" pause
exit /b %ORBIT_SETUP_STATUS%

:check_python
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -File "%~dp0source\windows\orbit_setup_launcher.ps1" -CheckPython
exit /b %ERRORLEVEL%
