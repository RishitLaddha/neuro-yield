"""Stage A: landmark set, features, survival curves.

    .venv-model/bin/python run_stage_a.py

Reads only data/seed_{s}/ (written by run_step0.py). Feature tables are saved to
data/seed_{s}/features/W30.parquet.
"""
import time

import numpy as np
import pandas as pd
from sksurv.nonparametric import cumulative_incidence_competing_risks, kaplan_meier_estimator

from model.features import (KEYS, RAW_FEATURES, early_matrix, extract_features,
                            impute_failed, load_early_readings)
from model.labels import END_DAY, FAILURES, LANDMARK_DAY, landmark_labels, load_mechanisms
from model.paths import PRIMARY, SENSITIVITY, dataset_dir, feature_cache, measurements_path, truth_dir
from model.report import RESULTS, save_figure, save_tables, to_markdown, upsert_section
from model.split import train_mask
from sim.config import Config

WINDOW = 30
N_JOBS = 4
MECHANISMS = ["encapsulation", "insulation_leak", "neural_loss"]
FEATURE_LABEL = {"Z0_hat": "Z0_hat (kOhm)", "A_hat": "A_hat (kOhm)",
                 "tau_hat": "tau_hat (days)", "dZdt_early": "dZdt_early (kOhm/day)"}
GRID = np.arange(LANDMARK_DAY, END_DAY + 1)


def fmt(mean, sd, digits):
    return f"{mean:,.{digits}f} +/- {sd:,.{digits}f}"


def long(seed, values: dict) -> list[dict]:
    return [{"quantity": k, "seed": seed, "value": float(v)} for k, v in values.items()]


def on_grid(times, values, start):
    """Right-continuous step function (times in days since day 30) on implant days 30..365."""
    idx = np.searchsorted(times + LANDMARK_DAY, GRID, side="right") - 1
    return np.where(idx >= 0, values[np.maximum(idx, 0)], start)


def curves(labels: pd.DataFrame) -> dict:
    t, s = kaplan_meier_estimator(labels["event_any"].to_numpy(), labels["time"].to_numpy())
    out = {"survival": on_grid(t, s, 1.0)}
    code = np.zeros(len(labels), dtype=int)
    for i, cause in enumerate(FAILURES, start=1):
        code[(labels["cause"] == cause).to_numpy()] = i
    t, cif = cumulative_incidence_competing_risks(code, labels["time"].to_numpy())
    for i, cause in enumerate(FAILURES, start=1):
        out[cause] = on_grid(t, cif[i], 0.0)
    return out


def draw_survival(all_curves: list[dict], n: list[int]) -> None:
    """Figure for the PRIMARY config."""
    import make_figures as style  # reuse the project's figure style and colours
    import matplotlib.pyplot as plt

    stack = {k: np.array([c[k] for c in all_curves]) for k in all_curves[0]}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")

    def draw(ax, key, colour):
        mean, sd = stack[key].mean(axis=0), stack[key].std(axis=0, ddof=1)
        ax.fill_between(GRID, mean - sd, mean + sd, color=colour, alpha=0.15, lw=0, step="post")
        ax.step(GRID, mean, where="post", color=colour, lw=1.2, ls=(0, (4, 2)))
        ax.step(GRID, stack[key][0], where="post", color=colour, lw=2)

    draw(left, "survival", style.INK)
    left.set(title="Kaplan-Meier, any failure", ylim=(0, 1.02),
             ylabel="Probability of still working (0 to 1)")
    names = {"abrupt_array": "Abrupt array failure", "slow": "Slow failure",
             "abrupt_channel": "Broken wire"}
    colours = {"abrupt_array": style.ORANGE, "slow": style.BLUE, "abrupt_channel": style.AQUA}
    for cause, name in names.items():
        draw(right, cause, colours[cause])
        right.plot([], [], color=colours[cause], lw=2, label=name)
    ends = {c: stack[c][0, -1] for c in names}
    for cause, name in names.items():
        right.annotate(name, (GRID[-1], ends[cause]), xytext=(6, 0),
                       textcoords="offset points", va="center", fontsize=10, color=style.INK)
    right.set(title="Cumulative incidence by failure type (Aalen-Johansen)",
              ylim=(0, None), ylabel="Probability of failing this way (0 to 1)")
    right.legend(loc="upper left")
    for ax in (left, right):
        ax.set(xlabel="Days since implant", xlim=(LANDMARK_DAY, END_DAY))
        ax.set_xticks([30, 90, 182, 273, 365])
    for kw, label in [(dict(lw=2), "Seed 1"), (dict(lw=1.2, ls=(0, (4, 2))), "5-seed mean")]:
        left.plot([], [], color=style.INK, label=label, **kw)
    left.fill_between([], [], [], color=style.INK, alpha=0.15, lw=0, label="5-seed mean ± SD")
    left.legend(loc="lower left")

    def at_end(key):
        return fmt(100 * stack[key][:, -1].mean(), 100 * stack[key][:, -1].std(ddof=1), 1) + "%"
    caption = (
        f"**Most channels that work at day 30 fail within the first year, and abrupt array "
        f"failures, which impedance cannot predict by design, are the largest cause.** Left: "
        f"Kaplan-Meier estimate for the primary endpoint (any failure). Survival at day 365 "
        f"is {at_end('survival')}. Right: Aalen-Johansen cumulative incidence by failure type. "
        f"At day 365: abrupt array {at_end('abrupt_array')}, slow {at_end('slow')}, broken "
        f"wire {at_end('abrupt_channel')}. Solid lines are seed 1. Dashed lines and bands are "
        f"the mean +/- SD over seeds 1 to 5. n = "
        f"{fmt(np.mean(n), np.std(n, ddof=1), 0)} channels per seed ({n[0]:,} in seed 1), "
        f"original-mix (primary) config, all landmark channels (end_day > 30), not only test arrays. "
        f"Follow-up ends at day 365. "
        f"Steps are large because each abrupt array failure removes up to 96 channels on one "
        f"day. The bands show variation between simulated datasets, not a confidence interval.")
    save_figure(fig, "fig_km_cumulative_incidence", caption)


