@echo off
rem Double-click to start the website. It asks for a model key, which you can skip.
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m datacard_auditor.web --ask-key %*
) else (
  python -m datacard_auditor.web --ask-key %*
)
pause
