"""Stage E (b): compute scaling, one seed. Run AFTER run_stage_e.py has finished.

    .venv-model/bin/python run_scaling.py

n_arrays = 200, 400, 800 on the frozen primary config (changed in memory), seed 1. Each stage
(simulate, features, models) runs in its own process, so its peak memory is its own. Stops
after the first size whose peak RAM exceeds 5 GB, or if a stage fails.
Peak RAM = the larger of (a) the stage's own getrusage maximum and (b) the highest total RSS of
the stage process plus its worker processes, sampled every 0.2 s (this counts shared pages
once per process, so it is an upper bound).
"""
import argparse
import json
import resource
import shutil
import subprocess
import sys
import time

import pandas as pd

from model.paths import CONFIG_FILES, DATA, PRIMARY
from model.report import FIGURES, RESULTS, save_figure, save_tables, to_markdown, upsert_section

SIZES = [200, 400, 800]
SEED = 1
RAM_LIMIT_GB = 5.0
STAGES = ["simulate", "features", "models"]


def folder(n):
    return DATA / f"seed_{SEED}" / f"grid_scale{n}"


def stage_main(stage: str, n: int) -> None:
    from model.dataset import load_dataset
    from model.features import KEYS, extract_features
    from model.labels import landmark_labels
    from model.models import baseline_risks, cox_risk, fit_cox, fit_rsf, harrell_c, rsf_risk
    from model.paths import measurements_path, truth_dir
    from model.preprocess import prepare
    from sim.config import Config
    from sim.simulate import generate
    from run_stage_d import write_dataset
    t0, info = time.perf_counter(), {}
    if stage == "simulate":
        cfg = Config.load(CONFIG_FILES[PRIMARY]).with_(n_arrays=n)
        result = generate(cfg, SEED)
        write_dataset(result, folder(n))
        info = {"channels": len(result.channels), "readings": len(result.measurements)}
    elif stage == "features":
        labels = landmark_labels(truth_dir(folder(n)))
        from model.paths import feature_cache
        feats = extract_features(measurements_path(folder(n)), labels[KEYS], 30, 4)
        cache = feature_cache(folder(n), 30)
        cache.parent.mkdir(exist_ok=True)
        feats.to_parquet(cache, index=False)
        info = {"landmark_channels": len(labels)}
    else:
        data = load_dataset(folder(n), SEED)
        X = prepare(data.features, data.train).X
        tr, te = data.train, ~data.train
        event, t = data.outcome("event_any")
        cox, _ = fit_cox(X[tr], event[tr], t[tr], data.arrays[tr])
        c_cox = harrell_c(event[te], t[te], cox_risk(cox, X[te]))
        rsf = fit_rsf(X[tr], event[tr], t[tr], SEED)
        c_rsf = harrell_c(event[te], t[te], rsf_risk(rsf, X[te]))
        static, _ = baseline_risks(data.z_day30, tr)
        info = {"train_channels": int(tr.sum()), "harrell_c_cox": c_cox, "harrell_c_rsf": c_rsf}
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # bytes on macOS
    print("RESULT " + json.dumps({"seconds": time.perf_counter() - t0,
                                  "self_peak_gb": peak / 1e9, **info}), flush=True)


def tree_rss_gb(root_pid: int) -> float:
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True).stdout
    rows = [tuple(map(int, line.split())) for line in out.splitlines() if line.strip()]
    kids, rss = {}, {}
    for pid, ppid, r in rows:
        kids.setdefault(ppid, []).append(pid)
        rss[pid] = r
    total, todo = 0, [root_pid]
    while todo:
        pid = todo.pop()
        total += rss.get(pid, 0)
        todo += kids.get(pid, [])
    return total * 1024 / 1e9


