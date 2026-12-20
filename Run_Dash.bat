@echo off
cd /d "%~dp0"
python dashboard\app.py
if errorlevel 1 echo Install requirements first: python -m pip install -r requirements.txt
pause
