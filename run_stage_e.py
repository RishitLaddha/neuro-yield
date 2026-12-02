"""Stage E (a): stress tests on the PRIMARY config, one change at a time.

    .venv-model/bin/python run_stage_e.py --time-only
    .venv-model/bin/python run_stage_e.py

  window 21, 14, 7 days  features from days 0..W only (landmark and labels unchanged)
  noise x2, x3           measurement noise 10% -> 20%, 30% (frozen config changed in memory)
Baseline (window 30, noise x1) is Stage C. The static baselines keep using the day-30 reading,
so the models see LESS data than the day-30 threshold in the window tests; a same-window
continuous threshold (last reading inside the window) is reported as well.
"""
import argparse
import shutil
import time

import numpy as np
import pandas as pd
from sksurv.metrics import concordance_index_ipcw
from sksurv.util import Surv

from model.dataset import load_dataset
from model.features import KEYS, early_matrix, load_early_readings
from model.freeze import verify_frozen
from model.labels import landmark_labels
from model.models import (BASELINES, baseline_risks, continuous_risk, cox_risk, fit_cox,
                          fit_rsf, harrell_c, rsf_risk)
from model.paths import CONFIG_FILES, DATA, PRIMARY, dataset_dir, measurements_path, truth_dir
from model.preprocess import prepare
from model.report import RESULTS, save_figure, save_tables, to_markdown, upsert_section
from run_stage_d import write_dataset
from sim.config import Config
from sim.simulate import generate

SEEDS = [1, 2, 3, 4, 5]
ENDPOINTS = {"event_any": "any failure (primary)", "event_slow": "slow failure (secondary)"}
SETTINGS = [("window", 21), ("window", 14), ("window", 7), ("noise", 2.0), ("noise", 3.0)]
BASELINE_SETTING = ("window", 30)
TAU = 334
MODELS = ["Cox", "RSF", *BASELINES]
SAME_WINDOW = "Continuous (day-W reading)"


def label(setting) -> str:
    kind, v = setting
    return f"window {v} d" if kind == "window" else f"noise x{v:g} ({10 * v:g}%)"


def run_unit(base, setting, seed):
    kind, value = setting
    primary_folder = dataset_dir(PRIMARY, seed)
    temp = None
    window = 30
    if kind == "window":
        folder, window = primary_folder, value
    else:
        temp = folder = DATA / f"seed_{seed}" / f"grid_noise{value:g}"
        if temp.exists():
            shutil.rmtree(temp)
        write_dataset(generate(base.with_(z_meas_noise_sd=base.z_meas_noise_sd * value), seed), folder)
    data = load_dataset(folder, seed, window)
    same_labels = bool(landmark_labels(truth_dir(primary_folder)).equals(data.labels))
    readings = load_early_readings(measurements_path(folder), window)
    _, z = early_matrix(readings, data.labels[KEYS], window)
    z_window = z[:, -1]
    X = prepare(data.features, data.train).X
    tr, te = data.train, ~data.train
    static, _ = baseline_risks(data.z_day30, tr)
    static[SAME_WINDOW] = continuous_risk(z_window, float(np.median(z_window[tr])))
    key = {"setting": label(setting), "kind": kind, "value": value, "seed": seed}
    rows = [{**key, "endpoint": "-", "model": "-", "metric": m, "value_": v} for m, v in [
        ("Fit failure rate (%)", 100 * data.features["fit_failed"].mean()),
        ("tau_at_bound rate (%)", 100 * data.features["tau_at_bound"].mean()),
        ("Labels identical to primary (1 = yes)", float(same_labels))]]
    for endpoint in ENDPOINTS:
        event, t = data.outcome(endpoint)
        cox, penalizer = fit_cox(X[tr], event[tr], t[tr])
        rsf = fit_rsf(X[tr], event[tr], t[tr], seed)
        score = {"Cox": cox_risk(cox, X), "RSF": rsf_risk(rsf, X), **static}
        del rsf
        y_train, y_test = Surv.from_arrays(event[tr], t[tr]), Surv.from_arrays(event[te], t[te])
        rows.append({**key, "endpoint": endpoint, "model": "Cox", "metric": "Penalizer used",
                     "value_": penalizer})
        for model, risk in score.items():
            r = risk[te]
            rows += [{**key, "endpoint": endpoint, "model": model, "metric": "Uno C",
                      "value_": float(concordance_index_ipcw(y_train, y_test, r, tau=TAU)[0])},
                     {**key, "endpoint": endpoint, "model": model, "metric": "Harrell C",
                      "value_": harrell_c(event[te], t[te], r)}]
    if temp is not None:
        shutil.rmtree(temp)
    return [{**r, "value": r.pop("value_")} for r in rows]