def run_stage(stage: str, n: int) -> dict:
    t0 = time.perf_counter()
    proc = subprocess.Popen([sys.executable, "-u", __file__, "--stage", stage, "--n", str(n)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    peak = 0.0
    while proc.poll() is None:
        peak = max(peak, tree_rss_gb(proc.pid))
        time.sleep(0.2)
    out, err = proc.communicate()
    if proc.returncode != 0:
        return {"stage": stage, "n_arrays": n, "failed": True, "error": err[-400:]}
    info = json.loads(next(ln for ln in out.splitlines() if ln.startswith("RESULT "))[7:])
    return {"stage": stage, "n_arrays": n, "failed": False, "wall_seconds": time.perf_counter() - t0,
            "stage_seconds": info.pop("seconds"), "peak_ram_gb": max(peak, info.pop("self_peak_gb")),
            **info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage")
    ap.add_argument("--n", type=int)
    args = ap.parse_args()
    if args.stage:
        return stage_main(args.stage, args.n)
    from model.freeze import verify_frozen
    verify_frozen()
    rows, stopped = [], None
    for n in SIZES:
        if folder(n).exists():
            shutil.rmtree(folder(n))
        size_rows = []
        for stage in STAGES:
            r = run_stage(stage, n)
            size_rows.append(r)
            print(r, flush=True)
            if r["failed"]:
                stopped = f"{n} arrays, stage {stage}: failed ({r['error'].strip()[-200:]})"
                break
        rows += size_rows
        shutil.rmtree(folder(n), ignore_errors=True)
        if stopped:
            break
        worst = max(size_rows, key=lambda r: r["peak_ram_gb"])
        if worst["peak_ram_gb"] > RAM_LIMIT_GB:
            stopped = (f"{n} arrays: peak RAM {worst['peak_ram_gb']:.1f} GB in stage "
                       f"{worst['stage']} is over {RAM_LIMIT_GB:g} GB")
            break
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "stage_e_scaling.csv", index=False)
    report(df, stopped)


def report(df, stopped):
    import make_figures as style
    import matplotlib.pyplot as plt
    ok = df[~df["failed"]]
    colour = {"simulate": style.BLUE, "features": style.ORANGE, "models": style.AQUA}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")
    for stage in STAGES:
        g = ok[ok["stage"] == stage]
        left.plot(g["n_arrays"], g["stage_seconds"], "o-", lw=2, ms=7, color=colour[stage], label=stage)
        right.plot(g["n_arrays"], g["peak_ram_gb"], "o-", lw=2, ms=7, color=colour[stage], label=stage)
    right.axhline(RAM_LIMIT_GB, color=style.INK, ls="--", lw=1, label="5 GB limit")
    for ax in (left, right):
        ax.set_xscale("log"); ax.set_xticks(SIZES, [str(s) for s in SIZES])
        ax.minorticks_off(); ax.set_xlabel("Arrays simulated (96 channels each)")
    left.set(yscale="log", ylabel="Wall time of the stage (seconds)")
    right.set(ylabel="Peak memory of the stage (GB)", ylim=(0, None))
    left.legend(loc="upper left")
    right.legend(loc="center left")
    worst = ok.loc[ok["peak_ram_gb"].idxmax()]
    top = ok["n_arrays"].max()
    total = ok[ok["n_arrays"] == top]["stage_seconds"].sum()
    save_figure(fig, "fig_scaling",
                f"**{'Nothing broke up to ' + str(top) + ' arrays' if not stopped else 'Stopped: ' + stopped}: "
                f"the three stages (RSF on one endpoint) take {total / 60:.1f} minutes at {top} arrays, nearly all in model fitting, and peak memory "
                f"never exceeds {worst['peak_ram_gb']:.1f} GB ({worst['stage']} stage).** One seed (1), "
                f"original-mix (primary) config with the number of arrays changed, any-failure "
                f"endpoint; no SD because there is one run per size. Each stage ran in its own process. "
                f"Memory is the larger of the stage's own peak and the summed memory of the stage and its "
                f"worker processes (an upper bound). Left: log scale. Dashed line: the 5 GB limit.")
    t = ok.assign(**{"Wall time (s)": ok["stage_seconds"].round(1), "Peak RAM (GB)": ok["peak_ram_gb"].round(2)})
    table = t.pivot(index="n_arrays", columns="stage", values=["Wall time (s)", "Peak RAM (GB)"])
    table.columns = [f"{b}: {a}" for a, b in table.columns]
    table = table[[c for s in STAGES for c in table.columns if c.startswith(s)]].reset_index()
    table = table.rename(columns={"n_arrays": "Arrays"})
    table["Arrays"] = table["Arrays"].astype(int).astype(str)
    body = "\n".join([
        "## Stage E (b): compute scaling", "",
        f"Seed {SEED}, primary config with `n_arrays` changed in memory, MacBook Air M2, 8 GB RAM. "
        "Each stage ran in its own process (simulate; features with 4 workers; models = Cox + RSF "
        "on the any-failure endpoint + baselines). Stop rule: first size with peak RAM over "
        f"{RAM_LIMIT_GB:g} GB. Peak RAM is the larger of the stage's own maximum and the summed "
        "memory of the stage and its workers (an upper bound).", "",
        to_markdown(table), "",
        f"**Result: {stopped if stopped else 'no size exceeded 5 GB or failed, so nothing broke up to ' + str(top) + ' arrays.'}**", ""])
    upsert_section(RESULTS / "SUMMARY.md", "STAGE_E_B", body, "Modelling results")
    print(body)


if __name__ == "__main__":
    main()
