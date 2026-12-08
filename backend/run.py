"""Convenience launcher for local development (`python run.py`)."""

from pathlib import Path
import subprocess
import sys


def main() -> None:
    backend_dir = Path(__file__).resolve().parent
    venv_python = backend_dir / ".venv" / "Scripts" / "python.exe"
    python_exe = str(venv_python) if venv_python.exists() else sys.executable
    raise SystemExit(
        subprocess.call(
            [
                python_exe,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
                "--reload",
            ],
            cwd=backend_dir,
        )
    )


if __name__ == "__main__":
    main()
