"""Stage B: Cox, random survival forest and three static baselines, with controls.

    .venv-model/bin/python run_stage_b.py

Needs run_step0.py and run_datasets.py. Step 1 is the gate (positive control + oracle).
If it fails, the script saves the gate table and stops before running anything else.
All rules below were fixed before any reporting-seed result was seen.
"""
import sys
import time

import numpy as np
import pandas as pd

from sim.config import Config

from model.dataset import load_dataset
from model.models import (BASELINES, baseline_risks, cox_risk, fit_cox, fit_rsf, harrell_c,
                          hazard_ratios, ph_test, rsf_risk)
from model.oracle import oracle_inputs
from model.paths import (CONFIG_FILES, POSITIVE_CONTROL, PRIMARY, SENSITIVITY, STRONG_CONTROL,
                         dataset_dir, truth_dir)
from model.preprocess import MODEL_FEATURES, WINSORISED, prepare
from model.report import RESULTS, save_tables, to_markdown, upsert_section

SEEDS = [1, 2, 3, 4, 5]
ENDPOINTS = {"event_any": "any failure (primary)", "event_slow": "slow failure (secondary)"}
MODELS = ["Cox", "RSF", *BASELINES]
CONTROLS = [POSITIVE_CONTROL, STRONG_CONTROL]  # no abrupt failures: both endpoints are the same
ORACLE_TOLERANCE = 0.05    # |fitted-feature Cox C - oracle C| on the positive control
CLEARLY = 2                # "clearly above x" means mean - 2 SD > x over the 5 seeds
CHANCE_TOLERANCE = 0.05    # negative control: |mean C - 0.5|
N_SHUFFLES = 20            # negative control: shuffles per seed


def pm(values, digits=3):
    values = np.asarray(values, float)
    return f"{values.mean():.{digits}f} +/- {values.std(ddof=1):.{digits}f}"


def clearly_above(values, reference) -> bool:
    values = np.asarray(values, float)
    return values.mean() - CLEARLY * values.std(ddof=1) > reference


def endpoints_for(config):
    return ["event_any"] if config in CONTROLS else list(ENDPOINTS)


def endpoint_name(config, endpoint):
    return "any = slow" if config in CONTROLS else ENDPOINTS[endpoint]


class Loader:
    """Keeps each dataset and its prepared features, so nothing is loaded twice."""

    def __init__(self):
        self.store = {}

    def __call__(self, config, seed):
        if (config, seed) not in self.store:
            data = load_dataset(dataset_dir(config, seed), seed)
            self.store[config, seed] = data, prepare(data.features, data.train)
        return self.store[config, seed]


def cox_c(X, event, time_, train, clusters=None):
    cox, penalizer = fit_cox(X[train], event[train], time_[train],
                             None if clusters is None else clusters[train])
    return harrell_c(event[~train], time_[~train], cox_risk(cox, X[~train])), cox, penalizer


# ---------------------------------------------------------------- step 1: gate

