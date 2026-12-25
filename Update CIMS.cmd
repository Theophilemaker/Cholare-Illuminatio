@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update-cims.ps1" & pause & exit /b
