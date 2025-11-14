@echo off
setlocal

REM Build SQLiteBrowse.exe with PyInstaller
REM Requires: pyinstaller installed in current environment

REM Activate venv (adjust path if your venv is elsewhere)
call .venv\Scripts\activate.bat

pyinstaller --noconsole --onefile --noconfirm --add-data "database.png;." SQLiteBrowse.py

if %ERRORLEVEL% NEQ 0 (
    echo Build failed with error code %ERRORLEVEL%.
) else (
    echo Build completed. Executable is in the dist folder.
)

endlocal
pause
