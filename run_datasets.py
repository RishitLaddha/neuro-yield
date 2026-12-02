"""Write the Stage B datasets. Needs run_step0.py first.

Run in the simulator environment:   .venv/bin/python run_datasets.py

  data/seed_{s}/original_mix/       primary config
  data/seed_{s}/positive_control/   positive control: no abrupt failures, all encapsulation
"""
import json
from pathlib import Path

from model.paths import CONFIG_FILES, POSITIVE_CONTROL, PRIMARY, dataset_dir
from sim.config import Config
from sim.simulate import generate, save

CONTROL_CHANGES = {"abrupt_hazard_scale": 0.0, "channel_abrupt_rate": 0.0,
                   "w_encapsulation": 1.0, "w_insulation_leak": 0.0, "w_neural_loss": 0.0}


def main() -> None:
    raw = json.loads(Path(CONFIG_FILES[PRIMARY]).read_text())  # keeps every source string
    for name, value in CONTROL_CHANGES.items():
        raw[name]["value"] = value
        raw[name]["source"] = "assumed: positive control setting (not a literature value)"
    Path(CONFIG_FILES[POSITIVE_CONTROL]).write_text(json.dumps(raw, indent=2) + "\n")

    for name in (PRIMARY, POSITIVE_CONTROL):
        cfg = Config.load(CONFIG_FILES[name])
        for seed in cfg.eval_seeds:
            result = generate(cfg, seed)
            if name == POSITIVE_CONTROL:
                assert set(result.channels["event_type"]) <= {"slow", "censored"}
                assert set(result.channels["mechanism"]) == {"encapsulation"}
            save(result, dataset_dir(name, seed))
            print(f"{name} seed {seed} -> {dataset_dir(name, seed)}", flush=True)


if __name__ == "__main__":
    main()
