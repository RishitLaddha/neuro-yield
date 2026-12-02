"""Dataset locations. Model code may only read inside per-seed folders: data/seed_{s}/.

    data/seed_{s}/                    calibrated config (written in Step 0)
    data/seed_{s}/original_mix/       original 0.30/0.40/0.30 mix
    data/seed_{s}/positive_control/   positive control
    data/seed_{s}/positive_control_strong/   positive control with a stronger A link

Every call names its config. There is no default, so the wrong dataset cannot be picked up
by accident.
"""
from __future__ import annotations

import re
from pathlib import Path

DATA = Path("data")
PRIMARY = "original_mix"
SENSITIVITY = "calibrated"
POSITIVE_CONTROL = "positive_control"
STRONG_CONTROL = "positive_control_strong"
CONFIG_FILES = {name: f"config_{name}.json"
                for name in (PRIMARY, SENSITIVITY, POSITIVE_CONTROL, STRONG_CONTROL)}


def dataset_dir(config: str, seed: int) -> Path:
    if config not in CONFIG_FILES:
        raise ValueError(f"unknown config {config!r}, expected one of {list(CONFIG_FILES)}")
    base = DATA / f"seed_{seed}"
    return base if config == SENSITIVITY else base / config


def measurements_path(dataset) -> Path:
    return Path(dataset) / "observables" / "measurements.parquet"


def truth_dir(dataset) -> Path:
    return Path(dataset) / "truth"


def feature_cache(dataset, window: int) -> Path:
    return Path(dataset) / "features" / f"W{window}.parquet"


def require_seed_dir(dataset) -> None:
    """Accept only seed_<n>/ or seed_<n>/<known config>/. Rejects data/, old_single_run/..."""
    path = Path(dataset).resolve()
    if path.name.startswith("grid_") or (path.name in CONFIG_FILES and path.name != SENSITIVITY):
        path = path.parent  # grid_<cell>: temporary Stage D sweep datasets
    if not re.fullmatch(r"seed_\d+", path.name):
        raise ValueError(f"model code may only read seed_<n> folders, got {dataset}")
