"""
Build script to package QuickBill India as a standalone desktop app.

Usage:
    python build.py

This creates a distributable folder in dist/QuickBillIndia/ that can be
zipped and shared with customers. They just double-click 'Start QuickBill.command' (Mac)
or 'Start QuickBill.bat' (Windows) to launch.
"""
import os
import shutil
import platform

APP_NAME = "QuickBillIndia"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(PROJECT_DIR, "dist", APP_NAME)


def build():
    print("=" * 50)
    print(f"  Building {APP_NAME} Desktop Package")
    print("=" * 50)

    # Clean previous build
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    # Files to include
    files_to_copy = [
        "app.py",
        "db.py",
        "tamil_dict.py",
        "launcher.py",
        "requirements.txt",
    ]

    dirs_to_copy = [
        "Pages",
    ]

    # Copy files
    for f in files_to_copy:
        src = os.path.join(PROJECT_DIR, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(DIST_DIR, f))
            print(f"  Copied: {f}")

    # Copy directories
    for d in dirs_to_copy:
        src = os.path.join(PROJECT_DIR, d)
        dst = os.path.join(DIST_DIR, d)
        if os.path.exists(src):
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            print(f"  Copied: {d}/")

    # Create empty data directory
    os.makedirs(os.path.join(DIST_DIR, "data"), exist_ok=True)
    print("  Created: data/")

    # Create .streamlit config
    streamlit_dir = os.path.join(DIST_DIR, ".streamlit")
    os.makedirs(streamlit_dir, exist_ok=True)
    with open(os.path.join(streamlit_dir, "config.toml"), "w") as f:
        f.write("""[server]
headless = true
address = "127.0.0.1"
port = 8501

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#667eea"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"
""")
    print("  Created: .streamlit/config.toml")

    # Create platform-specific launcher scripts
    system = platform.system()

    # Windows batch file
    bat_content = '''@echo off
title QuickBill India
echo ============================================
echo   QuickBill India - Starting...
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed!
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

REM Install dependencies if needed
if not exist ".deps_installed" (
    echo Installing dependencies for first time...
    pip install -r requirements.txt
    echo. > .deps_installed
    echo Dependencies installed successfully!
    echo.
)

echo Starting QuickBill India...
echo Opening browser at http://127.0.0.1:8501
echo.
echo Press Ctrl+C to stop the application.
echo.
python launcher.py
pause
'''
    with open(os.path.join(DIST_DIR, "Start QuickBill.bat"), "w") as f:
        f.write(bat_content)
    print("  Created: Start QuickBill.bat (Windows)")

    # Mac/Linux shell script
    sh_content = '''#!/bin/bash
echo "============================================"
echo "  QuickBill India - Starting..."
echo "============================================"
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python3 is not installed!"
    echo "Please install Python from https://www.python.org/downloads/"
    read -p "Press Enter to exit..."
    exit 1
fi

# Install dependencies if needed
if [ ! -f ".deps_installed" ]; then
    echo "Installing dependencies for first time..."
    pip3 install -r requirements.txt
    touch .deps_installed
    echo "Dependencies installed successfully!"
    echo ""
fi

echo "Starting QuickBill India..."
echo "Opening browser at http://127.0.0.1:8501"
echo ""
echo "Press Ctrl+C to stop the application."
echo ""
python3 launcher.py
'''
    sh_path = os.path.join(DIST_DIR, "Start QuickBill.command")
    with open(sh_path, "w") as f:
        f.write(sh_content)
    os.chmod(sh_path, 0o755)
    print("  Created: Start QuickBill.command (Mac)")

    # Create README for customers
    readme = """# QuickBill India

## How to Start

### Windows:
1. Double-click **"Start QuickBill.bat"**
2. First launch will install dependencies automatically
3. Browser will open with the billing system

### Mac:
1. Double-click **"Start QuickBill.command"**
2. First launch will install dependencies automatically
3. Browser will open with the billing system

## Requirements
- Python 3.10 or higher (https://www.python.org/downloads/)
- Internet connection for first-time setup only

## Data
- All your data is stored locally in the `data/` folder
- Regular backups are recommended (Settings > Backup)

## Support
- Email: support@quickbillindia.in
- Phone: +91-XXXXXXXXXX
"""
    with open(os.path.join(DIST_DIR, "README.md"), "w") as f:
        f.write(readme)
    print("  Created: README.md")

    # Summary
    print("\n" + "=" * 50)
    print(f"  BUILD COMPLETE!")
    print(f"  Output: dist/{APP_NAME}/")
    print(f"  ")
    print(f"  To distribute:")
    print(f"  1. Zip the dist/{APP_NAME}/ folder")
    print(f"  2. Send to customer")
    print(f"  3. Customer double-clicks launcher")
    print("=" * 50)


if __name__ == "__main__":
    build()
