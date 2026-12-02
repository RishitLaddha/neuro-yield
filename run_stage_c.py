"""Stage C: discrimination, time-dependent AUC, calibration and lead time.

    .venv-model/bin/python run_stage_c.py

Configs are frozen; the script checks their hashes first. Everything fitted is fitted on
train arrays only. Models, features and splits are the same as in Stage B.
"""
import time

import numpy as np
import pandas as pd
from sksurv.metrics import concordance_index_ipcw, cumulative_dynamic_auc
from sksurv.nonparametric import kaplan_meier_estimator
from sksurv.util import Surv

from model.dataset import load_dataset
from model.freeze import verify_frozen
from model.labels import END_DAY, LANDMARK_DAY
from model.models import (BASELINES, baseline_risks, cox_risk, fit_cox, fit_rsf, harrell_c,
                          rsf_risk)
from model.monitor import alarm_summary, cutoff_for_far, load_later_readings, monitor_flag_days
from model.paths import PRIMARY, SENSITIVITY, dataset_dir
from model.preprocess import prepare
from model.report import RESULTS, save_figure, save_tables, to_markdown, upsert_section

SEEDS = [1, 2, 3, 4, 5]
ENDPOINTS = {"event_any": "any failure (primary)", "event_slow": "slow failure (secondary)"}
MODELS = ["Cox", "RSF", *BASELINES]
HORIZON = END_DAY - LANDMARK_DAY              # 335 days after the landmark = day 365
TAU = 334                                     # Uno C truncation
HEADLINE_TIMES = [90, 180, 334]               # days after the landmark
AUC_TIMES = [60, 90, 152, 180, 334]           # 60 and 152 = implant days 90 and 182
MONITOR = "Continuous monitor"
LEAD_METHODS = [MONITOR, "Cox", "RSF", "Continuous", "Band percentile", "Band fixed"]


def metrics_for(y_train, event, t, risk) -> dict:
    y_test = Surv.from_arrays(event, t)
    out = {"Harrell C": harrell_c(event, t, risk),
           "Uno C": float(concordance_index_ipcw(y_train, y_test, risk, tau=TAU)[0])}
    # Failures after day 334 cannot be weighted (everyone is censored at 335), so for the
    # AUC they count as still working at day 334.
    y_auc = Surv.from_arrays(event & (t <= TAU), t)
    auc, _ = cumulative_dynamic_auc(y_train, y_auc, risk, AUC_TIMES)
    out.update({f"AUC at {d} d": float(a) for d, a in zip(AUC_TIMES, auc)})
    return out


def observed_failure(event, t) -> float:
    """1 - Kaplan-Meier survival at day 365."""
    times, surv = kaplan_meier_estimator(event, t)
    return float(1 - surv[times <= HORIZON][-1]) if (times <= HORIZON).any() else 0.0


def deciles(pred, event, t) -> pd.DataFrame:
    group = pd.qcut(pd.Series(pred).rank(method="first"), 10, labels=False).to_numpy()
    return pd.DataFrame([{"decile": g + 1, "predicted": pred[group == g].mean(),
                          "observed": observed_failure(event[group == g], t[group == g]),
                          "n": int((group == g).sum())} for g in range(10)])


