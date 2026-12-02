# Reproducibility

**Hardware:** MacBook Air M2, 8 GB RAM, CPU only. **OS:** macOS 27.2 (arm64). **Python:** 3.11.11.

| Package | Simulator env (.venv) | Model env (.venv-model) |
|---|---|---|
| numpy | 2.4.6 | 2.4.6 |
| scipy | 1.17.1 | 1.17.1 |
| pandas | 3.1.2 | 2.3.3 |
| pyarrow | 26.0.1 | 26.0.1 |
| matplotlib | 3.11.2 | 3.11.2 |
| lifelines | - | 0.30.3 |
| scikit-survival | - | 0.28.0 |
| scikit-learn | - | 1.9.1 |
| pytest | 9.2.0 | 9.2.0 |

Install: python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt, then the same with .venv-model and requirements-model.txt.

**Seeds.** Reporting 1 to 5; tuning 101 to 120. Each dataset uses numpy.random.default_rng(seed) (sim/simulate.py). The train/test split (model/split.py) and the RSF use the same seed.

**Runtime per stage** (wall clock, from the saved logs):

| Step | Command | Runtime |
|---|---|---|
| Calibration | .venv/bin/python calibrate.py | not recorded |
| Simulator figures | .venv/bin/python make_figures.py | not recorded |
| Step 0 | .venv/bin/python run_step0.py | not recorded |
| Datasets | .venv/bin/python run_datasets.py | not recorded |
| Strong control | .venv-model/bin/python run_strong_control.py | not recorded |
| Stage A | .venv-model/bin/python run_stage_a.py | not recorded (feature extraction 156 s) |
| Stage B | .venv-model/bin/python run_stage_b.py | 19.8 min |
| Stage C | .venv-model/bin/python run_stage_c.py | 12.2 min |
| Stage D | .venv-model/bin/python run_stage_d.py | 10.8 min |
| Stage E (a) | .venv-model/bin/python run_stage_e.py | 43.7 min |
| Stage E (b) scaling | .venv-model/bin/python run_scaling.py | 22.6 min |
| Paper numbers | .venv-model/bin/python make_paper_numbers.py | not recorded |
| **Total** | | 109.1 min recorded (Stages B to E); the rest not recorded |

**Figures.** Simulator figures (figures/fig_*.png): make_figures.py. KM: run_stage_a.py. Time-dependent AUC, calibration, lead time: run_stage_c.py. Headline sweep: run_stage_d.py. Stress tests: run_stage_e.py. Scaling: run_scaling.py.

**Config SHA-256** (checked by Stages C to E and by the tests):

| File | SHA-256 |
|---|---|
| config_calibrated.json | e055dbae388ad68850fb2607eee607c4ba6e9d716df7f443007e97d98a7db7ab |
| config_model.json | c775ac2bd92c7d2dc9f35fecfedb4cfe502eb56c065afb13e94276753e9bcea8 |
| config_original_mix.json | f6951d323a71f540d72a9b927ec901f2ac92290e439609367a9f66fc8706fea2 |
| config_positive_control.json | 4d7469539c7742c3f1fdda07b1676fd754bdbd8b4ae23331770db88290558d51 |
| config_positive_control_strong.json | a21c9c470018d34a7b0b79c8046e9e173b8d9119d9aa2b249db9608c2ddd1cb3 |