def cell(values, digits=3):
    v = pd.Series(values, dtype=float)
    return f"{v.mean():.{digits}f} +/- {v.std(ddof=1):.{digits}f}"


def uno_table(df, stage_c):
    """Rows: baseline setting from Stage C, then the five stress settings."""
    c = stage_c[(stage_c["config"] == PRIMARY) & (stage_c["metric"] == "Uno C")]
    c = c.assign(setting=label(BASELINE_SETTING))
    u = pd.concat([c[["setting", "seed", "endpoint", "model", "value"]],
                   df[df["metric"] == "Uno C"][["setting", "seed", "endpoint", "model", "value"]]])
    return u


def verdicts(u):
    out, tables = [], []
    for endpoint, name in ENDPOINTS.items():
        rows = []
        for setting in dict.fromkeys(u["setting"]):
            g = u[(u["setting"] == setting) & (u["endpoint"] == endpoint)]
            w = g.pivot(index="seed", columns="model", values="value")
            row = {"Setting": setting + (" (Stage C)" if setting == label(BASELINE_SETTING) else "")}
            for m in ["Cox", "RSF", "Continuous", "Band percentile", "Band fixed"]:
                row[m] = cell(w[m])
            row[SAME_WINDOW] = cell(w[SAME_WINDOW]) if SAME_WINDOW in w else "same"
            for m in ["Cox", "RSF"]:
                d = w[m] - w["Continuous"]
                clear = d.mean() - 2 * d.std(ddof=1) > 0
                row[f"{m} - Continuous"] = f"{cell(d)} ({(d > 0).sum()}/5)"
                row[f"{m} clearly beats it?"] = "yes" if clear else "NO"
                out.append((endpoint, setting, m, clear))
            rows.append(row)
        tables.append((name, pd.DataFrame(rows)))
    return out, tables


def sentence(out):
    lines = []
    for endpoint, name in ENDPOINTS.items():
        for m in ["Cox", "RSF"]:
            yes = [s for e, s, mm, c in out if e == endpoint and mm == m and c]
            lines.append(f"- {name}: {m} clearly beats the continuous threshold in "
                         + (", ".join(yes) if yes else "none of the settings") + ".")
    return lines


def figure(u, stage_c):
    import make_figures as style
    import matplotlib.pyplot as plt
    colour = {"Cox": style.BLUE, "RSF": style.ORANGE, "Continuous": style.AQUA,
              "Band percentile": "#6f6f6f", "Band fixed": "#bdbdbd"}
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharey=True, layout="constrained")
    base = label(BASELINE_SETTING)
    sweeps = {"window": ([7, 14, 21, 30], lambda v: base if v == 30 else label(("window", v)),
                         "Days of impedance used for the model features (day)"),
              "noise": ([1, 2, 3], lambda v: base if v == 1 else label(("noise", float(v))),
                        "Measurement noise (multiple of the 10% baseline)")}
    for r, endpoint in enumerate(ENDPOINTS):
        for c, (kind, (xs, name, xlabel)) in enumerate(sweeps.items()):
            ax = axes[r, c]
            for model in colour:
                m, s = [], []
                for x in xs:
                    v = u[(u["setting"] == name(x)) & (u["endpoint"] == endpoint)
                          & (u["model"] == model)]["value"]
                    m.append(v.mean()); s.append(v.std(ddof=1))
                ax.errorbar(xs, m, yerr=s, fmt="o-", lw=1.5, ms=6, capsize=3,
                            color=colour[model], label=model)
            ax.axhline(0.5, color=style.INK, lw=1, ls="--")
            ax.set_xticks(xs)
            if kind == "window":
                ax.invert_xaxis() if False else None
            if r == 1:
                ax.set_xlabel(xlabel)
        axes[r, 0].set_ylabel(f"Uno C ({ENDPOINTS[endpoint].split(' (')[0]}; 0.5 = chance)")
    axes[0, 0].set_title("Fewer early readings")
    axes[0, 1].set_title("Noisier readings")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=5)
    return fig


