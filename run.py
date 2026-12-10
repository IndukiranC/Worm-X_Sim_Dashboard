import sys
import os
import argparse
import subprocess
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def run_backend(host="127.0.0.1", port=8000):
    """Starts the FastAPI backend using Uvicorn."""
    import uvicorn
    print(f"[*] Starting WORM-X Backend on http://{host}:{port} ...")
    uvicorn.run("backend.main:app", host=host, port=port, reload=False, log_level="info")

def run_dashboard(port=8501):
    """Starts the Streamlit SOC Dashboard."""
    print(f"[*] Starting WORM-X SOC Dashboard on http://127.0.0.1:{port} ...")
    app_path = BASE_DIR / "dashboard" / "app.py"
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.port", str(port), "--server.address", "127.0.0.1"]
    subprocess.run(cmd)

def run_terminal():
    """Starts the Rich Terminal Interface."""
    print("[*] Starting WORM-X Terminal Interface ...")
    cli_path = BASE_DIR / "terminal" / "cli.py"
    subprocess.run([sys.executable, str(cli_path)])

def run_tests():
    """Executes the test suite with pytest."""
    print("[*] Running WORM-X Test Suite ...")
    cmd = [sys.executable, "-m", "pytest", "-v"]
    subprocess.run(cmd)

def run_all():
    """Launches backend process and then opens Streamlit dashboard."""
    print("=" * 60)
    print("  WORM-X: CYBERSECURITY SIMULATOR & MONITORING PLATFORM")
    print("=" * 60)
    print("[1/2] Launching Backend Server on http://127.0.0.1:8000 ...")
    
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BASE_DIR)
    )

    # Wait for backend to initialize
    time.sleep(2.0)

    try:
        print("[2/2] Launching SOC Dashboard on http://127.0.0.1:8501 ...")
        app_path = BASE_DIR / "dashboard" / "app.py"
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", str(app_path),
            "--server.port", "8501", "--server.address", "127.0.0.1"
        ])
    except KeyboardInterrupt:
        print("\n[*] Shutting down WORM-X services ...")
    finally:
        backend_proc.terminate()
        backend_proc.wait()
        print("[✓] Clean shutdown complete.")

def main():
    parser = argparse.ArgumentParser(description="WORM-X Master Application Launcher")
    parser.add_argument("--backend", action="store_true", help="Launch FastAPI backend API server")
    parser.add_argument("--dashboard", action="store_true", help="Launch Streamlit SOC web dashboard")
    parser.add_argument("--terminal", action="store_true", help="Launch Rich terminal CLI")
    parser.add_argument("--test", action="store_true", help="Execute pytest test suite")
    parser.add_argument("--all", action="store_true", help="Launch backend and dashboard together")

    args = parser.parse_args()

    if args.backend:
        run_backend()
    elif args.dashboard:
        run_dashboard()
    elif args.terminal:
        run_terminal()
    elif args.test:
        run_tests()
    elif args.all:
        run_all()
    else:
        # Default with no arguments: run all
        run_all()

if __name__ == "__main__":
    main()
