@echo off
cd /d "%~dp0"
start "" "http://localhost:5000"
uv run python tablero/iniciar_local.py