def run(config, seed):
    data = load_dataset(dataset_dir(config, seed), seed)
    X = prepare(data.features, data.train).X
    tr, te = data.train, ~data.train
    static, limits = baseline_risks(data.z_day30, tr)
    metrics, calibration, calibration_summary, risks = [], [], [], {}
    for endpoint in ENDPOINTS:
        event, t = data.outcome(endpoint)
        cox, _ = fit_cox(X[tr], event[tr], t[tr], data.arrays[tr])
        rsf = fit_rsf(X[tr], event[tr], t[tr], seed)
        score = {"Cox": cox_risk(cox, X), "RSF": rsf_risk(rsf, X), **static}
        y_train = Surv.from_arrays(event[tr], t[tr])
        key = {"config": config, "endpoint": endpoint, "seed": seed}
        for model in MODELS:
            m = metrics_for(y_train, event[te], t[te], score[model][te])
            metrics += [{**key, "model": model, "metric": k, "value": v} for k, v in m.items()]
        curve_rsf = rsf.predict_survival_function(X[te].to_numpy(), return_array=True)
        predictions = {
            "Cox": 1 - cox.predict_survival_function(X[te], times=[HORIZON]).to_numpy()[0],
            "RSF": 1 - curve_rsf[:, np.searchsorted(rsf.unique_times_, HORIZON, "right") - 1]}
        del rsf, curve_rsf
        overall = observed_failure(event[te], t[te])
        for model, pred in predictions.items():
            d = deciles(pred, event[te], t[te])
            calibration += [{**key, "model": model, **r} for r in d.to_dict("records")]
            summary = {"Mean predicted risk by day 365 (%)": 100 * pred.mean(),
                       "Observed, Kaplan-Meier (%)": 100 * overall,
                       "Mean abs(predicted - observed) over deciles (points)":
                           100 * (d["predicted"] - d["observed"]).abs().mean(),
                       "Predicted risk, top minus bottom decile (points)":
                           100 * (d["predicted"].iloc[-1] - d["predicted"].iloc[0]),
                       "Observed risk, top minus bottom decile (points)":
                           100 * (d["observed"].iloc[-1] - d["observed"].iloc[0])}
            calibration_summary += [{**key, "model": model, "metric": k, "value": v}
                                    for k, v in summary.items()]
        if endpoint == "event_any":
            risks = score

    # Lead time, primary endpoint, at the monitor's TRAIN false-alarm rate.
    failed, t = data.outcome("event_any")
    failure_day = t + LANDMARK_DAY
    survivor = (data.labels["cause"] == "day_365").to_numpy()
    flag = {MONITOR: monitor_flag_days(load_later_readings(dataset_dir(config, seed)),
                                       data.labels, limits["Band percentile"])}
    train_far = (~np.isnan(flag[MONITOR]))[tr & survivor].mean()
    for model in LEAD_METHODS[1:]:
        if model.startswith("Band"):       # fixed rule: its false-alarm rate cannot be matched
            alarm = risks[model] > 0
        else:
            alarm = risks[model] > cutoff_for_far(risks[model][tr & survivor], train_far)
        flag[model] = np.where(alarm, LANDMARK_DAY, np.nan)
    lead = []
    for method in LEAD_METHODS:
        for part, mask in [("train", tr), ("test", te)]:
            s = alarm_summary(flag[method][mask], failure_day[mask], failed[mask], survivor[mask])
            lead += [{"config": config, "method": method, "part": part, "metric": k,
                      "seed": seed, "value": v} for k, v in s.items()]
    lead += [{"config": config, "method": "All test failures (reference)", "part": "test",
              "metric": "Lead time, median (days)", "seed": seed,
              "value": np.median(failure_day[te & failed] - LANDMARK_DAY)}]
    return metrics, calibration, calibration_summary, lead


def check_against_stage_b(metrics: pd.DataFrame) -> None:
    b = pd.read_csv(RESULTS / "stage_b_harrell_c_per_seed.csv")
    m = metrics[metrics["metric"] == "Harrell C"].merge(
        b, on=["config", "endpoint", "model", "seed"], suffixes=("", "_b"))
    if len(m) != 2 * 2 * len(MODELS) * len(SEEDS) or not np.allclose(m["value"], m["value_b"]):
        raise AssertionError("Stage C Harrell C does not reproduce Stage B")


# ---------------------------------------------------------------- tables and figures

def cell(values, digits=3):
    v = pd.Series(values, dtype=float).dropna()
    return "n/a" if v.empty else f"{v.mean():.{digits}f} +/- {v.std(ddof=1):.{digits}f}"


def wide_table(df, rows, column, order, digits) -> pd.DataFrame:
    out = []
    for key, g in df.groupby(rows, sort=False):
        key = key if isinstance(key, tuple) else (key,)
        row = dict(zip(rows, key))
        for name in order:
            d = digits(name) if callable(digits) else digits
            row[name] = cell(g.loc[g[column] == name, "value"], d)
        out.append(row)
    return pd.DataFrame(out).rename(columns={"config": "Config", "endpoint": "Endpoint",
                                             "model": "Model", "method": "Method",
                                             "metric": "Metric"}).replace(ENDPOINTS)


