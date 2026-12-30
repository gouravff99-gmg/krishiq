"""Start KRISHIK for development: FastAPI backend + Vite frontend, with prefixed logs.

    python run.py                 # both
    python run.py --backend-only
    python run.py --frontend-only

Ctrl+C stops both. Training is NOT started here (see README: python -m ml.training.train).
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def load_env_file() -> dict[str, str]:
    """KEY=VALUE lines from .env (optional). Real environment variables win."""
    f = ROOT / ".env"
    if not f.exists():
        return {}
    pairs = (l.split("=", 1) for l in f.read_text(encoding="utf-8").splitlines() if "=" in l and not l.lstrip().startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs if k.strip() not in os.environ}


BACKEND_PORT = int({**load_env_file(), **os.environ}.get("KRISHIK_BACKEND_PORT", "8000"))
FRONTEND_PORT = 5173


def stream(proc: subprocess.Popen, tag: str) -> None:
    for line in iter(proc.stdout.readline, ""):
        print(f"[{tag}] {line}", end="", flush=True)


def start(cmd: list[str], cwd: Path, tag: str, env: dict | None = None) -> subprocess.Popen:
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         env={**os.environ, **(env or {})}, **kw)
    threading.Thread(target=stream, args=(p, tag), daemon=True).start()
    return p


def stop(p: subprocess.Popen) -> None:
    if p.poll() is not None:
        return
    try:
        if os.name == "nt":
            p.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(p.pid, signal.SIGTERM)
        p.wait(timeout=8)
    except Exception:
        p.kill()


def wait_http(url: str, proc: subprocess.Popen, seconds: int = 90) -> bool:
    end = time.time() + seconds
    while time.time() < end and proc.poll() is None:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--backend-only", action="store_true")
    g.add_argument("--frontend-only", action="store_true")
    args = ap.parse_args()

    if not args.frontend_only and not PY.exists():
        print("Python environment missing. Run: python scripts/setup/setup.py")
        return 1
    npm = shutil.which("npm")
    if not args.backend_only and (not npm or not (ROOT / "frontend" / "node_modules").exists()):
        print("Frontend dependencies missing. Run: python scripts/setup/setup.py")
        return 1
    if not (ROOT / "models" / "best_model" / "bundle.json").exists():
        print("WARNING: no trained model in models/best_model - the API will start in 'degraded' mode.")

    procs: list[subprocess.Popen] = []
    try:
        if not args.frontend_only:
            procs.append(start([str(PY), "-m", "uvicorn", "app.main:app", "--app-dir", "backend",
                                "--host", "127.0.0.1", "--port", str(BACKEND_PORT)], ROOT, "api", load_env_file()))
        if not args.backend_only:
            procs.append(start([npm, "run", "dev", "--", "--host", "127.0.0.1"], ROOT / "frontend", "web",
                               {"VITE_API_BASE_URL": f"http://localhost:{BACKEND_PORT}"}))
        checks = []
        if not args.frontend_only:
            checks.append(("Backend ", f"http://localhost:{BACKEND_PORT}/api/v1/health", procs[0]))
        if not args.backend_only:
            checks.append(("Frontend", f"http://localhost:{FRONTEND_PORT}", procs[-1]))
        for name, url, p in checks:
            if not wait_http(url, p):
                print(f"\n{name.strip()} failed to start (see log lines above).")
                return 1
        print("\n" + "=" * 56)
        for name, url, _ in checks:
            print(f"  {name}  {url.replace('/api/v1/health', '')}")
        if not args.frontend_only:
            print(f"  API docs  http://localhost:{BACKEND_PORT}/docs")
        print("  Press Ctrl+C to stop.\n" + "=" * 56 + "\n", flush=True)
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
        print("A process exited; shutting down.")
        return 1
    except KeyboardInterrupt:
        print("\nStopping…")
        return 0
    finally:
        for p in procs:
            stop(p)


if __name__ == "__main__":
    sys.exit(main())
