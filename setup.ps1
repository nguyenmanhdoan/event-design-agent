# One-click environment setup for event-design-agent on Windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Setting up event-design-agent Python environment in $Root\.venv ..."
python -m venv "$Root\.venv"
& "$Root\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$Root\.venv\Scripts\pip.exe" install -r "$Root\requirements.txt"
& "$Root\.venv\Scripts\playwright.exe" install chromium
& "$Root\bin\eda.cmd" doctor
Write-Host "[OK] Setup complete!"
