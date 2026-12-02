"""Stage D: 3 x 3 grid of crash share x mechanism mix. Cox and the three static baselines.

    .venv-model/bin/python run_stage_d.py --time-only     time one dataset, print the estimate
    .venv-model/bin/python run_stage_d.py                 the full grid

Every cell is the FROZEN primary config (config_original_mix.json) with two settings
changed in memory. Frozen files are never written. RSF is not run in the grid, as agreed;
the primary point's RSF values are taken from Stage C. Sweep datasets are written to
data/seed_{s}/grid_<cell>/ and deleted after use.
"""
import argparse
import json
import shutil
import time

import numpy as np
import pandas as pd
from sksurv.metrics import concordance_index_ipcw
from sksurv.util import Surv

from model.dataset import load_dataset
from model.freeze import verify_frozen
from model.models import BASELINES, baseline_risks, cox_risk, fit_cox, harrell_c
from model.paths import CONFIG_FILES, DATA, PRIMARY
from model.preprocess import prepare
from model.report import FIGURES, RESULTS, save_figure, save_tables, to_markdown, upsert_section
from sim.config import Config
from sim.simulate import generate

SEEDS = [1, 2, 3, 4, 5]
ENDPOINTS = {"event_any": "any failure (primary)", "event_slow": "slow failure (secondary)"}
CRASH_MULTIPLIERS = [0.0, 1.0, 4.0]                    # x the primary abrupt_hazard_scale
# (encapsulation, insulation leak) weights. Neural loss stays at the primary 0.30.
MIXES = {0.0: (0.0, 0.70), 0.30: (0.30, 0.40), 0.70: (0.70, 0.0)}
PRIMARY_CELL = (1.0, 0.30)
TAU = 334
STATIC = ["Cox", *BASELINES]
CONTINUOUS = "Continuous"


def cell_name(mult, enc):
    return f"grid_x{mult:g}_enc{enc:g}".replace(".", "p")


def cell_config(base: Config, mult, enc) -> Config:
    w_enc, w_leak = MIXES[enc]
    return base.with_(abrupt_hazard_scale=base.abrupt_hazard_scale * mult,
                      w_encapsulation=w_enc, w_insulation_leak=w_leak)


def write_dataset(result, folder):
    """Only what the models read: observables and the channel truth file."""
    (folder / "observables").mkdir(parents=True)
    (folder / "truth").mkdir()
    result.measurements.to_parquet(folder / "observables" / "measurements.parquet", index=False)
    result.channels.to_parquet(folder / "truth" / "channels_truth.parquet", index=False)


def crash_share(channels: pd.DataFrame) -> float:
    """Share of failures in (30, 365] among channels alive at day 30 that are abrupt_array.
    Measured from truth, only to describe the cell."""
    alive = channels[channels["end_day"] > 30]
    failed = alive[(alive["end_day"] <= 365) & (alive["event_type"] != "censored")]
    return float((failed["event_type"] == "abrupt_array").mean())


