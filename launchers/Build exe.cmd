@echo off
setlocal
cd /d "%~dp0.."
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    py -3.13 -m venv .venv || goto failed
)
"%PY%" -c "import PyInstaller, webview, grpc, hid, PIL" || (
    "%PY%" -m pip install -r SeatLink\requirements.txt pyinstaller==6.22.3 || goto failed
)
"%PY%" SeatLink\notices_bundle.py || goto failed
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name StarSeatLink ^
  --icon "%CD%\SeatLink\web\icon.ico" --version-file "%CD%\SeatLink\version.txt" ^
  --add-data "%CD%\build\THIRD_PARTY_NOTICES.txt;." ^
  --add-data "%CD%\SeatLink\web;web" --exclude-module tkinter --exclude-module PIL.ImageTk ^
  --paths SeatLink --workpath build --specpath build --distpath . SeatLink\web.py || goto failed
echo.
echo Ready: %CD%\StarSeatLink.exe
exit /b 0
:failed
echo Build failed.
pause
exit /b 1
