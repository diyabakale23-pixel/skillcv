
@echo off
cd /d "%~dp0"

start "SkillCV Backend" cmd /k "cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

timeout /t 3 /nobreak >nul

start "SkillCV Frontend" cmd /k "npm run dev"

timeout /t 5 /nobreak >nul

start http://localhost:8080