def report(df, stage_c):
    u = uno_table(df, stage_c)
    out, tables = verdicts(u)
    diag = df[df["metric"].isin(["Fit failure rate (%)", "tau_at_bound rate (%)",
                                 "Labels identical to primary (1 = yes)"])]
    diag_rows = [{"Setting": s, **{m: cell(g[g["metric"] == m]["value"], 1)
                                   for m in ["Fit failure rate (%)", "tau_at_bound rate (%)"]},
                  "Labels identical to primary": f"{int(g[g['metric'] == 'Labels identical to primary (1 = yes)']['value'].sum())}/5"}
                 for s, g in diag.groupby("setting", sort=False)]
    pen = int((df[df["metric"] == "Penalizer used"]["value"] > 0).sum())
    fig = figure(u, stage_c)

    def m(setting, endpoint, model):
        return u[(u["setting"] == setting) & (u["endpoint"] == endpoint)
                 & (u["model"] == model)]["value"].mean()
    w7, n3, base = label(("window", 7)), label(("noise", 3.0)), label(BASELINE_SETTING)
    save_figure(fig, "fig_stress_tests",
                f"**Cutting the feature window from 30 to 7 days barely changes Cox or RSF (slow-failure "
                f"Cox Uno C {m(base, 'event_slow', 'Cox'):.3f} to {m(w7, 'event_slow', 'Cox'):.3f}), "
                f"while tripling the measurement noise lowers it more ({m(n3, 'event_slow', 'Cox'):.3f}); "
                f"the day-30 thresholds stay at chance throughout.** For any failure (headline) every "
                f"model is within about 0.01 of chance in every setting. Uno C on test arrays (about 50 "
                f"per seed), mean ± SD over seeds 1 to 5, original-mix (primary) config, one change at a "
                f"time. Left: features from days 0 to the window (the thresholds still use the day-30 "
                f"reading). Right: measurement noise. The 30-day and 1x points are Stage C. Top: any "
                f"failure. Bottom: slow failure.")
    body = "\n".join([
        "## Stage E (a): window and noise stress tests", "",
        f"**Primary config: {PRIMARY}**, seeds {SEEDS}, test arrays, Uno C (mean +/- SD), one "
        "change at a time. **Window:** features from days 0 to W only (labels and the day-30 "
        "landmark unchanged). **Noise:** measurement noise 20% and 30% instead of 10%, set in "
        "memory (frozen files untouched). The window 30 / noise x1 row is Stage C. The "
        "continuous, band and fixed-band baselines use the **day-30 reading**, so in the window "
        "tests the models see less data than they do; the same-window continuous threshold (last "
        "reading inside the window) is in the last column. \"Clearly beats\" means the mean paired "
        "difference minus 2 SD is above 0. **Any failure is the headline endpoint.**", "",
        *[ln for name, t in tables for ln in (f"### {name}", "", to_markdown(t), "")],
        "**Where the models stop beating the continuous threshold:**", "", *sentence(out), "",
        "**How to read this.** For any failure, every difference from the continuous threshold is "
        "0.003 to 0.011 in C: **statistically clear in some cells but practically negligible "
        "everywhere**, and where the \"clearly beats\" flag flips (for example RSF at window 7 d "
        "versus 30 d) the change is within seed-to-seed noise, not a trend. Cutting the window "
        "from 30 to 7 days barely changes Cox or RSF, probably because the early rise has "
        "mostly finished within a few days (median tau is 3 days); this was not tested "
        "separately. The one systematic trend is noise: slow-failure Cox falls as noise "
        "rises. Fits get less stable with fewer readings or more noise "
        "(tau at a bound, table below).", "",
        f"Cox needed the 0.01 penalizer in {pen} fits.", "",
        "### Fit quality in each setting", "", "For reference, the 30-day window (Stage A, same primary config) "
        "has 9.1% of tau fits at a bound and a fit failure rate of 0.03%.", "",
        to_markdown(pd.DataFrame(diag_rows)), ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_E_A", body, "Modelling results")
    return body


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--time-only", action="store_true")
    args = ap.parse_args()
    verify_frozen()
    base = Config.load(CONFIG_FILES[PRIMARY])
    if args.time_only:
        times = []
        for setting in [("window", 14), ("noise", 2.0)]:
            t0 = time.perf_counter()
            run_unit(base, setting, 1)
            times.append(time.perf_counter() - t0)
            print(f"{label(setting)}: {times[-1]:.0f} s per seed", flush=True)
        print(f"estimated total: {(3 * times[0] + 2 * times[1]) * len(SEEDS) / 60:.0f} min "
              f"(5 settings x 5 seeds; RSF on both endpoints)")
        return
    start, rows = time.perf_counter(), []
    for setting in SETTINGS:
        for seed in SEEDS:
            t0 = time.perf_counter()
            rows += run_unit(base, setting, seed)
            print(f"{label(setting)} seed {seed}: {time.perf_counter() - t0:.0f} s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "stage_e_stress_per_seed.csv", index=False)
    stage_c = pd.read_csv(RESULTS / "stage_c_discrimination_per_seed.csv")
    (df.groupby(["setting", "endpoint", "model", "metric"], sort=False)["value"]
     .agg(["mean", "std", "count"]).to_csv(RESULTS / "stage_e_stress_summary.csv"))
    report(df, stage_c)
    print(f"Stage E (a) total: {(time.perf_counter() - start) / 60:.1f} min")


if __name__ == "__main__":
    main()
