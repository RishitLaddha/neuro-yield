"""Turn raw features into model inputs. Every number is fitted on TRAIN channels only."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from model.features import impute_failed

MODEL_FEATURES = ["log_Z0_hat", "A_hat", "log_tau_hat", "dZdt_early"]
WINSORISED = ["A_hat", "dZdt_early"]
WINSOR_QUANTILES = (0.005, 0.995)


@dataclass
class Prepared:
    X: pd.DataFrame        # standardised features, all rows
    limits: pd.DataFrame   # winsorising limits fitted on train rows
    clipped: pd.DataFrame  # True where a value was clipped (one column per winsorised feature)


def standardise(X: pd.DataFrame, train: np.ndarray) -> pd.DataFrame:
    """Scale with the train mean and SD."""
    return (X - X[train].mean()) / X[train].std(ddof=0)


def prepare(raw: pd.DataFrame, train: np.ndarray, winsorise: bool = True) -> Prepared:
    """Impute failed fits, winsorise A_hat and dZdt_early, take logs, standardise."""
    filled = impute_failed(raw, train)
    X = pd.DataFrame({"log_Z0_hat": np.log(filled["Z0_hat"]), "A_hat": filled["A_hat"],
                      "log_tau_hat": np.log(filled["tau_hat"]),
                      "dZdt_early": filled["dZdt_early"]})
    limits = X.loc[train, WINSORISED].quantile(list(WINSOR_QUANTILES))
    low, high = limits.iloc[0], limits.iloc[1]
    clipped = (X[WINSORISED] < low) | (X[WINSORISED] > high)
    if winsorise:
        X[WINSORISED] = X[WINSORISED].clip(low, high, axis=1)
    else:
        clipped[:] = False
    return Prepared(standardise(X, train)[MODEL_FEATURES], limits, clipped)
