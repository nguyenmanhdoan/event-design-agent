@echo off
setlocal
set "ROOT=%~dp0.."
set "PY=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" if defined EDA_VENV_PYTHON set "PY=%EDA_VENV_PYTHON%"
if not exist "%PY%" set "PY=python"
"%PY%" "%ROOT%\engine\eda.py" %*
