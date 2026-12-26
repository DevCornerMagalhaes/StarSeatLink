@echo off
setlocal
cd /d "%~dp0"
if not defined SEATLINK_APP set "SEATLINK_APP=web.py"
if not exist "..\.venv\Scripts\pythonw.exe" (
    py -3.13 -m venv ..\.venv || goto failed
)
"..\.venv\Scripts\python.exe" -c "import PIL.ImageTk, grpc, hid, tkinter, webview, seat_pb2" || (
    "..\.venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
)
start "" "..\.venv\Scripts\pythonw.exe" %SEATLINK_APP% %*
exit /b 0
:failed
echo Check Python 3.13 x64 with Tcl/Tk and the py launcher.
pause
exit /b 1
