#!/bin/bash
# Pokemon Hunt Assistant - macOS Setup Script

echo "Installing Tesseract via Homebrew..."
if ! command -v brew &> /dev/null; then
    echo "Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

brew install tesseract

echo ""
echo "Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "Building executable..."
pyinstaller --onefile --windowed --name "Pokemon Hunt Assistant" gui.py

echo ""
echo "Build complete! Your app is in the 'dist' folder."
echo "Run: ./dist/Pokemon\ Hunt\ Assistant"
echo ""
echo "Note: On first run, macOS may prevent execution."
echo "Go to: System Preferences > Security & Privacy > General"
echo "Click 'Open Anyway' next to the app"