def run_gate(load) -> tuple[bool, str]:
    rows = []
    gate_configs = (POSITIVE_CONTROL, STRONG_CONTROL, PRIMARY, SENSITIVITY)
    for config in gate_configs:
        for seed in SEEDS:
            data, prep = load(config, seed)
            oracle_X = oracle_inputs(truth_dir(dataset_dir(config, seed)), data.labels, data.train)
            if config in CONTROLS:
                assert data.labels["event_any"].equals(data.labels["event_slow"])
            for endpoint in endpoints_for(config):
                event, t = data.outcome(endpoint)
                for name, X in [("Cox, fitted features", prep.X), ("Oracle Cox (truth)", oracle_X)]:
                    c, _, penalizer = cox_c(X, event, t, data.train)
                    rows.append({"config": config, "endpoint": endpoint, "input": name,
                                 "seed": seed, "value": c, "penalizer": penalizer})
    df = pd.DataFrame(rows)
    save_tables("stage_b_oracle_diagnostic", df, ["config", "endpoint", "input"])
    wide = df.pivot(index=["config", "endpoint", "seed"], columns="input", values="value")
    table = []
    for config in gate_configs:
        for endpoint in endpoints_for(config):
            w = wide.loc[(config, endpoint)]
            fitted, oracle = w["Cox, fitted features"], w["Oracle Cox (truth)"]
            table.append({
                "Config": config, "Endpoint": endpoint_name(config, endpoint),
                "Cox, fitted features": pm(fitted), "Oracle Cox (truth, diagnostic)": pm(oracle),
                "Fitted - oracle": pm(fitted - oracle),
                "Fitted C per seed": ", ".join(f"{v:.3f}" for v in fitted),
                "Oracle C per seed": ", ".join(f"{v:.3f}" for v in oracle)})
    w = wide.loc[(POSITIVE_CONTROL, "event_any")]
    fitted, oracle = w["Cox, fitted features"], w["Oracle Cox (truth)"]
    gap = abs(fitted.mean() - oracle.mean())
    checks = [
        (f"|mean fitted C - mean oracle C| <= {ORACLE_TOLERANCE} (gap {gap:.3f})",
         gap <= ORACLE_TOLERANCE),
        (f"fitted C clearly above 0.5 (mean - {CLEARLY} SD = "
         f"{fitted.mean() - CLEARLY * fitted.std(ddof=1):.3f})", clearly_above(fitted, 0.5)),
        (f"oracle C clearly above 0.5 (mean - {CLEARLY} SD = "
         f"{oracle.mean() - CLEARLY * oracle.std(ddof=1):.3f})", clearly_above(oracle, 0.5))]
    passed = all(ok for _, ok in checks)
    body = "\n".join([
        "### Gate: positive control and oracle", "",
        "Harrell C on test arrays. The oracle is a Cox model on the true latent log Z0, A "
        "and log tau. **It uses truth. It is a diagnostic, never a reported model.** "
        "The positive controls have no abrupt failures and only encapsulation channels, so "
        "their two endpoints are the same.", "", to_markdown(pd.DataFrame(table)), "",
        "Pass rules, checked on the positive control (encap_gamma = 1) only:",
        *[f"- {'PASS' if ok else 'FAIL'}: {text}" for text, ok in checks], "",
        f"**Gate result: {'PASS' if passed else 'FAIL. Stage B stopped here.'}**", ""])
    return passed, body


# ---------------------------------------------------------------- step 2: models

def run_models(load):
    out = {k: [] for k in ["c", "hr", "ph", "penalizer", "clip", "corr", "band", "negative"]}
    for config in (PRIMARY, SENSITIVITY, *CONTROLS):
        for seed in SEEDS:
            start = time.perf_counter()
            data, prep = load(config, seed)
            X, tr, te = prep.X, data.train, ~data.train
            key = {"config": config, "seed": seed}

            for part, mask in [("train", tr), ("test", te)]:
                for f in WINSORISED:
                    out["clip"].append({**key, "part": part, "feature": f,
                                        "value": int(prep.clipped.loc[mask, f].sum())})
                out["clip"].append({**key, "part": part, "feature": "either feature",
                                    "value": int(prep.clipped[mask].any(axis=1).sum())})
            corr = X[tr].corr()
            out["corr"] += [{**key, "row": a, "column": b, "value": corr.loc[a, b]}
                            for a in MODEL_FEATURES for b in MODEL_FEATURES]
            static, limits = baseline_risks(data.z_day30, tr)
            values = [("Train median of day-30 Z (kOhm)", limits["Continuous"])]
            for name in ["Band percentile", "Band fixed"]:
                z_test = data.z_day30[te]
                values += [
                    (f"{name}: lower limit (kOhm)", limits[name][0]),
                    (f"{name}: upper limit (kOhm)", limits[name][1]),
                    (f"{name}: test channels flagged (%)", 100 * (static[name][te] > 0).mean()),
                    (f"{name}: test channels below the lower limit (n)",
                     (z_test < limits[name][0]).sum()),
                    (f"{name}: test channels above the upper limit (n)",
                     (z_test > limits[name][1]).sum())]
            out["band"] += [{**key, "quantity": q, "value": v} for q, v in values]

            for endpoint in endpoints_for(config):
                event, t = data.outcome(endpoint)
                ekey = {**key, "endpoint": endpoint}
                c, cox, penalizer = cox_c(X, event, t, tr, data.arrays)
                rsf = fit_rsf(X[tr], event[tr], t[tr], seed)
                scores = {"Cox": c,
                          "RSF": harrell_c(event[te], t[te], rsf_risk(rsf, X[te])),
                          **{name: harrell_c(event[te], t[te], risk[te])
                             for name, risk in static.items()}}
                del rsf
                out["c"] += [{**ekey, "model": m, "value": v} for m, v in scores.items()]
                out["penalizer"].append({**ekey, "value": penalizer})
                out["hr"] += [{**ekey, "feature": f, **r}
                              for f, r in hazard_ratios(cox).to_dict("index").items()]
                out["ph"] += [{**ekey, "feature": f, **r} for f, r in
                              ph_test(X[tr], event[tr], t[tr]).to_dict("index").items()]
                if config not in CONTROLS:
                    rng = np.random.default_rng(seed)
                    for k in range(N_SHUFFLES):
                        shuffled = X.copy()
                        shuffled.loc[tr] = X[tr].to_numpy()[rng.permutation(tr.sum())]
                        out["negative"].append({**ekey, "shuffle": k, "value": cox_c(
                            shuffled, event, t, tr)[0]})
            print(f"{config} seed {seed}: {time.perf_counter() - start:.0f} s", flush=True)
    return {k: pd.DataFrame(v) for k, v in out.items()}


