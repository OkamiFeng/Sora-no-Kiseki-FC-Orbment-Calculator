@echo off
echo Starting Sora no Kiseki Orbment Calculator Server...
set PYTHONPATH=%CD%
call .venv\Scripts\activate
python backend/server.py
pause
