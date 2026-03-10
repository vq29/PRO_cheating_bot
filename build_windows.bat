@echo off
REM Pokemon Hunt Assistant - Windows Setup Script

echo Installing Python dependencies...
pip install -r requirements.txt

echo.
echo Checking for Tesseract installation...
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
    echo Tesseract found!
) else (
    echo.
    echo WARNING: Tesseract not found in default location!
    echo Please download and install from:
    echo https://github.com/UB-Mannheim/tesseract/wiki
    echo.
    pause
    exit /b 1
)

echo.
echo Building executable with all dependencies...
pyinstaller --onefile --windowed --name "Pokemon Hunt Assistant" --collect-all customtkinter gui.py

echo.
echo Build complete! Your executable is in the 'dist' folder.
echo.
echo If you get "ordinal 380" error on other PC:
echo 1. Install Visual C++ Redistributable on that PC:
echo    https://support.microsoft.com/en-us/help/2977003
echo 2. Try running the .exe again
echo.
echo Run: dist\"Pokemon Hunt Assistant.exe"
pause
