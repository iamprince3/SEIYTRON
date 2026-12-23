@echo off
setlocal
set "PYTHONPATH=D:\Project\Seiytron\Industrial_V3_Staging"
python "%~dp0historian_analysis.py" --ledger "%~dp0operations-live.sqlite" --plan "%~dp0production-plan.sqlite" --output "%~dp0Evidence_Center"
if errorlevel 1 (
 echo Evidence report not available. No source or project changes were made.
 pause
 exit /b 1
)
start "" "%~dp0Evidence_Center\Evidence_Center.html"
endlocal
