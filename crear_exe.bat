@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Creando TransformadorChroma.exe ===
where python >nul 2>nul
if errorlevel 1 (
  echo No se encuentra Python. Instalalo desde https://www.python.org/downloads/ marcando "Add Python to PATH".
  pause
  exit /b 1
)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m PyInstaller --onefile --windowed --name TransformadorChroma --collect-all google.genai app.py
if errorlevel 1 (
  echo Ha fallado la creacion del exe.
  pause
  exit /b 1
)
echo.
echo Listo. Tu programa esta en: %~dp0dist\TransformadorChroma.exe
explorer "%~dp0dist"
pause
