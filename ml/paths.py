"""Project-relative paths. Every script resolves locations from here; nothing is machine-specific."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"
RAW = DATASET / "raw"
PROCESSED = DATASET / "processed"
EXTERNAL = DATASET / "external_test"
METADATA = DATASET / "metadata"
MODELS = ROOT / "models"
EXPERIMENTS = ROOT / "experiments"
REPORTS = ROOT / "reports"
