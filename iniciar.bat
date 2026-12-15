@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Preparando Mesa Libre por primera vez...
  py -3.12 -m venv .venv || goto error
  .venv\Scripts\python -m pip install -r requirements.txt || goto error
)
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:5000"
.venv\Scripts\python app.py
goto fin
:error
echo No se pudo preparar el entorno. Revisa que Python 3.12 este instalado.
:fin
pause
