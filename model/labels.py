"""Landmark set and endpoint labels, from the OBSERVED outcome columns of the truth file.

Only the columns below are read. Latent parameters and latent_*_day columns never are.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from model.paths import require_seed_dir

LANDMARK_DAY = 30
END_DAY = 365
FAILURES = ["abrupt_array", "abrupt_channel", "slow"]
CENSOR_REASONS = ["end_of_followup", "array_retired"]
LABEL_COLUMNS = ["array_id", "channel_id", "end_day", "event_type", "censored", "censor_reason"]


def _read_channels(truth_dir, columns) -> pd.DataFrame:
    truth_dir = Path(truth_dir)
    require_seed_dir(truth_dir.parent)
    return pd.read_parquet(truth_dir / "channels_truth.parquet", columns=columns)


def landmark_labels(truth_dir) -> pd.DataFrame:
    """One row per channel with end_day > 30. Time origin is day 30.

    time        days from day 30 to min(end_day, 365), in (0, 335]
    event_any   PRIMARY: any failure with end_day <= 365
    event_slow  SECONDARY (cause-specific): slow failure with end_day <= 365. Abrupt
                failures are censored at their end_day
    cause       the failure type, or why the channel was censored ("day_365",
                "end_of_followup", "array_retired"). Descriptive only
    """
    df = _read_channels(truth_dir, LABEL_COLUMNS)
    unknown = set(df["event_type"]) - set(FAILURES) - {"censored"}
    if unknown:
        raise ValueError(f"unknown event types {sorted(unknown)}")
    if not (df["censored"] == (df["event_type"] == "censored")).all():
        raise ValueError("censored flag and event_type disagree")
    if not df.loc[df["censored"], "censor_reason"].isin(CENSOR_REASONS).all():
        raise ValueError("unknown censor reason")

    df = df[df["end_day"] > LANDMARK_DAY].reset_index(drop=True)
    in_window = df["end_day"] <= END_DAY
    out = df[["array_id", "channel_id"]].copy()
    out["time"] = df["end_day"].clip(upper=END_DAY) - LANDMARK_DAY
    out["event_any"] = in_window & df["event_type"].isin(FAILURES)
    out["event_slow"] = in_window & (df["event_type"] == "slow")
    out["cause"] = (df["event_type"].where(~df["censored"], df["censor_reason"])
                    .where(in_window, "day_365"))
    if not out["time"].between(1, END_DAY - LANDMARK_DAY).all():
        raise AssertionError("follow-up time outside (0, 335]")
    return out


def load_mechanisms(truth_dir) -> pd.DataFrame:
    """DIAGNOSTIC TABLES ONLY. Never join this to anything a model sees."""
    return _read_channels(truth_dir, ["array_id", "channel_id", "mechanism"])
