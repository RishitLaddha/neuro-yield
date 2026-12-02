"""Step 0: datasets, the original-mix calibration check and the window-event table.

Run in the simulator environment:   .venv/bin/python run_step0.py

It never calls calibrate.main(), so the reported calibration files and the README
tables are not touched, and nothing is tuned.
"""
import json
from pathlib import Path

import pandas as pd

from calibrate import TARGETS, TOLERANCE, evaluate, make_table, objective, to_markdown
from sim.config import Config
from sim.simulate import MECHANISMS, generate, save

CALIBRATED = Path("config_calibrated.json")
ORIGINAL = Path("config_original_mix.json")
ORIGINAL_MIX = {"w_encapsulation": 0.30, "w_insulation_leak": 0.40, "w_neural_loss": 0.30}
RESULTS = Path("results")
LANDMARK, FOLLOW_UP_END = 30, 365
EVENTS = ["abrupt_array", "abrupt_channel", "slow"]


def write_original_mix_config() -> Config:
    """Calibrated config with only the three mechanism weights changed."""
    raw = json.loads(CALIBRATED.read_text())  # keeps every source string
    for name, value in ORIGINAL_MIX.items():  # not tuned, so not labelled as tuned
        raw[name]["value"] = value
        raw[name]["source"] = "PLACEHOLDER, needs citation (starting value before tuning)"
    ORIGINAL.write_text(json.dumps(raw, indent=2) + "\n")
    return Config.load(ORIGINAL)


def original_mix_calibration(cfg: Config) -> None:
    metrics = evaluate(cfg, cfg.eval_seeds)
    table = make_table(metrics)
    n_pass = int((table["Result"] == "PASS").sum())
    n_judged = int(table["Result"].isin(["PASS", "FAIL"]).sum())
    failed = list(table.loc[table["Result"] == "FAIL", "Target"])
    per_seed = [f"| {label} | " + " | ".join(f"{v:.3f}" if target < 1 else f"{v:.1f}"
                                              for v in metrics[key]) + " |"
                for key, (label, target, _, _) in TARGETS.items()]
    text = [
        "# Calibration check: original mechanism mix", "",
        f"`{ORIGINAL}` is `{CALIBRATED}` with the mix (encapsulation / leak / neural loss) "
        "set to 0.30 / 0.40 / 0.30. Nothing else differs and **nothing was tuned**.", "",
        f"Seeds {cfg.eval_seeds}. PASS means the 5-seed mean is within {TOLERANCE:.0%} of the "
        f"published value. **{n_pass} of {n_judged} values pass.** "
        + (f"Failing: {'; '.join(failed)}." if failed else "None fail."), "",
        f"Score (T1 to T3, seeds 1 to 5, lower is better): {objective(metrics):.3f}.", "",
        to_markdown(table), "", "## Values per seed", "",
        "| Target | " + " | ".join(f"seed {s}" for s in metrics.index) + " |",
        "|" + "---|" * (len(metrics) + 1), *per_seed, ""]
    (RESULTS / "calibration_original_mix.md").write_text("\n".join(text))
    print("\n".join(text))


def window_events(channels: pd.DataFrame) -> dict:
    """Failures in (30, 365] among channels with end_day > 30. Uses observed events only."""
    alive = channels[channels["end_day"] > LANDMARK]
    failed = alive[alive["event_type"].isin(EVENTS) & (alive["end_day"] <= FOLLOW_UP_END)]
    slow = failed[failed["event_type"] == "slow"]
    out = {"Channels alive at day 30 (n)": len(alive),
           "Failures in (30, 365] (n)": len(failed),
           "Failures / alive channels (%)": 100 * len(failed) / len(alive)}
    for e in EVENTS:
        out[f"Failures that are {e} (%)"] = 100 * (failed["event_type"] == e).mean()
    out["Slow failures in (30, 365] (n)"] = len(slow)
    for m in MECHANISMS:
        out[f"Slow failures caused by {m} (%)"] = 100 * (slow["mechanism"] == m).mean()
    return out


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    calibrated = Config.load(CALIBRATED)
    original = write_original_mix_config()
    original_mix_calibration(original)

    rows = []
    for name, cfg in [("calibrated", calibrated), ("original_mix", original)]:
        for seed in cfg.eval_seeds:
            result = generate(cfg, seed)
            if name == "calibrated":
                save(result, f"data/seed_{seed}")
            rows.append({"config": name, "seed": seed, **window_events(result.channels)})
    per_seed = pd.DataFrame(rows)
    per_seed.to_csv(RESULTS / "window_events_per_seed.csv", index=False)

    values = per_seed.drop(columns="seed").groupby("config")
    mean, sd = values.mean().T, values.std(ddof=1).T
    table = pd.DataFrame({"Quantity": mean.index})
    for name in ["calibrated", "original_mix"]:
        table[f"{name} (mean +/- SD)"] = [
            f"{m:.0f} +/- {s:.0f}" if q.endswith("(n)") else f"{m:.1f} +/- {s:.1f}"
            for q, m, s in zip(mean.index, mean[name], sd[name])]
    text = [
        "# Failures between day 30 and day 365", "",
        f"Channels with `end_day` > 30; failures with `end_day` in (30, 365]. Seeds "
        f"{calibrated.eval_seeds}. Each percentage is worked out per seed, then averaged. "
        "SD is across seeds. The mechanism comes from truth and is used only to describe "
        "the data.", "", to_markdown(table), ""]
    (RESULTS / "window_events.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
