"""Convenience launcher for local development (`python run.py`)."""

import os
from pathlib import Path
import subprocess
import sys


def _read_port(backend_dir: Path) -> str:
    env_port = os.getenv("PORT", "").strip()
    if env_port:
        return env_port
    env_file = backend_dir / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("PORT="):
                val = stripped.split("=", 1)[1].strip()
                if val:
                    return val
    return "5122"


def main() -> None:
    backend_dir = Path(__file__).resolve().parent
    venv_python = backend_dir / ".venv" / "Scripts" / "python.exe"
    python_exe = str(venv_python) if venv_python.exists() else sys.executable
    port = _read_port(backend_dir)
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
                port,
                "--reload",
            ],
            cwd=backend_dir,
        )
    )


if __name__ == "__main__":
    main()
