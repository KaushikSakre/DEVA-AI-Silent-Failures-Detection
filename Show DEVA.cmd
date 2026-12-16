@echo off
setlocal
cd /d "%~dp0"
title Beyond Tokens - DEVA progress
set PYTHONUTF8=1
python -u show_progress.py
if errorlevel 1 pause
