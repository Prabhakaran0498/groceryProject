"""
Desktop launcher for QuickBill India.
This script launches the Streamlit app as a standalone desktop application.
Double-click this file (or the built .exe/.app) to start.
"""
import subprocess
import sys
import os
import webbrowser
import time
import socket

APP_NAME = "QuickBill India"
HOST = "127.0.0.1"
PORT = 8501


def find_free_port(start=8501):
    """Find a free port starting from the given port."""
    for port in range(start, start + 100):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((HOST, port))
                return port
        except OSError:
            continue
    return start


def get_app_dir():
    """Get the directory where the app files are located."""
    if getattr(sys, 'frozen', False):
        # Running as compiled exe
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


def main():
    app_dir = get_app_dir()
    app_file = os.path.join(app_dir, "app.py")

    if not os.path.exists(app_file):
        print(f"Error: {app_file} not found!")
        input("Press Enter to exit...")
        sys.exit(1)

    port = find_free_port(PORT)
    url = f"http://{HOST}:{port}"

    print(f"╔══════════════════════════════════════╗")
    print(f"║     {APP_NAME} - Starting...        ║")
    print(f"╠══════════════════════════════════════╣")
    print(f"║  URL: {url:<30} ║")
    print(f"║  Press Ctrl+C to stop               ║")
    print(f"╚══════════════════════════════════════╝")

    # Find streamlit executable
    if getattr(sys, 'frozen', False):
        streamlit_cmd = os.path.join(app_dir, "streamlit")
        if not os.path.exists(streamlit_cmd):
            streamlit_cmd = "streamlit"
    else:
        streamlit_cmd = sys.executable.replace("python", "streamlit").replace("python3", "streamlit")
        # Fallback: use python -m streamlit
        streamlit_cmd = None

    if streamlit_cmd:
        cmd = [streamlit_cmd, "run", app_file,
               f"--server.port={port}",
               f"--server.address={HOST}",
               "--server.headless=true",
               "--browser.gatherUsageStats=false",
               "--theme.primaryColor=#667eea"]
    else:
        cmd = [sys.executable, "-m", "streamlit", "run", app_file,
               f"--server.port={port}",
               f"--server.address={HOST}",
               "--server.headless=true",
               "--browser.gatherUsageStats=false",
               "--theme.primaryColor=#667eea"]

    # Start the Streamlit server
    process = subprocess.Popen(cmd, cwd=app_dir)

    # Wait for server to start, then open browser
    time.sleep(3)
    webbrowser.open(url)

    try:
        process.wait()
    except KeyboardInterrupt:
        print("\nShutting down...")
        process.terminate()
        process.wait()
        print("Goodbye!")


if __name__ == "__main__":
    main()
