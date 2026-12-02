"""Draw all figures from config_calibrated.json into ./figures (PNG, 300 dpi).

    python make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from calibrate import CONFIG_PATH, amplitude_curve, nearest_day, yield_curve
from sim.config import Config
from sim.simulate import MECHANISMS, generate

FIG_DIR = Path("figures")
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
MECH_COLOUR = dict(zip(MECHANISMS, [BLUE, ORANGE, AQUA]))
MECH_TITLE = {"encapsulation": "Encapsulation", "insulation_leak": "Insulation leak",
              "neural_loss": "Neural loss"}

plt.rcParams.update({
    "font.size": 11, "axes.labelsize": 12, "axes.titlesize": 12, "legend.fontsize": 10,
    "axes.edgecolor": MUTED, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 300})


def save_fig(fig, name):
    fig.savefig(FIG_DIR / name, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {FIG_DIR / name}")


def kaplan_meier(end_day, failed):
    """Kaplan-Meier survival estimate. Returns step times and survival values."""
    end_day, failed = np.asarray(end_day), np.asarray(failed)
    times, survival = [0.0], [1.0]
    for t in np.unique(end_day[failed]):
        at_risk = (end_day >= t).sum()
        deaths = ((end_day == t) & failed).sum()
        times.append(float(t))
        survival.append(survival[-1] * (1 - deaths / at_risk))
    return np.array(times), np.array(survival)


def fig_trajectories(cfg, uncensored, per_mechanism=3, min_days=900):
    """Illustrative only: a seeded random pick among channels alive for min_days."""
    rng = np.random.default_rng(0)
    ch = uncensored.channels
    z = uncensored.measurements.set_index(["array_id", "channel_id"]).sort_index()
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), sharex=True, sharey=True, layout="constrained")
    for ax, mech in zip(axes, MECHANISMS):
        pool = ch[(ch["mechanism"] == mech) & (ch["end_day"] >= min_days)]
        if mech == "insulation_leak":  # leave enough time after the onset to see the decline
            pool = pool[pool["t_leak_days"] < min_days / 2]
        pick = pool.iloc[rng.choice(len(pool), min(per_mechanism, len(pool)), replace=False)]
        for (_, c), alpha in zip(pick.iterrows(), [1.0, 0.7, 0.45]):
            s = z.loc[(c["array_id"], c["channel_id"])]
            ax.plot(s["day"], s["Z_meas_kohm"], color=MECH_COLOUR[mech], lw=1.1, alpha=alpha)
            if mech == "insulation_leak":
                i = int(np.argmin(np.abs(s["day"].to_numpy() - c["t_leak_days"])))
                local = s["Z_meas_kohm"].iloc[max(i - 3, 0):i + 4].median()  # ignore outliers
                ax.plot(s["day"].iloc[i], local, "v", color=INK, ms=8,
                        mec="white", mew=1, zorder=5)
        ax.axvline(cfg.early_window_days, color=INK, ls="--", lw=1.2)
        ax.set_title(MECH_TITLE[mech])
        ax.set_xlabel("Days after implant")
        ax.set(yscale="log", xlim=(-30, cfg.horizon_days))
    ticks = [50, 100, 200, 500, 1000, 2000, 5000]
    axes[0].set_yticks(ticks, [str(v) for v in ticks])
    axes[0].minorticks_off()
    axes[0].set_ylabel("Measured 1 kHz impedance (kΩ)")
    axes[0].plot([], [], color=INK, ls="--", lw=1.2, label="Day 30")
    axes[1].plot([], [], "v", color=INK, ms=8, label="Leak onset (hidden)")
    fig.legend(loc="outside lower center", ncols=2)
    save_fig(fig, "fig_trajectories.png")


def fig_array_survival(censored_runs):
    fig, ax = plt.subplots(figsize=(7, 4.3), layout="constrained")
    for i, r in enumerate(censored_runs):
        t, s = kaplan_meier(r.arrays["end_day"], ~r.arrays["censored"])
        ax.step(t, s, where="post", color="#b5b5b5", lw=1,
                label="Single seeds" if i == 0 else None)
    pooled = pd.concat([r.arrays for r in censored_runs])
    t, s = kaplan_meier(pooled["end_day"], ~pooled["censored"])
    ax.step(t, s, where="post", color=BLUE, lw=2.2, label="All seeds pooled")
    ax.axvline(182, color=ORANGE, ls="--", lw=1.8,
               label="Barrese: median recording duration,\nall 78 arrays (182 days)")
    ax.axvline(133, color=INK, ls=":", lw=1.8,
               label="Barrese: median time to failure,\n62 failed arrays (133 days)")
    ax.set(xlabel="Days after implant", ylabel="Fraction of arrays not failed\n(Kaplan-Meier)",
           xlim=(0, 2104), ylim=(0, 1.02))
    ax.legend(loc="upper right")
    save_fig(fig, "fig_array_survival.png")


def fig_seed_curve(curves, points, point_label, ylabel, ymax, name, label_left=()):
    """Seed mean with a +/- 1 SD band, plus the published points."""
    df = pd.concat(curves, axis=1)
    mean, sd = df.mean(axis=1), df.std(axis=1)
    fig, ax = plt.subplots(figsize=(7, 4.3), layout="constrained")
    ax.fill_between(mean.index, mean - sd, mean + sd, color=BLUE, alpha=0.2, lw=0,
                    label="±1 SD across seeds")
    ax.plot(mean.index, mean, color=BLUE, lw=2.2, label="Simulated mean")
    ax.plot(*zip(*points), "D", color=ORANGE, ms=9, mec="white", mew=1.2,
            label=point_label, zorder=5)
    for x, y in points:
        left = x in label_left  # put the label where it does not cover the curve
        ax.annotate(f"{y:g}", (x, y), xytext=(-9, -14) if left else (9, 5),
                    textcoords="offset points", ha="right" if left else "left", color=INK)
    ax.set(xlabel="Days after implant", ylabel=ylabel, xlim=(0, 2200), ylim=(0, ymax))
    ax.legend(loc="upper right")
    save_fig(fig, name)


def main():
    if not CONFIG_PATH.exists():
        raise SystemExit("config_calibrated.json not found. Run: python calibrate.py --tune")
    cfg = Config.load(CONFIG_PATH)
    FIG_DIR.mkdir(exist_ok=True)
    censored = [generate(cfg, s) for s in cfg.eval_seeds]
    amps = []
    yields = [yield_curve(cfg, run) for run in censored]  # T3 needs the censored run
    for i, seed in enumerate(cfg.eval_seeds):
        full = generate(cfg.without_censoring(), seed)
        amps.append(amplitude_curve(cfg, full))
        if i == 0:
            fig_trajectories(cfg, full)
    fig_array_survival(censored)
    fig_seed_curve(amps, [(nearest_day(cfg, 30), 104), (2098, 48)], "Barrese et al. 2013",
                   "Mean amplitude of viable channels (µV)", 130, "fig_amplitude.png")
    fig_seed_curve(yields, [(365, 0.5), (1095, 0.1)], "Sponheim et al. 2021",
                   "Fraction of arrays with ≥40% good channels\n(Sponheim Fig. 3 denominator)", 1.05, "fig_yield.png",
                   label_left=(365,))


if __name__ == "__main__":
    main()
