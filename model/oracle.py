"""DIAGNOSTIC ONLY: a Cox model on the TRUE latent Z0, A and tau.

This deliberately uses truth, to show how much signal perfect knowledge of the early
impedance curve would give. It is never reported as a model. No other module in model/
may import this file (tested).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from model.features import KEYS
from model.labels import _read_channels
from model.preprocess import standardise

ORACLE_FEATURES = ["log_Z0_true", "A_true", "log_tau_true"]


def oracle_inputs(truth_dir, channels: pd.DataFrame, train: np.ndarray) -> pd.DataFrame:
    """log Z0, A and log tau, standardised on train rows. No winsorising (no fit errors)."""
    truth = _read_channels(truth_dir, KEYS + ["Z0_kohm", "A_kohm", "tau_days"])
    t = channels[KEYS].merge(truth, on=KEYS, how="left", validate="one_to_one")
    if t.isna().any().any():
        raise AssertionError("a landmark channel is missing from the truth file")
    X = pd.DataFrame({"log_Z0_true": np.log(t["Z0_kohm"]), "A_true": t["A_kohm"],
                      "log_tau_true": np.log(t["tau_days"])})
    return standardise(X, train)[ORACLE_FEATURES]