def winsor_effect(load) -> pd.DataFrame:
    """Seed 1 only, primary config, as requested. One seed, so there is no SD."""
    data, prep = load(PRIMARY, 1)
    raw = prepare(data.features, data.train, winsorise=False)
    rows = []
    for endpoint, name in ENDPOINTS.items():
        event, t = data.outcome(endpoint)
        with_w, _, _ = cox_c(prep.X, event, t, data.train)
        without, _, _ = cox_c(raw.X, event, t, data.train)
        rows.append({"Endpoint": name, "Cox C, winsorised": f"{with_w:.4f}",
                     "Cox C, not winsorised": f"{without:.4f}",
                     "Difference": f"{with_w - without:+.4f}"})
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "stage_b_winsor_seed1.csv", index=False)
    return df


# ---------------------------------------------------------------- tables



def c_tables(c):
    score_rows, diff_rows, verdicts = [], [], []
    for (config, endpoint), g in c.groupby(["config", "endpoint"], sort=False):
        w = g.pivot(index="seed", columns="model", values="value")
        label = {"Config": config, "Endpoint": endpoint_name(config, endpoint)}
        score_rows.append({**label, **{m: pm(w[m]) for m in MODELS}})
        for m in ["Cox", "RSF"]:
            for baseline in BASELINES:
                d = w[m] - w[baseline]
                beats = clearly_above(d, 0)
                diff_rows.append({**label, "Comparison": f"{m} - {baseline}",
                                  "Difference in C": pm(d),
                                  "Seeds where model wins": f"{(d > 0).sum()}/5",
                                  "Clearly beats it?": "yes" if beats else "NO"})
                if config == PRIMARY:
                    verdicts.append(
                        f"- {ENDPOINTS[endpoint]}: {m} **"
                        f"{'clearly beats' if beats else 'does NOT clearly beat'}** {baseline} "
                        f"(difference {pm(d)}, wins {(d > 0).sum()}/5 seeds)")
    return pd.DataFrame(score_rows), pd.DataFrame(diff_rows), verdicts


def hr_table(hr, config):
    rows = []
    for (endpoint, f), g in hr[hr["config"] == config].groupby(["endpoint", "feature"], sort=False):
        g = g.set_index("seed")
        rows.append({"Endpoint": ENDPOINTS[endpoint], "Feature": f,
                     **{f"seed {s}": f"{r.hr:.2f} ({r.ci_low:.2f} to {r.ci_high:.2f})"
                        for s, r in g.iterrows()},
                     "HR, mean +/- SD": pm(g["hr"], 2),
                     "Seeds where CI excludes 1":
                         f"{((g['ci_low'] > 1) | (g['ci_high'] < 1)).sum()}/5"})
    return pd.DataFrame(rows)


