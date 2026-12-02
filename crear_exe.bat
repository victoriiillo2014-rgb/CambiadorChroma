@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   TRANSFORMADOR DE MONO CHROMA - CREAR EXE
echo ============================================
echo.
python --version
if errorlevel 1 (
  echo ERROR: No se encuentra Python. Instala Python 3.10 o superior.
  pause
  exit /b 1
)
echo.
echo Instalando dependencias...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo ERROR al instalar dependencias.
  pause
  exit /b 1
)
echo.
echo Generando icono de la aplicacion...
python generar_icono.py
if errorlevel 1 (
  echo ERROR al generar el icono.
  pause
  exit /b 1
)
echo Creando ejecutable...
python -m PyInstaller --noconfirm --clean --windowed --name TransformadorChroma --icon=icono.ico --add-data "icono.ico;." --collect-all google.genai app.py
if errorlevel 1 (
  echo ERROR al crear el ejecutable.
  pause
  exit /b 1
)
echo.
echo LISTO. El ejecutable esta en:
echo dist\TransformadorChroma\TransformadorChroma.exe
echo.
pause
