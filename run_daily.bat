@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
python alert.py >> log.txt 2>&1