def ph_table(ph, config):
    rows = []
    for (endpoint, f), g in ph[ph["config"] == config].groupby(["endpoint", "feature"], sort=False):
        rows.append({"Endpoint": ENDPOINTS[endpoint], "Feature": f,
                     "Chi-square (1 df), mean +/- SD": pm(g["statistic"], 2),
                     "p per seed": ", ".join(f"{p:.3f}" if p >= 0.001 else "<0.001" for p in g["p"]),
                     "Seeds with p < 0.05": f"{(g['p'] < 0.05).sum()}/5"})
    return pd.DataFrame(rows)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    load = Loader()
    start = time.perf_counter()
    intro = ["## Stage B: models", "",
             f"**Primary config: {PRIMARY} (0.30 / 0.40 / 0.30 mix). Sensitivity config: "
             f"{SENSITIVITY}.** Seeds {SEEDS}. Trained on 70% of arrays and scored on the "
             "other 30%. Values are mean +/- SD over seeds unless marked otherwise. "
             f"\"Clearly above\" means mean - {CLEARLY} SD is above the reference.", "",
             "**Endpoints.** The headline number is the **any-failure** endpoint. The "
             "secondary endpoint models the cause-specific hazard of slow failure; abrupt "
             "failures are competing events and are censored.", "",
             "**Impedance values.** These results use the Barrese-based impedance values "
             "(see the config source strings). The earlier run on placeholder values was a "
             "pipeline check and is kept in `results/placeholder_run/`. 11 of 12 "
             "calibration values pass. The long-term impedance slope fails (see the "
             "README).", "",
             "**encap_gamma** is "
             f"{Config.load(CONFIG_FILES[PRIMARY]).encap_gamma:g} on the primary, sensitivity "
             "and positive-control configs. The strong positive control uses "
             f"{Config.load(CONFIG_FILES[STRONG_CONTROL]).encap_gamma:g}, chosen as the first "
             "of 3 and 10 with a mean oracle C of at least 0.80 (3 gave 0.797). It shows "
             "only that the pipeline can reach a high C. All results are conditional on "
             "encap_gamma, which has no published source.", ""]
    passed, gate = run_gate(load)
    print(gate, flush=True)
    if not passed:
        upsert_section(RESULTS / "SUMMARY.md", "STAGE_B", "\n".join(intro) + gate, "Modelling results")
        print("STOP: the gate failed.")
        sys.exit(1)

    r = run_models(load)
    winsor = winsor_effect(load)
    c = r["c"]
    save_tables("stage_b_harrell_c", c, ["config", "endpoint", "model"])
    save_tables("stage_b_hazard_ratios", r["hr"].assign(value=r["hr"]["hr"]),
                ["config", "endpoint", "feature"])
    save_tables("stage_b_ph_test", r["ph"].assign(value=r["ph"]["statistic"]),
                ["config", "endpoint", "feature"])
    save_tables("stage_b_penalizer", r["penalizer"], ["config", "endpoint"])
    save_tables("stage_b_clipped", r["clip"], ["config", "part", "feature"])
    save_tables("stage_b_threshold_band", r["band"], ["config", "quantity"])
    corr = save_tables("stage_b_feature_correlation", r["corr"], ["config", "row", "column"])
    r["negative"].to_csv(RESULTS / "stage_b_negative_control_shuffles.csv", index=False)
    per_seed_negative = (r["negative"].groupby(["config", "endpoint", "seed"], sort=False)["value"]
                         .mean().reset_index())
    save_tables("stage_b_negative_control", per_seed_negative, ["config", "endpoint"])

    scores, diffs, verdicts = c_tables(c)
    negative_rows = []
    for (config, endpoint), g in per_seed_negative.groupby(["config", "endpoint"], sort=False):
        ok = abs(g["value"].mean() - 0.5) <= CHANCE_TOLERANCE
        raw = r["negative"].query("config == @config and endpoint == @endpoint")["value"]
        negative_rows.append({"Config": config, "Endpoint": ENDPOINTS[endpoint],
                              "Test C": pm(g["value"]),
                              "Range over single shuffles": f"{raw.min():.3f} to {raw.max():.3f}",
                              "Result": "PASS" if ok else "FAIL"})
    clip = r["clip"].query("config == @PRIMARY")
    clip_rows = [{"Rows": part, "Feature": f,
                  **{f"seed {s}": int(v) for s, v in zip(g["seed"], g["value"])},
                  "mean +/- SD": pm(g["value"], 1)}
                 for (part, f), g in clip.groupby(["part", "feature"], sort=False)]
    cm = corr[corr["config"] == PRIMARY].set_index(["row", "column"])
    corr_rows = [{"Feature": a, **{b: f"{cm.loc[(a, b), 'mean']:.2f} +/- {cm.loc[(a, b), 'sd']:.2f}"
                                   for b in MODEL_FEATURES}} for a in MODEL_FEATURES]
    band_rows = [{"Quantity": q, "mean +/- SD": pm(g["value"], 1)}
                 for q, g in r["band"].query("config == @PRIMARY").groupby("quantity", sort=False)]
    used = r["penalizer"]
    n_pen = int((used["value"] > 0).sum())

    body = "\n".join([
        *intro, gate,
        "### Harrell C on test arrays", "",
        "Both band baselines give a risk of exactly 0 to every channel inside the band. "
        "Tied pairs count as one half, which holds their C near 0.5. The continuous "
        "baseline has no ties, so **it is the fair static comparison**.", "",
        to_markdown(scores), "",
        "### Do the models beat the static baselines? (paired by seed)", "",
        to_markdown(diffs), "",
        f"Primary config ({PRIMARY}):", *verdicts, "",
        "**How to read RSF's edge over the continuous threshold on any failure:** about +0.011 "
        "is statistically clear (5/5 seeds, mean - 2 SD above 0) but **practically negligible**, "
        "because RSF's C is only about 0.51, where 0.5 is chance.", "",
        "### Negative control: features shuffled among train channels", "",
        f"Each seed's value is the mean of {N_SHUFFLES} shuffles. PASS means the 5-seed mean "
        f"is within {CHANCE_TOLERANCE} of 0.5. Single shuffles vary more, because the sign of "
        "each fitted effect is random.", "", to_markdown(pd.DataFrame(negative_rows)), "",
        f"### Cox hazard ratios, {PRIMARY} (primary)", "",
        "Hazard ratio per 1 train SD. Brackets are 95% CIs from standard errors robust to "
        f"clustering by array. Penalizer used in {n_pen} of {len(used)} fits"
        + (" (all converged without one)." if n_pen == 0 else ".")
        + " HRs are adjusted for the other features, which are correlated (see below).", "",
        to_markdown(hr_table(r["hr"], PRIMARY)), "",
        f"### Cox hazard ratios, {SENSITIVITY} (sensitivity)", "",
        to_markdown(hr_table(r["hr"], SENSITIVITY)), "",
        "### Proportional-hazards check (scaled Schoenfeld, rank-transformed time)", "",
        "**A log Z0 violation is likely an artefact:** part of Z0 is shared by a whole "
        "array, abrupt failures remove whole arrays at once, and the test ignores "
        "clustering. This explanation has not been tested separately.", "",
        "Reported only. Violations are not fixed. The test uses an unclustered fit with the "
        "same coefficients, because lifelines mixes naive and robust variances when "
        "`cluster_col` is set. It ignores correlation within arrays, so its p-values are "
        "approximate and can be too small.", "",
        f"{PRIMARY} (primary):", "", to_markdown(ph_table(r["ph"], PRIMARY)), "",
        f"{SENSITIVITY} (sensitivity):", "", to_markdown(ph_table(r["ph"], SENSITIVITY)), "",
        f"### Train feature correlations, {PRIMARY}", "",
        "Pearson correlation of the prepared features on train channels.", "",
        to_markdown(pd.DataFrame(corr_rows)), "",
        f"### Winsorising, {PRIMARY}", "",
        "Channels clipped at the train 0.5th and 99.5th percentiles:", "",
        to_markdown(pd.DataFrame(clip_rows)), "",
        "Effect on Cox C. **Seed 1 only, as requested, so there is no SD:**", "",
        to_markdown(winsor), "",
        f"### Static baselines, {PRIMARY}", "",
        "All three use only the day-30 reading. Band risk is the distance outside the band "
        "in log(Z), and 0 inside. Percentile band: 2.5th to 97.5th percentile on train "
        "arrays. Fixed band: 50 to 3000 kOhm (`config_model.json`). The 50 kOhm limit is "
        "adapted from a population-level \"shunted to ground\" value in Barrese 2013, "
        "Fig. 13, used here per channel. The 3000 kOhm limit is from Chen et al. 2023, "
        "Sec. 3.6, where above 3000 kOhm is the authors' stated assumption for a nonfunctional "
        "channel (their tips were iridium oxide). Continuous: |log Z - log(train median Z)|.", "",
        to_markdown(pd.DataFrame(band_rows)), ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_B", body, "Modelling results")
    print(body)
    print(f"Stage B total: {(time.perf_counter() - start) / 60:.1f} min")


if __name__ == "__main__":
    main()
