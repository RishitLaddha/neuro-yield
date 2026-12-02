"""Calibration check of the simulator against published targets.

    python calibrate.py                 evaluate config_calibrated.json on the eval seeds
    python calibrate.py --tune          start from the Config defaults, search 4 knobs on
                                        the tuning seeds, save config_calibrated.json,
                                        then evaluate it on the eval seeds

HOW EACH TARGET IS COMPUTED (T3 was corrected once, see below)
-------------------------------------------------
Censored run: arrays have staggered planned follow-up (at most 2104 days).
  T1a  median and mean recording duration over ALL arrays. Duration is the failure day,
       or the censoring day if the array never failed. Plain statistics, no
       Kaplan-Meier, because Barrese's 182/387 describe all 78 arrays this way.
  T1b  median and mean failure day over arrays that failed.
  T2a  arrays that failed completely / all arrays.
  T2b  abrupt array failures / arrays that failed.
  T3   arrays where (channels with a reading of SNR >= 1.5) / 96 >= 0.40 at the scheduled
       reading nearest the target day, divided by the arrays in the denominator that day.
       Denominator rule (Sponheim 2021, Fig. 3 caption, PMC8981395):
         - abrupt array failure or administrative censoring: the array is excluded
           after its last recording (it leaves numerator AND denominator);
         - gradual signal loss (slow_yield): the array stays in the denominator for
           good and counts as below threshold.
       CORRECTED after tuning round 1, which divided by all arrays (uncensored run).
Uncensored run: same seed and same random world, every array followed to the horizon.
  C1, C2  mean measured amplitude over readings with SNR >= 1.5 at the reading nearest
       day 30 and day 2098. Not part of the tuning objective.

Array complete failure = abrupt array event, or viable channels < 5% of 96.
A target passes when the 5-seed mean is within 30% of the published value.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from sim.config import Config
from sim.simulate import generate, measurement_days

CONFIG_PATH = Path("config_calibrated.json")
RESULTS_DIR = Path("results")
README = Path("README.md")
TOLERANCE = 0.30

# key: (label, published value, source, used in the tuning objective?)
TARGETS = {
    "T1a_median": ("T1a median recording duration, all arrays (days)", 182.0, "Barrese 2013", True),
    "T1a_mean": ("T1a mean recording duration, all arrays (days)", 387.0, "Barrese 2013", True),
    "T1b_median": ("T1b median time to failure, failed arrays (days)", 133.0, "Barrese 2013", True),
    "T1b_mean": ("T1b mean time to failure, failed arrays (days)", 332.0, "Barrese 2013", True),
    "T2a": ("T2a fraction of arrays failing completely", 62 / 78, "Barrese 2013", True),
    "T2b": ("T2b abrupt fraction of complete failures", 45 / 62, "Barrese 2013", True),
    "T3a": ("T3a arrays with >=40% good channels, day 365", 0.5, "Sponheim 2021", True),
    "T3b": ("T3b arrays with >=40% good channels, day 1095", 0.1, "Sponheim 2021", True),
    "C1": ("C1 mean viable-channel amplitude, day 30 (uV)", 104.0, "Barrese 2013", False),
    "C2": ("C2 mean viable-channel amplitude, day 2098 (uV)", 48.0, "Barrese 2013", False),
    "Z14": ("Z1 mean impedance, all measured channels, day 14 (kOhm)", 755.0,
            "Barrese 2013, Sec. 4.6.1", False),
    "Zslope": ("Z2 slope of impedance, all measured channels, days 150-2000 (kOhm/day)", -0.23,
               "Barrese 2013, Sec. 4.6.1, Fig. 9/13", False),
}
SLOPE_WINDOW = (150, 2000)
# The brief's first version of T1, kept for transparency: not tuned and no PASS/FAIL.
INFO = {
    "T1b_median": ("INFO brief's original T1: median, failed arrays only (days)", 182.0),
    "T1b_mean": ("INFO brief's original T1: mean, failed arrays only (days)", 387.0),
}


def nearest_day(cfg: Config, target: float) -> int:
    days = measurement_days(cfg)
    return int(days[np.argmin(np.abs(days - target))])


def in_t3_denominator(arrays: pd.DataFrame, days) -> pd.DataFrame:
    """Sponheim Fig. 3 denominator rule. Boolean table: rows = days, columns = array_id.

    abrupt_array  counted only before the failure day (no reading exists on that day)
    censored      counted up to and including the last recording day
    slow_yield    always counted (after the loss it simply scores below threshold)
    """
    day = np.asarray(days)[:, None]
    end = arrays["end_day"].to_numpy()[None, :]
    event = arrays["event_type"].to_numpy()[None, :]
    unknown = set(arrays["event_type"]) - {"abrupt_array", "censored", "slow_yield"}
    if unknown:
        raise ValueError(f"no denominator rule for event types {sorted(unknown)}")
    counted = np.where(event == "slow_yield", True,
                       np.where(event == "abrupt_array", day < end, day <= end))
    return pd.DataFrame(counted.astype(bool), index=pd.Index(days, name="day"),
                        columns=arrays["array_id"].to_numpy())


def yield_curve(cfg: Config, censored_run) -> pd.Series:
    """T3 for every measurement day: good arrays / arrays in the denominator.

    Must be given the normal (censored) run. NaN when the denominator is empty.
    """
    days = measurement_days(cfg)
    counted = in_t3_denominator(censored_run.arrays, days)
    tr = censored_run.trajectories
    good = tr[tr["snr"] >= cfg.snr_threshold]
    n_good = (good.groupby(["day", "array_id"]).size().unstack(fill_value=0)
              .reindex(index=days, columns=counted.columns, fill_value=0))
    is_good = (n_good / cfg.n_channels >= cfg.yield_good_frac) & counted
    return is_good.sum(axis=1) / counted.sum(axis=1).replace(0, np.nan)


def amplitude_curve(cfg: Config, uncensored) -> pd.Series:
    """Mean measured amplitude over viable readings (SNR >= threshold), per day."""
    tr = uncensored.trajectories
    return tr[tr["snr"] >= cfg.snr_threshold].groupby("day")["amplitude_uv"].mean()


def all_channel_impedance(cfg: Config, seed: int, censored_run) -> pd.DataFrame:
    """Impedance of ALL measured channels on arrays still being recorded, as in Barrese.

    The normal run stops reading a channel when it fails. Here the same random world is
    generated with the SNR threshold at 0, so no channel fails slowly and its impedance
    continues. Readings are then cut to each array's recording period in the NORMAL run.
    Broken-wire channels stop at the break.
    """
    everyone = generate(cfg.with_(snr_threshold=0.0), seed).measurements
    arrays = censored_run.arrays.set_index("array_id")
    end = arrays["end_day"].reindex(everyone["array_id"]).to_numpy()
    abrupt = (arrays["event_type"] == "abrupt_array").reindex(everyone["array_id"]).to_numpy()
    day = everyone["day"].to_numpy()
    return everyone[np.where(abrupt, day < end, day <= end)]


def impedance_metrics(cfg: Config, readings: pd.DataFrame) -> dict:
    """Mean at the reading nearest day 14, and the OLS slope over all readings in the window."""
    day, z = readings["day"].to_numpy(float), readings["Z_meas_kohm"].to_numpy(float)
    window = (day >= SLOPE_WINDOW[0]) & (day <= SLOPE_WINDOW[1])
    daily = readings[window].groupby("day")["Z_meas_kohm"].mean()
    return {"Z14": z[day == nearest_day(cfg, 14)].mean(),
            "Zslope": np.polyfit(day[window], z[window], 1)[0],
            # Information only: every day weighted equally instead of every reading.
            "diag_Zslope_daily_means": np.polyfit(daily.index.to_numpy(float), daily, 1)[0],
            "diag_Z_day150": z[day == nearest_day(cfg, 150)].mean(),
            "diag_Z_day2000": pd.Series(z[day == nearest_day(cfg, 2000)]).mean()}


def compute_metrics(cfg: Config, seed: int) -> dict:
    censored_run = generate(cfg, seed)
    arrays = censored_run.arrays
    failed = arrays[~arrays["censored"]]
    uncensored = generate(cfg.without_censoring(), seed)
    yields = yield_curve(cfg, censored_run)
    d365, d1095 = nearest_day(cfg, 365), nearest_day(cfg, 1095)
    n_counted = in_t3_denominator(arrays, [d365, d1095]).sum(axis=1)
    amps = amplitude_curve(cfg, uncensored)
    tr = uncensored.trajectories
    viable = tr[tr["snr"] >= cfg.snr_threshold]
    d30, d2098 = nearest_day(cfg, 30), nearest_day(cfg, 2098)
    snr = viable[viable["day"].isin([d30, d2098])].groupby("day")["snr"].mean()
    return {
        "T1a_median": arrays["end_day"].median(),
        "T1a_mean": arrays["end_day"].mean(),
        "T1b_median": failed["failure_day"].median(),
        "T1b_mean": failed["failure_day"].mean(),
        "T2a": len(failed) / len(arrays),
        "T2b": (failed["event_type"] == "abrupt_array").mean(),
        "T3a": yields[d365],
        "T3b": yields[d1095],
        "C1": amps.get(d30, np.nan),
        "C2": amps.get(d2098, np.nan),
        **impedance_metrics(cfg, all_channel_impedance(cfg, seed, censored_run)),
        # Diagnostics only, not targets.
        "diag_T3_denominator_365": int(n_counted[d365]),
        "diag_T3_denominator_1095": int(n_counted[d1095]),
        "diag_snr_day30": snr.get(d30, np.nan),
        "diag_snr_day2098": snr.get(d2098, np.nan),
        "diag_n_viable_2098": int((viable["day"] == d2098).sum()),
        "diag_censored_mean_followup": arrays.loc[arrays["censored"], "end_day"].mean(),
    }


def evaluate(cfg: Config, seeds) -> pd.DataFrame:
    return pd.DataFrame([compute_metrics(cfg, s) for s in seeds], index=list(seeds))


def objective(metrics: pd.DataFrame) -> float:
    """Summed squared relative error of the seed-mean metrics (T1-T3 only)."""
    return float(sum((metrics[k].mean() / target - 1) ** 2
                     for k, (_, target, _, tuned) in TARGETS.items() if tuned))


# ---------------------------------------------------------------- tuning

def knobs_to_config(base: Config, x) -> Config:
    """x = log multipliers for 3 knobs, then a shift of the encapsulation weight.

    When the encapsulation weight moves, the leak and neural weights are rescaled in
    proportion, so the three mechanism weights act as a single knob.
    """
    w_enc = float(np.clip(base.w_encapsulation + x[3], 0.05, 0.80))
    rest = (1 - w_enc) / (base.w_insulation_leak + base.w_neural_loss)
    w_leak = base.w_insulation_leak * rest
    return base.with_(
        abrupt_hazard_scale=float(base.abrupt_hazard_scale * np.exp(x[0])),
        amp_decay_scale=float(base.amp_decay_scale * np.exp(x[1])),
        leak_onset_median_days=float(base.leak_onset_median_days * np.exp(x[2])),
        w_encapsulation=w_enc, w_insulation_leak=w_leak, w_neural_loss=1 - w_enc - w_leak)


def rounded(cfg: Config) -> Config:
    """Round the tuned knobs so the saved config is readable. Scored after rounding."""
    w_enc, w_leak = round(cfg.w_encapsulation, 3), round(cfg.w_insulation_leak, 3)
    return cfg.with_(abrupt_hazard_scale=round(cfg.abrupt_hazard_scale, 3),
                     amp_decay_scale=round(cfg.amp_decay_scale, 3),
                     leak_onset_median_days=round(cfg.leak_onset_median_days, 0),
                     w_encapsulation=w_enc, w_insulation_leak=w_leak,
                     w_neural_loss=round(1 - w_enc - w_leak, 3))


def tune(base: Config, max_evals: int, time_budget_s: float) -> Config:
    start, log = time.time(), []

    class OutOfTime(Exception):
        pass

    def f(x):
        if time.time() - start > time_budget_s:
            raise OutOfTime
        cfg = knobs_to_config(base, x)
        # Soft bounds: multipliers within about 0.37x-2.7x, weight shift within +/-0.25.
        limits = np.array([1.0, 1.0, 1.0, 0.25])
        penalty = float(np.sum(np.maximum(np.abs(x) - limits, 0) ** 2)) * 10
        score = objective(evaluate(cfg, base.tuning_seeds)) + penalty
        log.append({"eval": len(log), "score": score,
                    "abrupt_hazard_scale": cfg.abrupt_hazard_scale,
                    "amp_decay_scale": cfg.amp_decay_scale,
                    "leak_onset_median_days": cfg.leak_onset_median_days,
                    "w_encapsulation": cfg.w_encapsulation, "x": list(map(float, x))})
        return score

    simplex = np.array([[0, 0, 0, 0], [.2, 0, 0, 0], [0, .2, 0, 0],
                        [0, 0, .3, 0], [0, 0, 0, .1]], dtype=float)
    try:
        minimize(f, np.zeros(4), method="Nelder-Mead",
                 options={"initial_simplex": simplex, "maxfev": max_evals,
                          "xatol": 0.01, "fatol": 1e-4})
    except OutOfTime:
        print("tuning stopped: time budget reached")
    best = min(log, key=lambda r: r["score"])
    RESULTS_DIR.mkdir(exist_ok=True)
    pd.DataFrame(log).drop(columns="x").to_csv(RESULTS_DIR / "tuning_log.csv", index=False)
    print(f"tuning: {len(log)} evaluations in {time.time() - start:.0f} s, objective "
          f"{log[0]['score']:.4f} (start) -> {best['score']:.4f} (best)")
    return rounded(knobs_to_config(base, best["x"]))


# ---------------------------------------------------------------- reporting

def make_table(metrics: pd.DataFrame) -> pd.DataFrame:
    def entry(label, target, source, key, judged):
        mean, sd = metrics[key].mean(), metrics[key].std(ddof=1)
        rel = mean / target - 1
        verdict = ("PASS" if abs(rel) <= TOLERANCE else "FAIL") if judged else "info only"
        fmt = "{:.3f}" if target < 1 else "{:.1f}"
        return {"Target": label, "Source": source, "Published": fmt.format(target),
                "Simulated (mean +/- SD)": f"{fmt.format(mean)} +/- {fmt.format(sd)}",
                "Relative error": f"{rel:+.1%}", "Result": verdict}

    rows = [entry(lab, tgt, src, key, True) for key, (lab, tgt, src, _) in TARGETS.items()]
    rows += [entry(lab, tgt, "Brief (see README)", key, False)
             for key, (lab, tgt) in INFO.items()]
    return pd.DataFrame(rows)


def to_markdown(df: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.to_numpy()]
    return "\n".join(lines)


def parameter_table(path=CONFIG_PATH) -> str:
    """From the JSON file, whose source strings are the record of where values came from."""
    rows = [{"Parameter": f"`{name}`", "Value": entry["value"], "Unit": entry["unit"],
             "Source": entry["source"], "Meaning": entry["note"]}
            for name, entry in json.loads(Path(path).read_text()).items()]
    return to_markdown(pd.DataFrame(rows))


def placeholder_table(path=CONFIG_PATH) -> str:
    rows = [{"Parameter": f"`{name}`", "Value": entry["value"], "Unit": entry["unit"],
             "Source": entry["source"]}
            for name, entry in json.loads(Path(path).read_text()).items()
            if entry["source"].startswith(("PLACEHOLDER", "assumed"))]
    return (f"{len(rows)} parameters are still PLACEHOLDERs or assumed. \"Tuned\" values were adjusted by hand "
            f"or by the search, and still need a source or a sensitivity analysis. "
            f"`followup_max_days` is sourced, but the uniform shape of follow-up is also a "
            f"PLACEHOLDER.\n\n" + to_markdown(pd.DataFrame(rows)))


def update_readme(sections: dict) -> None:
    """Replace the text between <!-- NAME:START --> and <!-- NAME:END --> markers."""
    if not README.exists():
        return
    text = README.read_text()
    for name, body in sections.items():
        start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
        if start in text and end in text:
            head, rest = text.split(start, 1)
            text = f"{head}{start}\n{body}\n{end}{rest.split(end, 1)[1]}"
    README.write_text(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tune", action="store_true", help="search the 4 knobs first")
    ap.add_argument("--max-evals", type=int, default=250)
    ap.add_argument("--time-budget-min", type=float, default=60)
    args = ap.parse_args()

    if args.tune:
        raise SystemExit("--tune is disabled: it starts from the defaults in sim/config.py "
                         "and would discard the sourced impedance values and their source "
                         "strings in config_calibrated.json. Configs are frozen.")
        cfg = tune(Config(), args.max_evals, args.time_budget_min * 60)
        cfg.save(CONFIG_PATH)
        print(f"saved {CONFIG_PATH}")
    elif not CONFIG_PATH.exists():
        raise SystemExit("config_calibrated.json not found. Run: python calibrate.py --tune")
    cfg = Config.load(CONFIG_PATH)

    metrics = evaluate(cfg, cfg.eval_seeds)
    table = make_table(metrics)
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(RESULTS_DIR / "calibration_table.csv", index=False)
    metrics.to_csv(RESULTS_DIR / "calibration_per_seed.csv", index_label="seed")
    (RESULTS_DIR / "calibration_table.md").write_text(to_markdown(table) + "\n")
    update_readme({"CALIBRATION": to_markdown(table), "PARAMETERS": parameter_table(),
                   "PLACEHOLDERS": placeholder_table()})

    print(f"\nCalibration on seeds {cfg.eval_seeds} (PASS = within {TOLERANCE:.0%})\n")
    print(table.to_string(index=False))
    print(f"\nObjective (T1-T3, eval seeds): {objective(metrics):.4f}")
    print("\nDiagnostics (not targets), mean over seeds:")
    print(metrics.filter(like="diag_").mean().round(2).to_string())


if __name__ == "__main__":
    main()