def collect(config: str, seeds):
    counts, by_mechanism, all_curves, sizes = [], [], [], []
    for seed in seeds:
        data = dataset_dir(config, seed)
        labels = landmark_labels(truth_dir(data))
        start = time.perf_counter()
        features = extract_features(measurements_path(data), labels[KEYS],
                                    WINDOW, N_JOBS)
        seconds = time.perf_counter() - start
        # Goodness of each fit on its own readings (noisy Z_meas, days 0 to 30).
        _, z = early_matrix(load_early_readings(measurements_path(data), WINDOW),
                            labels[KEYS], WINDOW)
        total_ss = ((z - z.mean(axis=1, keepdims=True)) ** 2).sum(axis=1)
        r2 = pd.Series(1 - features["rmse"].to_numpy() ** 2 * z.shape[1] / total_ss)
        quality = {f"Fit {name}, {label}": series.quantile(q)
                   for name, series in [("R^2", r2), ("rmse (kOhm)", features["rmse"])]
                   for label, q in [("25th percentile", .25), ("median", .5),
                                    ("75th percentile", .75)]}
        print(f"{config} seed {seed}: features for {len(labels):,} channels in {seconds:.1f} s "
              f"({N_JOBS} jobs)", flush=True)
        if seed == seeds[0]:
            print(f"  -> estimated total for {len(seeds)} seeds: "
                  f"{seconds * len(seeds):.0f} s", flush=True)
        cache = feature_cache(data, WINDOW)
        cache.parent.mkdir(exist_ok=True)
        features.to_parquet(cache, index=False)

        arrays = labels["array_id"].to_numpy()
        train = train_mask(arrays, seed)
        impute_failed(features, train)  # raises if any feature would still be missing
        cause = labels["cause"].value_counts()
        a_limit = features["A_hat"].abs().quantile(0.999)
        values = {
            "Landmark channels (n)": len(labels),
            "Landmark arrays (n)": len(set(arrays)),
            "Train arrays (n)": len(set(arrays[train])),
            "Test arrays (n)": len(set(arrays[~train])),
            "Train channels (n)": train.sum(),
            "Test channels (n)": (~train).sum(),
            "Primary events: any failure (n)": labels["event_any"].sum(),
            "Primary events on test arrays (n)": labels.loc[~train, "event_any"].sum(),
            "Secondary events: slow failure (n)": labels["event_slow"].sum(),
            "Secondary events on test arrays (n)": labels.loc[~train, "event_slow"].sum(),
            **{f"Failed: {c} (n)": cause.get(c, 0) for c in FAILURES},
            **{f"Censored: {c} (n)": cause.get(c, 0)
               for c in ["day_365", "end_of_followup", "array_retired"]},
            "Fit failure rate (%)": 100 * features["fit_failed"].mean(),
            "tau_at_bound rate (%)": 100 * features["tau_at_bound"].mean(),
            "tau_at_bound, lower bound (%)":
                100 * (features["tau_at_bound"] & (features["tau_hat"] < 10)).mean(),
            "tau_at_bound, upper bound (%)":
                100 * (features["tau_at_bound"] & (features["tau_hat"] > 10)).mean(),
            **quality,
            "99.9th percentile of |A_hat| (kOhm)": a_limit,
            "Channels with A_hat < 0 (%)": 100 * (features["A_hat"] < 0).mean(),
            "Feature extraction time (s)": seconds,
        }
        counts += long(seed, values)

        # Diagnostic only: mechanism is joined here, after features are saved.
        diag = features.merge(load_mechanisms(truth_dir(data)), on=KEYS, validate="one_to_one")
        quantiles = diag.groupby("mechanism")[RAW_FEATURES].quantile([0.25, 0.5, 0.75])
        for (mech, q), row in quantiles.iterrows():
            by_mechanism += [{"feature": f, "mechanism": mech, "quantile": q, "seed": seed,
                              "value": row[f]} for f in RAW_FEATURES]
        all_curves.append(curves(labels))
        sizes.append(len(labels))

    return pd.DataFrame(counts), pd.DataFrame(by_mechanism), all_curves, sizes