def figures(metrics, calibration, lead):
    import make_figures as style
    import matplotlib.pyplot as plt
    colour = {"Cox": style.BLUE, "RSF": style.ORANGE, "Continuous": style.AQUA,
              "Band percentile": "#6f6f6f", "Band fixed": "#bdbdbd"}
    base = f"Original-mix (primary) config, test arrays only (about 50 per seed), mean ± SD over seeds 1 to 5."

    def stats(df, **where):
        for k, v in where.items():
            df = df[df[k] == v]
        return df["value"].mean(), df["value"].std(ddof=1)

    m = metrics[metrics["config"] == PRIMARY]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True, layout="constrained")
    for ax, (endpoint, name) in zip(axes, ENDPOINTS.items()):
        for i, model in enumerate(MODELS):
            vals = [stats(m, endpoint=endpoint, model=model, metric=f"AUC at {d} d")
                    for d in HEADLINE_TIMES]
            x = np.arange(len(HEADLINE_TIMES)) + (i - 2) * 0.16
            ax.errorbar(x, [v[0] for v in vals], yerr=[v[1] for v in vals], fmt="o", ms=7,
                        color=colour[model], capsize=3, label=model)
        ax.axhline(0.5, color=style.INK, lw=1, ls="--")
        ax.set_xticks(range(len(HEADLINE_TIMES)), [str(d) for d in HEADLINE_TIMES])
        ax.set(title=name.capitalize(), xlabel="Days after the day-30 landmark")
    axes[0].set_ylabel("Time-dependent AUC (unitless, 0.5 = chance)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=5)

    def auc(endpoint, model):
        v = [stats(m, endpoint=endpoint, model=model, metric=f"AUC at {d} d")[0] for d in HEADLINE_TIMES]
        return f"{min(v):.3f} to {max(v):.3f}"
    save_figure(fig, "fig_time_dependent_auc",
                f"**Day-30 impedance ranks channels barely better than chance at every horizon: "
                f"Cox AUC is {auc('event_any', 'Cox')} for any failure and {auc('event_slow', 'Cox')} "
                f"for slow failure.** Points, not bars, because the axis does not start at zero. "
                f"Dashed line: chance. {base} Any failure is the primary endpoint and slow failure "
                f"the secondary one. Horizons are 90, 180 and 334 days after day 30 (implant days "
                f"120, 210 and 364).")

    c = calibration[calibration["config"] == PRIMARY]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), layout="constrained")
    for ax, (endpoint, name) in zip(axes, ENDPOINTS.items()):
        values = []
        for model, marker in [("Cox", "o"), ("RSF", "s")]:
            g = (c[(c["endpoint"] == endpoint) & (c["model"] == model)]
                 .groupby("decile")[["predicted", "observed"]])
            mean, sd = 100 * g.mean(), 100 * g.std(ddof=1)
            ax.errorbar(mean["predicted"], mean["observed"], yerr=sd["observed"], fmt=marker + "-",
                        lw=1.2, ms=6, color=colour[model], capsize=2, label=model)
            values += [*mean["predicted"], *(mean["observed"] - sd["observed"]),
                       *(mean["observed"] + sd["observed"])]
        lo, hi = min(values) - 3, max(values) + 3
        ax.plot([lo, hi], [lo, hi], color=style.INK, lw=1, ls="--", label="Perfect calibration")
        ax.set(xlim=(lo, hi), ylim=(lo, hi), title=name.capitalize(),
               xlabel="Predicted risk of failure by day 365 (%)")
    axes[0].set_ylabel("Observed, Kaplan-Meier (%)")
    axes[0].legend(loc="upper left")
    save_figure(fig, "fig_calibration",
                f"**Average predicted risk is close to the observed value, but predictions separate "
                f"channels only weakly, and RSF's spread between deciles is much wider than the "
                f"observed spread (overconfident).** Each point is one decile of predicted risk; error bars are "
                f"the SD of observed risk over seeds. {base} For slow failure, both axes are the "
                f"cause-specific (net) risk with abrupt failures censored, not the share of channels "
                f"that actually fail this way. The static baselines give no probability, so they are "
                f"excluded.")

    d = lead[(lead["config"] == PRIMARY) & (lead["part"] == "test")]
    shape = {MONITOR: ("D", style.INK), "Cox": ("o", colour["Cox"]), "RSF": ("s", colour["RSF"]),
             "Continuous": ("^", colour["Continuous"]),
             "Band percentile": ("v", colour["Band percentile"]),
             "Band fixed": ("P", colour["Band fixed"])}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    top = 0
    for method, (marker, col) in shape.items():
        far = stats(d, method=method, metric="FAR (%)")
        sens = stats(d, method=method, metric="Sensitivity (%)")
        left.errorbar(far[0], sens[0], xerr=far[1], yerr=sens[1], fmt=marker, ms=8, color=col,
                      capsize=2, label=method)
        top = max(top, far[0] + far[1], sens[0] + sens[1])
        mean, sd = stats(d, method=method, metric="Lead time, median (days)")
        right.barh(method, mean, xerr=sd, color=col, height=0.6, capsize=3)
    left.plot([0, top + 3], [0, top + 3], color=style.INK, lw=1, ls="--", label="Random flags at day 30")
    left.set(xlim=(0, top + 3), ylim=(0, top + 3), xlabel="False-alarm rate among day-365 survivors (%)",
             ylabel="Sensitivity: failures flagged beforehand (%)")
    left.legend(loc="upper left", fontsize=9)
    ref = stats(d, method="All test failures (reference)", metric="Lead time, median (days)")[0]
    right.axvline(ref, color=style.INK, ls="--", lw=1)
    right.invert_yaxis()
    right.set(xlabel="Median lead time among caught failures (days)")

    def v(method, metric):
        return stats(d, method=method, metric=metric)[0]
    save_figure(fig, "fig_lead_time_sensitivity",
                f"**Day-30 scores catch only slightly more failures than random day-30 flags would "
                f"(sensitivity minus FAR: Cox {v('Cox', 'Sensitivity - FAR (points)'):+.1f} points, RSF "
                f"{v('RSF', 'Sensitivity - FAR (points)'):+.1f}), and the continuous monitor catches "
                f"only {v(MONITOR, 'Sensitivity (%)'):.1f}% of failures at a "
                f"{v(MONITOR, 'FAR (%)'):.1f}% false-alarm rate.** The dashed diagonal applies only to "
                f"flags issued at day 30. It is NOT a chance level for the monitor: survivors are read "
                f"all year and failing channels only until they fail, so survivors get more chances to "
                f"be flagged. RSF's rate was matched on train data but is "
                f"{v('RSF', 'FAR (%)'):.1f}% on test, so its sensitivity is not comparable at equal "
                f"FAR. {base} Any-failure endpoint. "
                f"Cox, RSF and the continuous baseline use cut-offs matched to the monitor's "
                f"false-alarm rate on train arrays. The two static bands use their own fixed rule, so "
                f"their false-alarm rates are not matched. Right: the dashed line is the median time "
                f"from day 30 to failure over all test failures ({ref:.0f} days).")


