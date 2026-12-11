@echo off
setlocal DisableDelayedExpansion
set "ORBIT_SETUP_POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
rem Group Policy is authoritative and cannot be overridden by this launcher.
"%ORBIT_SETUP_POWERSHELL%" -NoProfile -NonInteractive -Command "$securityModule = Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1'; if (-not (Test-Path -LiteralPath $securityModule -PathType Leaf)) { exit 1 }; Import-Module -Name $securityModule -ErrorAction Stop; if ((Get-ExecutionPolicy -Scope MachinePolicy) -ne 'Undefined' -or (Get-ExecutionPolicy -Scope UserPolicy) -ne 'Undefined') { exit 23 }"
if errorlevel 23 (
    echo.
    echo Orbit Setup cannot run because Group Policy defines a PowerShell execution policy.
    echo Ask your administrator to deploy a signed launcher or approve an installation method.
    exit /b 1
)
if errorlevel 1 (
    echo.
    echo Orbit Setup could not verify the PowerShell execution policy.
    echo Check Windows PowerShell availability and try again.
    exit /b 1
)
rem Group Policy is checked above and never overridden. Local policy is overridden
rem only after the user explicitly accepts this one-time child-process launch.
echo.
echo Orbit Setup requests a temporary process-scoped PowerShell execution-policy override.
echo It does not change saved CurrentUser or LocalMachine policy.
echo Group Policy is never overridden.
if not exist "%SystemRoot%\System32\choice.exe" goto policy_declined
"%SystemRoot%\System32\choice.exe" /C YN /N /M "Allow this one-time override? [Y/N] "
if errorlevel 2 goto policy_declined
if not errorlevel 1 goto policy_declined
rem The following Bypass applies only to this child process. It does not persistently
rem change CurrentUser or LocalMachine policy. Group Policy was checked above and blocks.
echo PowerShell policy: using a temporary process-only override for this Orbit Setup launch.
echo Saved execution-policy settings are not changed; Group Policy is not overridden.
if /i "%~1"=="--check-python" goto check_python
"%ORBIT_SETUP_POWERSHELL%" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0source\windows\orbit_setup_launcher.ps1"
set "ORBIT_SETUP_STATUS=%ERRORLEVEL%"
if not "%ORBIT_SETUP_STATUS%"=="0" pause
exit /b %ORBIT_SETUP_STATUS%

:check_python
"%ORBIT_SETUP_POWERSHELL%" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0source\windows\orbit_setup_launcher.ps1" -CheckPython
exit /b %ERRORLEVEL%

:policy_declined
echo.
echo Orbit Setup cancelled. No PowerShell bootstrap was started.
exit /b 1
