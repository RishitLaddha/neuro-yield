"""Cox, random survival forest and the static impedance baselines.

Cox and RSF settings were fixed in advance. Nothing is tuned.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.exceptions import ConvergenceError, ConvergenceWarning
from lifelines.statistics import proportional_hazard_test
from sksurv.ensemble import RandomSurvivalForest
from sksurv.metrics import concordance_index_censored
from sksurv.util import Surv

FALLBACK_PENALIZER = 0.01
RSF_SETTINGS = dict(n_estimators=200, min_samples_leaf=50, max_features="sqrt", n_jobs=4)
BAND_PERCENTILES = (2.5, 97.5)
MODEL_CONFIG = Path("config_model.json")


def harrell_c(event, time, risk) -> float:
    """Harrell's C. Pairs with equal risk count as one half."""
    return float(concordance_index_censored(np.asarray(event, bool), time, risk)[0])


# ---------------------------------------------------------------- Cox

def fit_cox(X: pd.DataFrame, event, time, clusters=None):
    """Cox model. Returns (fitted model, penalizer used).

    With clusters, standard errors are robust to correlation within arrays. The 0.01
    penalizer is used only if the unpenalised fit does not converge.
    """
    df = X.assign(_time=np.asarray(time), _event=np.asarray(event).astype(int))
    cluster_col = None
    if clusters is not None:
        df["_array"], cluster_col = np.asarray(clusters), "_array"
    for penalizer in (0.0, FALLBACK_PENALIZER):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", ConvergenceWarning)
                cox = CoxPHFitter(penalizer=penalizer).fit(df, "_time", "_event",
                                                           cluster_col=cluster_col)
            return cox, penalizer
        except (ConvergenceError, ConvergenceWarning) as problem:
            failure = problem
    raise RuntimeError("Cox did not converge, even with the penalizer") from failure


def cox_risk(cox, X: pd.DataFrame) -> np.ndarray:
    return cox.predict_log_partial_hazard(X).to_numpy()


def hazard_ratios(cox) -> pd.DataFrame:
    """Hazard ratio per 1 train SD, with 95% CI from the model's standard errors."""
    s = cox.summary
    return pd.DataFrame({"hr": s["exp(coef)"], "ci_low": s["exp(coef) lower 95%"],
                         "ci_high": s["exp(coef) upper 95%"], "p": s["p"]})


def ph_test(X: pd.DataFrame, event, time) -> pd.DataFrame:
    """Scaled Schoenfeld test of proportional hazards, one row per feature.

    Uses an UNCLUSTERED fit, which has the same coefficients. lifelines scales the
    residuals with the naive variance but divides by the model's standard errors. With
    cluster_col those are robust, so the two do not match and the statistic is wrong. The
    test here is self-consistent but ignores clustering, so its p-values are approximate.
    """
    cox, _ = fit_cox(X, event, time)
    df = X.assign(_time=np.asarray(time), _event=np.asarray(event).astype(int))
    result = proportional_hazard_test(cox, df, time_transform="rank")
    return pd.DataFrame({"statistic": result.test_statistic, "p": result.p_value},
                        index=cox.params_.index)


# ---------------------------------------------------------------- RSF

def fit_rsf(X: pd.DataFrame, event, time, seed: int) -> RandomSurvivalForest:
    y = Surv.from_arrays(np.asarray(event, bool), np.asarray(time, float))
    return RandomSurvivalForest(random_state=seed, **RSF_SETTINGS).fit(X.to_numpy(), y)


def rsf_risk(rsf, X: pd.DataFrame) -> np.ndarray:
    return rsf.predict(X.to_numpy())


# ---------------------------------------------------------------- static threshold

def fixed_band() -> tuple[float, float]:
    low, high = json.loads(MODEL_CONFIG.read_text())["threshold_band_kohm"]
    if not 0 < low < high:
        raise ValueError("threshold_band_kohm must be [low, high] with 0 < low < high")
    return float(low), float(high)


def percentile_band(z_train) -> tuple[float, float]:
    low, high = np.percentile(z_train, BAND_PERCENTILES)
    return float(low), float(high)


def threshold_risk(z, band) -> np.ndarray:
    """Distance outside the band on the log scale. 0 inside the band."""
    log_z, (low, high) = np.log(z), np.log(band)
    return np.maximum(0, np.maximum(low - log_z, log_z - high))


def continuous_risk(z, train_median: float) -> np.ndarray:
    """|log Z - log(train median Z)|. A static baseline with no ties."""
    return np.abs(np.log(z) - np.log(train_median))


BASELINES = ["Band percentile", "Band fixed", "Continuous"]


def baseline_risks(z, train: np.ndarray):
    """All three static baselines on the day-30 reading, fitted on train rows only.

    Returns {name: risk for every row} and the limits used.
    """
    bands = {"Band percentile": percentile_band(z[train]), "Band fixed": fixed_band()}
    risks = {name: threshold_risk(z, band) for name, band in bands.items()}
    median = float(np.median(z[train]))
    risks["Continuous"] = continuous_risk(z, median)
    return risks, {**bands, "Continuous": median}