def main() -> None:
    verify_frozen()
    start = time.perf_counter()
    collected = [[], [], [], []]
    for config in (PRIMARY, SENSITIVITY):
        for seed in SEEDS:
            t0 = time.perf_counter()
            for store, rows in zip(collected, run(config, seed)):
                store += rows
            print(f"{config} seed {seed}: {time.perf_counter() - t0:.0f} s", flush=True)
    metrics, calibration, cal_summary, lead = map(pd.DataFrame, collected)
    check_against_stage_b(metrics)
    print("Harrell C reproduces Stage B exactly (within floating-point tolerance)")

    save_tables("stage_c_discrimination", metrics, ["config", "endpoint", "model", "metric"])
    calibration.to_csv(RESULTS / "stage_c_calibration_deciles_per_seed.csv", index=False)
    (calibration.groupby(["config", "endpoint", "model", "decile"], sort=False)
     [["predicted", "observed", "n"]].agg(["mean", "std"])
     .to_csv(RESULTS / "stage_c_calibration_deciles_summary.csv"))
    save_tables("stage_c_calibration", cal_summary, ["config", "endpoint", "model", "metric"])
    save_tables("stage_c_lead_time", lead, ["config", "method", "part", "metric"])

    names = ["Harrell C", "Uno C", *[f"AUC at {d} d" for d in HEADLINE_TIMES]]
    main_table = wide_table(metrics, ["config", "endpoint", "model"], "metric", names, 3)
    cal_names = list(dict.fromkeys(cal_summary["metric"]))
    cal_table = wide_table(cal_summary, ["config", "endpoint", "model"], "metric", cal_names, 1)
    lead_names = ["FAR (%)", "Sensitivity (%)", "Sensitivity - FAR (points)",
                  "Lead time, 25th percentile (days)", "Lead time, median (days)",
                  "Lead time, 75th percentile (days)", "Caught failures (n)"]
    test = lead[(lead["part"] == "test") & lead["method"].isin(LEAD_METHODS)]
    lead_table = wide_table(test, ["config", "method"], "metric", lead_names,
                            lambda n: 0 if "days" in n or "(n)" in n else 1)
    far = lead[(lead["metric"] == "FAR (%)") & (lead["method"] == MONITOR)]
    far_table = wide_table(far, ["config"], "part", ["train", "test"], 1)
    reference = wide_table(lead[lead["method"] == "All test failures (reference)"],
                           ["config"], "metric", ["Lead time, median (days)"], 0)
    figures(metrics, calibration, lead)

    body = "\n".join([
        "## Stage C: metrics on test arrays", "",
        f"**Primary config: {PRIMARY}. Sensitivity config: {SENSITIVITY}.** Seeds {SEEDS}, "
        "mean +/- SD. **Any failure is the headline endpoint.** The secondary endpoint models the "
        "cause-specific hazard of slow failure; abrupt failures are competing events and are "
        "censored. Harrell C was checked against Stage B and matches.", "",
        "### Discrimination", "",
        f"Uno C is truncated at {TAU} days, with censoring weights from train arrays. AUC is "
        "cumulative/dynamic, at days after the day-30 landmark. **The requested 365 days after "
        f"the landmark is past the end of follow-up ({HORIZON} days), so 334 is used.** The "
        "original plan's 60 and 152 days (implant days 90 and 182) are in the CSV files. For the "
        "AUC only, failures after day 334 count as still working at day 334. The weights assume "
        "censoring unrelated to risk; for the secondary endpoint this includes abrupt failures.",
        "", to_markdown(main_table), "",
        "**RSF's edge over the continuous threshold on any failure (primary config) is "
        "statistically clear but practically negligible** (Harrell C about +0.011, with RSF only "
        "about 0.51).", "",
        "### Calibration at day 365 (Cox and RSF only)", "",
        "The static baselines give no probability, so they are excluded.", "",
        to_markdown(cal_table), "",
        "### Lead time at matched false-alarm rate (any failure)", "",
        "**Continuous monitor:** reads every reading after day 30 and flags at the second "
        "consecutive reading outside the train percentile band. A flag on or after the failure "
        "day is a miss. **FAR** is the share of channels still working after day 365 that get "
        "flagged by day 365. Cox, RSF and the continuous baseline flag at day 30, with a cut-off "
        "set on train survivors to match the monitor's train FAR. The two static bands use their "
        "own rule (outside the band), so **their FAR is not matched**.", "",
        "Monitor FAR (%):", "", to_markdown(far_table), "", "Results on test arrays:", "",
        to_markdown(lead_table), "",
        "**How to read lead time:** for flags issued at day 30, random flagging would give "
        "sensitivity equal to FAR, and a lead time close to the usual time to failure after day "
        "30 (below). So a long lead time is useful only if sensitivity is well above FAR. The "
        "models' median lead times match that reference.", "",
        "**Sensitivity minus FAR is not a chance comparison for the monitor.** Survivors are "
        "read all year, but failing channels only until they fail, so survivors get more "
        "chances to be flagged. Its low sensitivity at this FAR is still a real result for this "
        "rule.", "",
        "**RSF's false-alarm rate did not transfer.** Its cut-off was matched on train "
        "survivors, as planned, but the test FAR is about twice the monitor's (see the table). "
        "A likely cause, not tested, is that a forest scores the rows it was trained on "
        "differently from new rows. The cut-off was not changed after seeing test results. "
        "Compare RSF by sensitivity minus FAR, not by sensitivity.", "",
        to_markdown(reference), ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_C", body, "Modelling results")
    print(body)
    print(f"Stage C total: {(time.perf_counter() - start) / 60:.1f} min")


if __name__ == "__main__":
    main()