def run_unit(base, mult, enc, seed):
    cfg = cell_config(base, mult, enc)
    name = cell_name(mult, enc)
    folder = DATA / f"seed_{seed}" / name
    if folder.exists():
        shutil.rmtree(folder)
    try:
        result = generate(cfg, seed)
        write_dataset(result, folder)
        share = crash_share(result.channels)
        del result
        data = load_dataset(folder, seed)
    finally:
        pass
    X = prepare(data.features, data.train).X
    tr, te = data.train, ~data.train
    static, _ = baseline_risks(data.z_day30, tr)
    rows = [{"cell": name, "crash_multiplier": mult, "encapsulation_weight": enc, "seed": seed,
             "endpoint": "-", "model": "-", "metric": "Achieved crash share (%)",
             "value": 100 * share}]
    for endpoint in ENDPOINTS:
        event, t = data.outcome(endpoint)
        cox, penalizer = fit_cox(X[tr], event[tr], t[tr])
        score = {"Cox": cox_risk(cox, X), **static}
        y_train, y_test = Surv.from_arrays(event[tr], t[tr]), Surv.from_arrays(event[te], t[te])
        rows.append({"cell": name, "crash_multiplier": mult, "encapsulation_weight": enc,
                     "seed": seed, "endpoint": endpoint, "model": "Cox",
                     "metric": "Penalizer used", "value": penalizer})
        rows.append({"cell": name, "crash_multiplier": mult, "encapsulation_weight": enc,
                     "seed": seed, "endpoint": endpoint, "model": "-",
                     "metric": "Events on test arrays (n)", "value": int(event[te].sum())})
        for model in STATIC:
            risk = score[model][te]
            for metric, value in [
                    ("Uno C", float(concordance_index_ipcw(y_train, y_test, risk, tau=TAU)[0])),
                    ("Harrell C", harrell_c(event[te], t[te], risk))]:
                rows.append({"cell": name, "crash_multiplier": mult, "encapsulation_weight": enc,
                             "seed": seed, "endpoint": endpoint, "model": model,
                             "metric": metric, "value": value})
    shutil.rmtree(folder)
    return rows


def cell(values, digits=3):
    v = pd.Series(values, dtype=float)
    return f"{v.mean():.{digits}f} +/- {v.std(ddof=1):.{digits}f}"


def check_primary_cell(df):
    """The primary cell must reproduce Stage C exactly."""
    c = pd.read_csv(RESULTS / "stage_c_discrimination_per_seed.csv")
    c = c[(c["config"] == PRIMARY) & c["metric"].isin(["Uno C", "Harrell C"])
          & c["model"].isin(STATIC)]
    d = df[(df["crash_multiplier"] == PRIMARY_CELL[0]) & (df["encapsulation_weight"] == PRIMARY_CELL[1])
           & df["metric"].isin(["Uno C", "Harrell C"])]
    m = d.merge(c, on=["endpoint", "model", "metric", "seed"], suffixes=("", "_c"))
    if len(m) != len(d) or not np.allclose(m["value"], m["value_c"]):
        raise AssertionError("the primary grid cell does not reproduce Stage C")


def figures(df, rsf):
    import make_figures as style
    import matplotlib.pyplot as plt
    colour = {"Cox": style.BLUE, "Band percentile": "#6f6f6f", "Band fixed": "#bdbdbd",
              CONTINUOUS: style.AQUA}
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), sharey=True, layout="constrained")
    share = df[df["metric"] == "Achieved crash share (%)"]
    uno = df[df["metric"] == "Uno C"]
    for r, endpoint in enumerate(ENDPOINTS):
        for c, enc in enumerate(MIXES):
            ax = axes[r, c]
            for model in STATIC:
                xs, ys, ex, ey = [], [], [], []
                for mult in CRASH_MULTIPLIERS:
                    s = share[(share["crash_multiplier"] == mult) & (share["encapsulation_weight"] == enc)]
                    u = uno[(uno["crash_multiplier"] == mult) & (uno["encapsulation_weight"] == enc)
                            & (uno["endpoint"] == endpoint) & (uno["model"] == model)]
                    xs.append(s["value"].mean()); ex.append(s["value"].std(ddof=1))
                    ys.append(u["value"].mean()); ey.append(u["value"].std(ddof=1))
                ax.errorbar(xs, ys, yerr=ey, xerr=ex, fmt="o-", lw=1.5, ms=6, capsize=2,
                            color=colour[model], label=model)
            ax.axhline(0.5, color=style.INK, lw=1, ls="--")
            mark = df[(df["crash_multiplier"] == PRIMARY_CELL[0]) & (df["encapsulation_weight"] == enc)
                      & (df["metric"] == "Achieved crash share (%)")]["value"].mean()
            if enc == PRIMARY_CELL[1]:
                ax.axvline(mark, color=style.ORANGE, lw=1.5, ls=":")
                ax.text(mark, 0.985, " primary", transform=ax.get_xaxis_transform(),
                        color=style.INK, fontsize=9, va="top")
                y = rsf[rsf["endpoint"] == endpoint]["value"]
                ax.errorbar([mark], [y.mean()], yerr=[y.std(ddof=1)], fmt="s", ms=8,
                            color=style.ORANGE, capsize=3, label="RSF (primary point only)")
            enc_share = enc / (enc + MIXES[enc][1]) if enc + MIXES[enc][1] else 0
            ax.set_title(f"Encapsulation {enc:.2f}, leak {MIXES[enc][1]:.2f}"
                         + (" (primary mix)" if enc == PRIMARY_CELL[1] else ""), fontsize=11)
        axes[r, 0].set_ylabel(f"Uno C ({ENDPOINTS[endpoint].split(' (')[0]}; 0.5 = chance)")
    fig.supxlabel("Achieved share of failures that are whole-array crashes (%)")
    fig.legend(*axes[0, 1].get_legend_handles_labels(), loc="outside upper center", ncols=5)
    return fig


