"""Train experiments B and C, then measure A (the shipped model), B and C on the same photos. Deploys nothing.

    .venv-xpu/Scripts/python scripts/training/run_experiments.py

Start it again after an interruption: finished runs are kept, an unfinished one goes on after its last complete epoch.
Waits for the charger: on battery the laptop runs at a third of its speed and falls asleep. Same recipe and seed as the shipped model;
B and C see about the same number of photos per epoch.
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS, SHIPPED, SHIPPED_ON_V7 = ROOT / "experiments/convnext/runs", "20261229-185831", "20261229-185831-v7"
EXPERIMENTS = {"v7/b": [], "v7/c": ["--views", "10000"]}
CPU_PYTHON = ROOT / ".venv/Scripts/python.exe"  # has onnxruntime, for the phone files


def run(*args: str, python: str | Path = sys.executable) -> None:
    print(">", *args, flush=True)
    subprocess.run([str(python), "-W", "ignore", "-m", *args], cwd=ROOT, check=True, env=os.environ | {"PYTHONUTF8": "1"})


def on_charger() -> bool:
    if os.name != "nt":
        return True
    status = (ctypes.c_ubyte * 12)()  # SYSTEM_POWER_STATUS; the first byte is 0 on battery
    ctypes.windll.kernel32.GetSystemPowerStatus(status)
    return status[0] != 0


def existing(data: str) -> tuple[str | None, bool]:
    """Newest full run on this version of the data set, and whether it is finished."""
    version = (ROOT / "dataset/processed" / data / "VERSION").read_text(encoding="utf-8").strip()
    for d in sorted(RUNS.iterdir(), reverse=True):
        meta = json.loads((d / "config.json").read_text(encoding="utf-8")) if (d / "config.json").exists() else {}
        if meta.get("dataset_version") == version and meta.get("data") == data and not meta["pilot"] and (d / "last.pt").exists():
            return d.name, (d / "history.json").exists()
    return None, False


def main() -> None:
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # no sleep while this program runs; ends with it
    names = {}
    for data, extra in EXPERIMENTS.items():
        name, finished = existing(data)
        while not finished:
            while not on_charger():
                print("waiting for the charger", flush=True)
                time.sleep(60)
            run("ml.training.train", "--arch", "convnext", "--data", data, *extra, *(["--resume", name] if name else []))
            name, finished = existing(data)
        names[data] = name
    (RUNS / SHIPPED_ON_V7).mkdir(exist_ok=True)
    if not (RUNS / SHIPPED_ON_V7 / "best.pt").exists():
        os.link(RUNS / SHIPPED / "best.pt", RUNS / SHIPPED_ON_V7 / "best.pt")  # own folder: the shipped model's record stays as it is
    run("ml.evaluation.evaluate", "--arch", "convnext", "--run", SHIPPED_ON_V7, "--data", "v7/a")
    run("ml.evaluation.karnataka_test", "--bundle", "models/edge/v1.2.0", python=CPU_PYTHON)
    for name in names.values():
        run("ml.evaluation.evaluate", "--arch", "convnext", "--run", name)
        run("ml.evaluation.blind_test", "score", "--run", f"convnext/{name}")
        run("ml.evaluation.karnataka_test", "--run", f"convnext/{name}")
    run("ml.evaluation.replace", *(f"convnext_{n}" for n in names.values()))
    print("finished:", names)


if __name__ == "__main__":
    main()
