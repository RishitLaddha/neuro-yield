"""Everything a model needs for one config and seed, with the train/test split applied."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import model.features as features_module
from model.features import KEYS, early_matrix, extract_features, load_early_readings
from model.labels import LANDMARK_DAY, landmark_labels
from model.paths import feature_cache, measurements_path, truth_dir
from model.split import train_mask


@dataclass
class Dataset:
    labels: pd.DataFrame     # one row per landmark channel
    features: pd.DataFrame   # raw features in the same row order (NaN where the fit failed)
    z_day30: np.ndarray      # day-30 impedance reading (kOhm), for the threshold baseline
    train: np.ndarray        # True for channels on train arrays

    @property
    def arrays(self) -> np.ndarray:
        return self.labels["array_id"].to_numpy()

    def outcome(self, endpoint: str):
        """(event, time in days since day 30)."""
        return self.labels[endpoint].to_numpy(), self.labels["time"].to_numpy(dtype=float)


def load_features(dataset: Path, channels: pd.DataFrame, window: int) -> pd.DataFrame:
    """Saved features, recomputed if the measurements or the feature code are newer."""
    cache, source = feature_cache(dataset, window), measurements_path(dataset)
    newest_input = max(source.stat().st_mtime, Path(features_module.__file__).stat().st_mtime)
    if cache.exists() and cache.stat().st_mtime > newest_input:
        table = pd.read_parquet(cache)
        if table[KEYS].astype(int).equals(channels.reset_index(drop=True).astype(int)):
            return table
    table = extract_features(source, channels, window)
    cache.parent.mkdir(exist_ok=True)
    table.to_parquet(cache, index=False)
    return table


def load_dataset(dataset, seed: int, window: int = 30) -> Dataset:
    dataset = Path(dataset)
    labels = landmark_labels(truth_dir(dataset))
    features = load_features(dataset, labels[KEYS], window)
    if not (features[KEYS].to_numpy() == labels[KEYS].to_numpy()).all():
        raise AssertionError("features and labels are in a different channel order")
    early = load_early_readings(measurements_path(dataset), LANDMARK_DAY)
    days, z = early_matrix(early, labels[KEYS], LANDMARK_DAY)
    if days[-1] != LANDMARK_DAY:
        raise AssertionError("the last early reading is not on day 30")
    return Dataset(labels, features, z[:, -1], train_mask(labels["array_id"], seed))