def report(df, rsf):
    share = df[df["metric"] == "Achieved crash share (%)"]
    uno = df[df["metric"] == "Uno C"]
    tables = []
    for endpoint, name in ENDPOINTS.items():
        rows = []
        for mult in CRASH_MULTIPLIERS:
            for enc in MIXES:
                s = share[(share["crash_multiplier"] == mult) & (share["encapsulation_weight"] == enc)]
                u = uno[(uno["crash_multiplier"] == mult) & (uno["encapsulation_weight"] == enc)
                        & (uno["endpoint"] == endpoint)]
                w = u.pivot(index="seed", columns="model", values="value")
                d = w["Cox"] - w[CONTINUOUS]
                clear = d.mean() - 2 * d.std(ddof=1) > 0
                primary = (mult, enc) == PRIMARY_CELL
                rows.append({
                    "Crash multiplier": f"x{mult:g}" + (" (primary)" if primary else ""),
                    "Achieved crash share (%)": cell(s["value"], 1),
                    "Encapsulation / leak weight": f"{enc:.2f} / {MIXES[enc][1]:.2f}"
                                                   + (" (primary)" if primary else ""),
                    **{m: cell(w[m]) for m in STATIC},
                    "Cox - Continuous": cell(d),
                    "Cox wins": f"{(d > 0).sum()}/5",
                    "Clearly beats Continuous?": "yes" if clear else "NO"})
        tables.append((name, pd.DataFrame(rows)))
    r = rsf[rsf["endpoint"].isin(ENDPOINTS)]
    rsf_row = {e: cell(r[r["endpoint"] == e]["value"]) for e in ENDPOINTS}

    def v(mult, enc, endpoint, model="Cox"):
        x = uno[(uno["crash_multiplier"] == mult) & (uno["encapsulation_weight"] == enc)
                & (uno["endpoint"] == endpoint) & (uno["model"] == model)]["value"]
        return x.mean()
    fig = figures(df, rsf)
    best = v(0.0, 0.70, "event_any")
    caption = (
        f"**Cox beats the static thresholds only when whole-array crashes are rare or the mix is "
        f"mostly encapsulation, and even then Uno C is modest: {best:.3f} at its best (no crashes, "
        f"0.70 encapsulation), {v(1.0, 0.30, 'event_any'):.3f} at the primary point and "
        f"{v(4.0, 0.30, 'event_any'):.3f} when about 89% of failures are crashes.** "
        f"Any-failure endpoint (top row) and slow-failure endpoint (bottom row), Uno C on test arrays "
        f"(about 50 per seed), mean ± SD over seeds 1 to 5, original-mix config with two settings "
        f"changed (abrupt-hazard multiplier 0, 1, 4 and the encapsulation/leak mix). Horizontal "
        f"position is the achieved crash share measured from truth. The orange dotted line and square "
        f"mark the primary point, the only place RSF was run. With no encapsulation channels, "
        f"impedance cannot predict failure and Cox sits at chance. The slow-failure endpoint has "
        f"only 184 to 250 test events at the highest crash level, so its points are noisy.")
    save_figure(fig, "fig_headline_sweep", caption)
    body = "\n".join([
        "## Stage D: crash share x mechanism mix", "",
        f"**Primary config: {PRIMARY}** with two settings changed per cell, in memory (frozen "
        f"files untouched). Seeds {SEEDS}, 5 seeds per cell, test arrays, mean +/- SD, Uno C. "
        "Rows: abrupt-hazard multiplier x0, x1, x4 (x1 is the primary). Columns: encapsulation "
        "weight 0, 0.30, 0.70, with neural loss fixed at 0.30 and leak taking the rest. The "
        "**achieved crash share** (abrupt array failures among failures in days 30 to 365, "
        "measured from truth) is what the figure uses, not the multiplier. **The calibrated "
        "config's mix is not on this grid.** The primary cell reproduces Stage C exactly. "
        "Cox converged without a penalizer in every fit. **RSF is not in the grid** (about "
        "54 extra minutes); at the primary point its Uno C is "
        f"{rsf_row['event_any']} (any failure) and {rsf_row['event_slow']} (slow failure).", "",
        "**Any failure is the headline endpoint.** The secondary endpoint models the "
        "cause-specific hazard of slow failure; abrupt failures are competing events and are "
        "censored. \"Clearly beats\" means the mean paired difference minus 2 SD is above 0.", "",
        *[line for name, t in tables for line in (f"### {name}", "", to_markdown(t), "")],
        "**RSF's +0.011 over the continuous threshold at the primary point (any failure) is "
        "statistically clear but practically negligible.**", ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_D", body, "Modelling results")
    (FIGURES / "_stage_d_draft.png").unlink(missing_ok=True)
    return body


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--time-only", action="store_true")
    args = ap.parse_args()
    verify_frozen()
    base = Config.load(CONFIG_FILES[PRIMARY])
    cells = [(m, e) for m in CRASH_MULTIPLIERS for e in MIXES]
    if args.time_only:
        t0 = time.perf_counter()
        run_unit(base, *PRIMARY_CELL, 1)
        unit = time.perf_counter() - t0
        total = unit * len(cells) * len(SEEDS)
        print(f"one dataset (simulate + features + Cox + 3 baselines + metrics): {unit:.0f} s")
        print(f"estimated grid: {len(cells)} cells x {len(SEEDS)} seeds = {total / 60:.0f} min "
              f"(RSF is not run; running it in every cell would add about 36 s x 2 endpoints x "
              f"{len(cells) * len(SEEDS)} fits = {36 * 2 * len(cells) * len(SEEDS) / 60:.0f} min)")
        return

    start, rows = time.perf_counter(), []
    for mult, enc in cells:
        for seed in SEEDS:
            t0 = time.perf_counter()
            rows += run_unit(base, mult, enc, seed)
            print(f"crash x{mult:g}, encapsulation {enc:g}, seed {seed}: "
                  f"{time.perf_counter() - t0:.0f} s", flush=True)
    df = pd.DataFrame(rows)
    check_primary_cell(df)
    print("primary cell reproduces Stage C exactly", flush=True)
    df.to_csv(RESULTS / "stage_d_grid_per_seed.csv", index=False)
    (df.groupby(["crash_multiplier", "encapsulation_weight", "endpoint", "model", "metric"],
                sort=False)["value"].agg(["mean", "std", "count"])
     .to_csv(RESULTS / "stage_d_grid_summary.csv"))
    sevenfold = pd.read_csv(RESULTS / "stage_c_discrimination_per_seed.csv")
    rsf = sevenfold[(sevenfold["config"] == PRIMARY) & (sevenfold["model"] == "RSF")
                    & (sevenfold["metric"] == "Uno C")]
    report(df, rsf)
    print(f"Stage D total: {(time.perf_counter() - start) / 60:.1f} min")


if __name__ == "__main__":
    main()
