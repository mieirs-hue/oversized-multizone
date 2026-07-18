@echo off
setlocal

set "ROOT=%~dp0"
set "PYTHON=%ROOT%.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    set "PYTHON=python"
)

start "3-Zone FSSAE" "%PYTHON%" "%ROOT%src\run_3zone_fssae.py"