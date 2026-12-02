"""Strong positive control: raise encap_gamma until the oracle C reaches 0.80.

    .venv-model/bin/python run_strong_control.py

Tries gamma = 3, then 10, on seeds 1 to 5, using ONLY the oracle's mean test C. This is a
control, designed to show that the pipeline reaches a high C when the impedance-failure
link is strong. It is not a model of real arrays. Writes
config_positive_control_strong.json and data/seed_{s}/positive_control_strong/.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from model.labels import landmark_labels
from model.models import cox_risk, fit_cox, harrell_c
from model.oracle import oracle_inputs
from model.paths import (CONFIG_FILES, POSITIVE_CONTROL, STRONG_CONTROL, dataset_dir,
                         truth_dir)
from model.report import RESULTS
from model.split import train_mask
from sim.config import Config
from sim.simulate import generate, save

SEEDS = [1, 2, 3, 4, 5]
GAMMAS = [3.0, 10.0]
TARGET = 0.80


def oracle_c(dataset, seed) -> float:
    labels = landmark_labels(truth_dir(dataset))
    train = train_mask(labels["array_id"], seed)
    X = oracle_inputs(truth_dir(dataset), labels, train)
    event, t = labels["event_any"].to_numpy(), labels["time"].to_numpy(float)
    cox, _ = fit_cox(X[train], event[train], t[train])
    return harrell_c(event[~train], t[~train], cox_risk(cox, X[~train]))


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = Path(CONFIG_FILES[STRONG_CONTROL])
    rows = []
    for gamma in GAMMAS:
        raw = json.loads(Path(CONFIG_FILES[POSITIVE_CONTROL]).read_text())
        raw["encap_gamma"] = {**raw["encap_gamma"], "value": gamma, "source":
                              "assumed: strong positive control setting (not a literature value)"}
        path.write_text(json.dumps(raw, indent=2) + "\n")
        scores = []
        for seed in SEEDS:
            dataset = dataset_dir(STRONG_CONTROL, seed)
            save(generate(Config.load(path), seed), dataset)
            scores.append(oracle_c(dataset, seed))
            rows.append({"encap_gamma": gamma, "seed": seed, "value": scores[-1]})
        print(f"encap_gamma={gamma:g}: oracle C {np.mean(scores):.3f} +/- "
              f"{np.std(scores, ddof=1):.3f}", flush=True)
        pd.DataFrame(rows).to_csv(RESULTS / "stage_b_strong_control_gamma_search.csv",
                                  index=False)
        if np.mean(scores) >= TARGET:
            print(f"selected encap_gamma={gamma:g}")
            return
    raise SystemExit(f"neither gamma reached oracle C >= {TARGET}")


if __name__ == "__main__":
    main()
