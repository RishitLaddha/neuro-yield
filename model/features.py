"""Per-channel features from early impedance readings.

LEAKAGE RULE: this module reads only observables/measurements.parquet, and only rows with
day <= window. It never reads truth files. The caller passes the channels to process as
(array_id, channel_id) pairs and nothing else.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from joblib import Parallel, delayed
from scipy.optimize import least_squares

from model.paths import require_seed_dir

KEYS = ["array_id", "channel_id"]
OBSERVABLE_COLUMNS = KEYS + ["day", "Z_meas_kohm"]
RAW_FEATURES = ["Z0_hat", "A_hat", "tau_hat", "dZdt_early"]
FIT_DIAGNOSTICS = ["rmse", "converged", "tau_at_bound", "fit_failed"]
FEATURE_TABLE_COLUMNS = KEYS + RAW_FEATURES + FIT_DIAGNOSTICS

EARLY_STEP_DAYS = 3         # published reading schedule: every 3 days up to day 30
EARLY_SCHEDULE_END = 30
SLOPE_WINDOW_DAYS = 14      # dZdt_early always uses day <= 14

Z0_MIN_KOHM = 1.0           # "Z0 > 0": far below any real reading, keeps log(Z0_hat) finite
TAU_BOUNDS = (1.0, 365.0)   # days
TAU_START = 10.0            # days
A_BOUND_FACTOR = 5.0        # |A| <= 5 x the channel's observed range
TAU_BOUND_RTOL = 0.01       # tau_at_bound: within 1% of either bound

# Solver settings. Frozen on development seed 101 (not a reporting seed) using only
# convergence and parameter recovery, never outcomes. F_SCALE is scipy's default. A value
# tied to the 10% noise level would put simulator knowledge into the model.
F_SCALE_KOHM = 1.0
X_SCALE = "jac"


def scheduled_days(window: int) -> np.ndarray:
    """Every day on which a working channel must have a reading in [0, window]."""
    if not 0 < window <= EARLY_SCHEDULE_END:
        raise ValueError(f"window must be in (0, {EARLY_SCHEDULE_END}], got {window}")
    return np.arange(0, window + 1, EARLY_STEP_DAYS)


def load_early_readings(measurements_path, window: int) -> pd.DataFrame:
    """Read rows with day <= window. The filter runs inside pyarrow, so later rows
    never reach this code."""
    path = Path(measurements_path)
    if path.name != "measurements.parquet" or path.parent.name != "observables":
        raise ValueError(f"features may only be read from observables/measurements.parquet, got {path}")
    require_seed_dir(path.parent.parent)
    table = pq.read_table(path, columns=OBSERVABLE_COLUMNS, filters=[("day", "<=", window)])
    df = table.to_pandas()
    if df["day"].max() > window:
        raise AssertionError("a reading after the feature window was loaded")
    return df


def early_matrix(readings: pd.DataFrame, channels: pd.DataFrame, window: int):
    """Readings as a (channels x scheduled days) matrix. Fails if any reading is missing."""
    if list(channels.columns) != KEYS:
        raise ValueError(f"channels may only contain {KEYS}, got {list(channels.columns)}")
    days = scheduled_days(window)
    if readings.duplicated(KEYS + ["day"]).any():
        raise AssertionError("duplicate readings for the same channel and day")
    wide = readings.pivot(index=KEYS, columns="day", values="Z_meas_kohm")
    if list(wide.columns) != list(days):
        raise AssertionError(f"reading days {list(wide.columns)} differ from the schedule {list(days)}")
    wide = wide.reindex(pd.MultiIndex.from_frame(channels))
    n_missing = int(wide.isna().any(axis=1).sum())
    if n_missing:
        raise AssertionError(f"{n_missing} landmark channels lack the full schedule in [0, {window}]")
    return days.astype(float), wide.to_numpy(dtype=float)


def fit_channel(t, z, f_scale=F_SCALE_KOHM, x_scale=X_SCALE):
    """Robust fit of Z(t) = Z0 + A(1 - exp(-t/tau)).

    Returns Z0, A, tau, rmse (kOhm, plain residuals), converged. sigma*W(t) is not fitted:
    it is left in the residual.
    """
    spread = z.max() - z.min()
    if not (np.isfinite(z).all() and spread > 0):
        return np.nan, np.nan, np.nan, np.nan, False

    def residual(p):
        return p[0] + p[1] * (1 - np.exp(-t / p[2])) - z

    def jacobian(p):
        e = np.exp(-t / p[2])
        return np.column_stack([np.ones_like(t), 1 - e, -p[1] * e * t / p[2] ** 2])

    limit = A_BOUND_FACTOR * spread
    fit = least_squares(
        residual, [max(z[0], 2 * Z0_MIN_KOHM), z[-1] - z[0], TAU_START], jac=jacobian,
        bounds=([Z0_MIN_KOHM, -limit, TAU_BOUNDS[0]], [np.inf, limit, TAU_BOUNDS[1]]),
        loss="soft_l1", f_scale=f_scale, x_scale=x_scale)
    ok = bool(fit.status > 0 and np.isfinite(fit.x).all())
    return *fit.x, float(np.sqrt(np.mean(fit.fun ** 2))), ok


def _fit_rows(t, rows):
    return [fit_channel(t, z) for z in rows]


def early_slope(t, z_matrix) -> np.ndarray:
    """OLS slope of Z on day (kOhm/day) over readings with day <= 14."""
    use = t <= SLOPE_WINDOW_DAYS
    centred = t[use] - t[use].mean()
    return z_matrix[:, use] @ centred / (centred @ centred)


def extract_features(measurements_path, channels: pd.DataFrame, window: int = 30,
                     n_jobs: int = 4) -> pd.DataFrame:
    """Feature table for the given channels, using readings with day <= window only.

    Channels whose fit failed have NaN features here. They are filled after the
    train/test split by impute_failed(), because the medians must come from train arrays.
    """
    channels = channels.reset_index(drop=True)
    t, z = early_matrix(load_early_readings(measurements_path, window), channels, window)
    chunks = np.array_split(z, max(1, min(4 * n_jobs, len(z))))
    fits = Parallel(n_jobs=n_jobs)(delayed(_fit_rows)(t, c) for c in chunks)
    out = channels.copy()
    fitted = np.array([r for c in fits for r in c], dtype=float)
    out[["Z0_hat", "A_hat", "tau_hat", "rmse"]] = fitted[:, :4]
    out["converged"] = fitted[:, 4] == 1
    out["dZdt_early"] = early_slope(t, z)
    out["fit_failed"] = ~out["converged"]
    low, high = TAU_BOUNDS
    out["tau_at_bound"] = out["converged"] & (
        (out["tau_hat"] <= low * (1 + TAU_BOUND_RTOL)) |
        (out["tau_hat"] >= high * (1 - TAU_BOUND_RTOL)))
    out.loc[out["fit_failed"], RAW_FEATURES] = np.nan
    return out[FEATURE_TABLE_COLUMNS]


def impute_failed(features: pd.DataFrame, is_train: np.ndarray) -> pd.DataFrame:
    """Fill all 4 features of failed fits with medians of the converged TRAIN channels."""
    medians = features.loc[is_train & ~features["fit_failed"], RAW_FEATURES].median()
    out = features.copy()
    out.loc[out["fit_failed"], RAW_FEATURES] = medians.to_numpy()
    if out[RAW_FEATURES].isna().any().any():
        raise AssertionError("missing feature values after imputation")
    return out