def digits(q):
    return 0 if "(n)" in q else 3 if "R^2" in q else 1 if "kOhm" in q or "(s)" in q else 3


def counts_table(per_seed, overall, config, seeds) -> pd.DataFrame:
    wide = per_seed[per_seed["config"] == config].pivot(
        index="quantity", columns="seed", values="value")
    return pd.DataFrame([
        {"Quantity": r.quantity,
         **{f"seed {s}": f"{wide.loc[r.quantity, s]:,.{digits(r.quantity)}f}" for s in seeds},
         "mean +/- SD": fmt(r.mean, r.sd, digits(r.quantity))}
        for r in overall[overall["config"] == config].itertuples()])


def main() -> None:
    seeds = Config.load("config_original_mix.json").eval_seeds
    results = {config: collect(config, seeds) for config in (PRIMARY, SENSITIVITY)}
    per_seed = pd.concat([r[0].assign(config=c) for c, r in results.items()])
    overall = save_tables("stage_a_counts", per_seed, ["config", "quantity"])
    _, by_mechanism, all_curves, sizes = results[PRIMARY]

    mech_summary = save_tables("stage_a_features_by_mechanism", by_mechanism,
                               ["feature", "mechanism", "quantile"]
                               ).set_index(["feature", "mechanism", "quantile"])
    mech_table = pd.DataFrame([
        {"Feature": FEATURE_LABEL[f], "True mechanism": m,
         **{name: fmt(*mech_summary.loc[(f, m, q), ["mean", "sd"]], 2)
            for name, q in [("25th percentile", 0.25), ("Median", 0.5),
                            ("75th percentile", 0.75)]}}
        for f in RAW_FEATURES for m in MECHANISMS])

    curve_rows = [{"curve": k, "implant_day": d, "seed": s, "value": v}
                  for s, c in zip(seeds, all_curves) for k, vals in c.items()
                  for d, v in zip(GRID, vals)]
    save_tables("stage_a_curves", pd.DataFrame(curve_rows), ["curve", "implant_day"])
    draw_survival(all_curves, sizes)

    body = "\n".join([
        "## Stage A: landmark set, features, survival curves", "",
        f"**Primary config: {PRIMARY}.** Sensitivity config: {SENSITIVITY}. Seeds {seeds}, "
        f"features from day <= {WINDOW}. Landmark set: `end_day` > 30. Follow-up is censored "
        "at day 365. SD is across seeds.", "",
        "**Endpoints.** The headline endpoint is **any failure** (primary). The secondary "
        "endpoint models the cause-specific hazard of slow failure; abrupt failures are "
        "competing events and are censored.", "",
        f"### Counts, fit quality and time, {PRIMARY}", "",
        to_markdown(counts_table(per_seed, overall, PRIMARY, seeds)), "",
        "**Reading the fit R^2.** R^2 and rmse are worked out per channel on its noisy "
        "readings (Z_meas, days 0 to 30). R^2 compares the residual with the spread of "
        "that channel's own readings. The median is moderately high (see the table) "
        "because the early rise is large relative to the noise: the median A_hat, about "
        "400 kOhm, is about 6 times the median rmse. It does not show that Z0, A and tau are each recovered accurately, and "
        "it says nothing about predicting failure. With tau near 3 days and a reading "
        "every 3 days, most of the rise falls between the first two or three readings.", "",
        f"### Counts and fit quality, {SENSITIVITY} (sensitivity)", "",
        to_markdown(counts_table(per_seed, overall, SENSITIVITY, seeds)), "",
        "`tau_at_bound` means tau_hat is within 1% of a bound (1 or 365 days). Most such "
        "fits are at the 1-day bound: tau cannot be pinned down when the rise is nearly "
        "complete by the second reading.", "",
        "### Features by true mechanism (diagnostic only)", "",
        "The quartiles are worked out per seed, then averaged. The true mechanism is used "
        "only in this table. No model sees it.", "", to_markdown(mech_table), ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_A", body, "Modelling results")
    print("\n" + body)


if __name__ == "__main__":
    main()
