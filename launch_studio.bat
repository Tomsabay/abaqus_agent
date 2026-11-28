@echo off
title Abaqus Agent Studio v3.0 (FSD for FEA)
echo ============================================================
echo   Abaqus Agent Studio v3.0 - FSD for FEA (Local BYOL)
echo   Opening http://127.0.0.1:8000/studio ...
echo ============================================================
cd /d "%~dp0"
set PY_CMD=python
if exist ".venv\Scripts\python.exe" set PY_CMD=.venv\Scripts\python.exe
start "" http://127.0.0.1:8000/studio
%PY_CMD% server.py
pause
