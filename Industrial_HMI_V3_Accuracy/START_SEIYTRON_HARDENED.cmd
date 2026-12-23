@echo off
pwsh -NoProfile -File "%~dp0Start_Hardened.ps1"
if errorlevel 1 pause
