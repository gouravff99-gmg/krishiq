"""One-time project setup. Project-local only: nothing is installed globally.

    python scripts/setup/setup.py            # venv + Python deps + frontend deps
    python scripts/setup/setup.py --check    # only report what is missing

Creates .venv (Python 3.11, via `uv` if available, else the current interpreter if it is 3.11),
installs requirements-ml.txt + backend/requirements.txt + the `ml` package (editable), and runs
`npm install` in frontend/.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(cmd: list[str], cwd: Path = ROOT) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def check() -> list[str]:
    missing = []
    if not PY.exists():
        missing.append("Python venv (.venv)")
    else:
        r = subprocess.run([str(PY), "-c", "import torch, timm, fastapi, ml"], capture_output=True)
        if r.returncode:
            missing.append("Python packages in .venv")
    if not shutil.which("node") or not shutil.which("npm"):
        missing.append("Node.js 20+ and npm (install from https://nodejs.org)")
    elif not (ROOT / "frontend" / "node_modules").exists():
        missing.append("frontend/node_modules")
    if not (ROOT / "models" / "best_model" / "bundle.json").exists():
        missing.append("trained model bundle (models/best_model) - see README 'Training'")
    return missing


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        m = check()
        print("All set." if not m else "Missing:\n  - " + "\n  - ".join(m))
        return 1 if m else 0

    uv = shutil.which("uv")
    if not PY.exists():
        if uv:
            run([uv, "venv", "--python", "3.11", str(VENV)])
        elif sys.version_info[:2] == (3, 11):
            run([sys.executable, "-m", "venv", str(VENV)])
        else:
            print("Python 3.11 is required. Install `uv` (https://docs.astral.sh/uv/) or run this with python3.11.")
            return 1
    reqs = ["-r", "requirements-ml.txt", "-r", "backend/requirements.txt", "-e", "."]
    if uv:
        run([uv, "pip", "install", "--python", str(PY), *reqs])
    else:
        run([str(PY), "-m", "pip", "install", *reqs])

    npm = shutil.which("npm")  # resolves npm.cmd on Windows, which subprocess cannot find by bare name
    if npm:
        run([npm, "install"], cwd=ROOT / "frontend")
    else:
        print("npm not found: install Node.js 20+ to run the frontend.")
    for f in (ROOT / ".env.example", ROOT / "frontend" / ".env.example"):
        target = f.with_name(".env")
        if f.exists() and not target.exists():
            shutil.copy(f, target)
            print(f"created {target.relative_to(ROOT)} from example")
    m = check()
    print("\nSetup finished." + ("" if not m else " Still missing:\n  - " + "\n  - ".join(m)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
