$ErrorActionPreference = "Stop"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --name "NEURA AI" --collect-all PySide6 neura_ai.py
if (-not (Get-Command ISCC.exe -ErrorAction SilentlyContinue)) {
  Write-Host "Inno Setup 6 est requis. Installe-le puis ajoute ISCC.exe au PATH." -ForegroundColor Yellow
  exit 1
}
ISCC.exe installer\NEURA_AI.iss
Write-Host "Installateur créé dans dist\NEURA_AI_Setup.exe"
