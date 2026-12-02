"""Stage C only: the clinic-like continuous monitor and false-alarm matching.

The monitor reads readings AFTER day 30. That is allowed because a flag on day d uses only
readings up to day d. Nothing here is used to build model features.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from model.features import KEYS, OBSERVABLE_COLUMNS
from model.labels import END_DAY, LANDMARK_DAY
from model.paths import measurements_path, require_seed_dir

N_CONSECUTIVE = 2


def load_later_readings(dataset) -> pd.DataFrame:
    """Readings with 30 < day <= 365."""
    require_seed_dir(dataset)
    table = pq.read_table(Path(measurements_path(dataset)), columns=OBSERVABLE_COLUMNS,
                          filters=[("day", ">", LANDMARK_DAY), ("day", "<=", END_DAY)])
    return table.to_pandas()


def monitor_flag_days(readings: pd.DataFrame, channels: pd.DataFrame, band) -> np.ndarray:
    """Day of the 2nd consecutive reading outside the band, per channel (NaN = never)."""
    r = readings.sort_values(KEYS + ["day"])
    outside = (r["Z_meas_kohm"] < band[0]) | (r["Z_meas_kohm"] > band[1])
    same = (r[KEYS] == r[KEYS].shift()).all(axis=1)
    flag = outside & outside.shift(fill_value=False) & same
    first = r[flag].groupby(KEYS)["day"].min()
    return first.reindex(pd.MultiIndex.from_frame(channels[KEYS])).to_numpy(dtype=float)


def cutoff_for_far(survivor_risk, far: float) -> float:
    """Cut-off c such that the share of survivors with risk > c is as close to far as
    possible without exceeding it."""
    risk = np.sort(np.asarray(survivor_risk, float))
    allowed = int(np.floor(far * len(risk) + 1e-9))
    return float(risk[len(risk) - allowed - 1]) if allowed < len(risk) else -np.inf


def alarm_summary(flag_day, failure_day, failed, survivor) -> dict:
    """FAR among survivors, sensitivity among failures, lead time among caught failures.
    A flag on or after the failure day is a miss. NaN flag_day means never flagged."""
    flag_day = np.asarray(flag_day, float)
    flagged = ~np.isnan(flag_day)
    caught = failed & flagged & (flag_day < failure_day)
    lead = (failure_day - flag_day)[caught]
    quartiles = np.percentile(lead, [25, 50, 75]) if len(lead) else [np.nan] * 3
    far, sens = flagged[survivor].mean(), caught.sum() / failed.sum()
    return {"FAR (%)": 100 * far, "Sensitivity (%)": 100 * sens,
            "Sensitivity - FAR (points)": 100 * (sens - far),
            "Lead time, 25th percentile (days)": quartiles[0],
            "Lead time, median (days)": quartiles[1],
            "Lead time, 75th percentile (days)": quartiles[2],
            "Caught failures (n)": int(caught.sum()), "Failures (n)": int(failed.sum()),
            "Survivors (n)": int(survivor.sum())}
