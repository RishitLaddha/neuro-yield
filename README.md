# neuro-yield: can early impedance predict Utah-array channel failure?

**Question.** Can a model fitted to each channel's first 30 days of 1 kHz impedance predict
which Utah-array channels fail between day 30 and day 365, better than an impedance
threshold? **All data here are simulated.** The simulator is calibrated to published
array-level outcomes (Barrese et al. 2013; Sponheim et al. 2021) and to Barrese's impedance
values. **Result: no useful gain for any failure.** On the primary config, Uno C is
0.509 +/- 0.011 for a Cox model and 0.509 +/- 0.006 for a random survival forest (RSF),
against 0.498 +/- 0.005 for a continuous impedance threshold (5 seeds, 0.5 = chance). There
is a small signal for slow failure only: Cox Uno C 0.543 +/- 0.010 against 0.502 +/- 0.013.
These numbers depend on unsourced assumptions about how strongly early impedance is linked
to failure, so they are not evidence about real arrays.

This repository accompanies the idea paper "An Impedance-Drift Model Predicting Electrode
Channel Yield Over Implant Lifetime".

## Repository structure

| Path | Contents |
|---|---|
| `sim/` | The simulator: `config.py` (parameters with unit and source), `simulate.py` (generation and saving) |
| `model/` | Modelling package: features, labels, split, preprocessing, models, oracle (diagnostic), monitor, paths, freeze check, report helpers |
| `tests/` | `test_sim.py` (simulator), `test_model.py` (leakage, split, controls, metrics) |
| `config_*.json` | Frozen configs: `original_mix` (primary), `calibrated` (sensitivity), `positive_control`, `positive_control_strong`, `model` (fixed threshold band) |
| `calibrate.py` | Calibration check against the published targets |
| `make_figures.py` | Simulator figures in `figures/` |
| `run_step0.py` | Datasets for the calibrated config, the original-mix config and its calibration check, window events |
| `run_datasets.py` | Datasets for the primary config and the positive control |
| `run_strong_control.py` | Strong positive control: gamma search and datasets |
| `run_stage_a.py` ... `run_stage_e.py` | Modelling stages A to E (section "Reproduce everything") |
| `run_scaling.py` | Stage E (b): compute scaling |
| `make_paper_numbers.py` | Writes `results/PAPER_NUMBERS.md` from the saved results |
| `results/` | Calibration tables and logs; `results/model/` holds every modelling table (CSV) and `SUMMARY.md`; `results/placeholder_run/` is an earlier pipeline check on placeholder values (not reported) |
| `figures/` | Simulator figures (PNG); `figures/model/` holds the modelling figures (PNG and PDF) and `captions.md` |
| `METHODS_SPEC.md` | Every equation, symbol and parameter with unit and source |
| `REPRODUCIBILITY.md` | One-page summary of versions, seeds, hardware, runtimes and hashes |
| `requirements.txt`, `requirements-model.txt` | Pinned direct dependencies of the two environments |
| `data/` | Not committed. Simulated datasets, regenerated from the seeds |

## Setup

Python 3.11 (tested with 3.11.11 on macOS, Apple M2). There are **two environments**: the
simulator uses pandas 3.1.2, and lifelines (used by the models) needs pandas below 3.
numpy, scipy and pyarrow have the same versions in both, and the simulator gives identical
output in either (checked for two configs and two seeds).

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3.11 -m venv .venv-model && .venv-model/bin/pip install -r requirements-model.txt
```

## Reproduce everything

Run from the repository root, in this order. Runtimes are wall-clock times from the saved
logs on a MacBook Air M2 with 8 GB RAM (CPU only). "Not recorded" means the original run
did not log a time.

| # | Command | Writes | Runtime |
|---|---|---|---|
| 1 | `.venv/bin/python calibrate.py` | `results/calibration_*` and the calibration tables in this README | not recorded |
| 2 | `.venv/bin/python make_figures.py` | `figures/fig_*.png` | not recorded |
| 3 | `.venv/bin/python run_step0.py` | `config_original_mix.json`, `data/seed_{s}/`, `results/calibration_original_mix.md`, `results/window_events*` | not recorded |
| 4 | `.venv/bin/python run_datasets.py` | `config_positive_control.json`, `data/seed_{s}/original_mix/` and `positive_control/` | not recorded |
| 5 | `.venv-model/bin/python run_strong_control.py` | `config_positive_control_strong.json`, `data/seed_{s}/positive_control_strong/` | not recorded |
| 6 | `.venv-model/bin/python run_stage_a.py` | Stage A tables, KM figure | not recorded (feature extraction alone: 156 s over 10 datasets) |
| 7 | `.venv-model/bin/python run_stage_b.py` | Stage B tables (models, controls) | 19.8 min |
| 8 | `.venv-model/bin/python run_stage_c.py` | Stage C tables and three figures | 12.2 min |
| 9 | `.venv-model/bin/python run_stage_d.py` | Stage D grid table and figure | 10.8 min |
| 10 | `.venv-model/bin/python run_stage_e.py` | Stage E stress tables and figure | 43.7 min |
| 11 | `.venv-model/bin/python run_scaling.py` (after step 10) | Scaling table and figure | 22.6 min |
| 12 | `.venv-model/bin/python make_paper_numbers.py` | `results/PAPER_NUMBERS.md` | not recorded |

Steps 3 to 5 rewrite three config files from the calibrated one. They should come out
byte-identical, and steps 8 to 11 stop if any config hash differs. `run_stage_d.py
--time-only` and `run_stage_e.py --time-only` print a runtime estimate without running the
stage. Recorded total for steps 7 to 11: 109.1 min.

### Figures

| Figure | Command | Source data |
|---|---|---|
| `figures/fig_trajectories.png`, `fig_array_survival.png`, `fig_amplitude.png`, `fig_yield.png` | `.venv/bin/python make_figures.py` | Simulated in memory from `config_calibrated.json`, seeds 1 to 5 |
| `figures/model/fig_km_cumulative_incidence.{png,pdf}` | `.venv-model/bin/python run_stage_a.py` | `data/seed_{s}/original_mix/`; curves in `results/model/stage_a_curves_*.csv` |
| `figures/model/fig_time_dependent_auc.{png,pdf}` | `.venv-model/bin/python run_stage_c.py` | `results/model/stage_c_discrimination_per_seed.csv` |
| `figures/model/fig_calibration.{png,pdf}` | `.venv-model/bin/python run_stage_c.py` | `results/model/stage_c_calibration_deciles_per_seed.csv` |
| `figures/model/fig_lead_time_sensitivity.{png,pdf}` | `.venv-model/bin/python run_stage_c.py` | `results/model/stage_c_lead_time_per_seed.csv` |
| `figures/model/fig_headline_sweep.{png,pdf}` | `.venv-model/bin/python run_stage_d.py` | `results/model/stage_d_grid_per_seed.csv` (RSF point: `stage_c_discrimination_per_seed.csv`) |
| `figures/model/fig_stress_tests.{png,pdf}` | `.venv-model/bin/python run_stage_e.py` | `results/model/stage_e_stress_per_seed.csv` (30-day point: Stage C) |
| `figures/model/fig_scaling.{png,pdf}` | `.venv-model/bin/python run_scaling.py` | `results/model/stage_e_scaling.csv` |

Captions, with n, seeds and endpoint, are in `figures/model/captions.md`.

## Seeds, frozen configs and tests

- **Reporting seeds 1 to 5.** Every reported number is mean +/- SD over them. Nothing was
  tuned on them.
- **Tuning seeds 101 to 120.** Used only for calibration tuning and for setting the
  Barrese-derived impedance values. Seed 101 was also the development seed for choosing the
  curve-fit solver settings (convergence and parameter recovery only).
- Seeds are set once per dataset with `numpy.random.default_rng(seed)` in `sim/simulate.py`.
  The train/test split uses the same seed (`model/split.py`), as does the RSF.
- **Frozen configs (SHA-256, also in `results/model/config_hashes.json`):**

| File | SHA-256 |
|---|---|
| `config_calibrated.json` | `e055dbae388ad68850fb2607eee607c4ba6e9d716df7f443007e97d98a7db7ab` |
| `config_model.json` | `c775ac2bd92c7d2dc9f35fecfedb4cfe502eb56c065afb13e94276753e9bcea8` |
| `config_original_mix.json` | `f6951d323a71f540d72a9b927ec901f2ac92290e439609367a9f66fc8706fea2` |
| `config_positive_control.json` | `4d7469539c7742c3f1fdda07b1676fd754bdbd8b4ae23331770db88290558d51` |
| `config_positive_control_strong.json` | `a21c9c470018d34a7b0b79c8046e9e173b8d9119d9aa2b249db9608c2ddd1cb3` |

- **Tests:** `.venv-model/bin/python -m pytest tests -q` (all tests) and
  `.venv/bin/python -m pytest tests -q` (simulator tests; the model tests are skipped there).

## Results map

| File | Holds |
|---|---|
| `results/PAPER_NUMBERS.md` | Headline numbers for the paper, one table per section, each with its source file |
| `results/model/SUMMARY.md` | Full results of every stage, with notes on each choice |
| `results/model/stage_*_per_seed.csv` | Every value for every seed |
| `results/model/stage_*_summary.csv` | Mean, SD and number of seeds |
| `results/calibration_table.md`, `results/calibration_original_mix.md` | Calibration against the published targets |
| `results/window_events.md` | Which failures happen between day 30 and day 365 |
| `METHODS_SPEC.md` | Equations and parameter table |

## Known limitations (short)

- Z0, A, tau and the leak impedance rate do not affect any failure. Only A, divided by its
  median, enters the failure process, and only for encapsulation channels.
- All results are conditional on how strongly early impedance is linked to failure
  (`encap_gamma` and the encapsulation share). Neither has a published source.
- The long-term impedance slope is not reproduced: -0.126 (primary) and -0.096
  (calibrated) against -0.23 kOhm/day.
- Open channels are not a separate failure cause. The broken-wire hazard already
  represents an open circuit, and a broken channel has no later readings.
- Spike amplitude starts at Barrese's 1-month mean (104 uV) at day 0, so the rise from 69 uV
  in week 1 is missing.
- Viability here is SNR >= 1.5 (Sponheim). Barrese uses peak-to-peak amplitude >= 40 uV,
  noise < 150 uV and SNR > 1.
- The calibration targets cannot tell the original and calibrated mechanism mixes apart.
- Abrupt array failures (more than half of failures after day 30) are independent of
  impedance by design.

The detailed list is under "Detailed limitations" below.

## References

- J. C. Barrese et al., "Failure mode analysis of silicon-based intracortical
  microelectrode arrays in non-human primates," *J. Neural Eng.*, vol. 10, no. 6, 2013,
  Art. 066014 (author manuscript nihms764578).
- C. Sponheim et al., "Longevity and reliability of chronic unit recordings using the
  Utah, intracortical multi-electrode arrays," *J. Neural Eng.*, vol. 18, no. 6, 2021,
  Art. 066044.
- Chen et al. 2023, *J. Neural Eng.* 20:036039, Sec. 3.6. The paper gives counts of
  channels above 3000 kOhm: monkey L 22/1024 (day 88) to 98/1024 (day 727), monkey A 6/1024
  (day 33) to 34/1024 (day 386). **About 3 to 4% per year is our calculation**, not a figure
  stated in the paper. Above 3000 kOhm as nonfunctional is the authors' stated assumption,
  and their electrode tips were iridium oxide.
- Bjånes et al. 2025, *Acta Biomater.* 198:188-206, doi:10.1016/j.actbio.2025.02.030.

## License

MIT. See `LICENSE`.

---

# Technical detail

The sections below are the full technical notes on the simulator, its calibration and the
modelling choices. `METHODS_SPEC.md` gives the same content as equations.

## What the simulator does

It creates 200 Utah arrays with 96 channels each and follows them from day 0 to day 2200.
It is deliberately messier than the model it will be used to test, because published
failures do not follow one simple impedance equation.

**Arrays.** Each array has:
- a risk of sudden total failure (connector, mechanical, infection), high after surgery
  and low later. It kills every channel still alive on one day (`abrupt_array`) and is
  independent of impedance.
- a hidden shared frailty that speeds up or slows down signal loss on all its channels.
- a planned follow-up time. An array still working at that point is censored.

**Channels.** Each channel has exactly one hidden mechanism:

| Mechanism | Impedance | Spike amplitude | Visible in the first 30 days? |
|---|---|---|---|
| `encapsulation` | Rises, then levels off: Z0 + A(1 - exp(-t/tau)) | Falls faster when A is larger | Partly, through A |
| `insulation_leak` | Same early rise, then a slow decline after a hidden onset `t_leak` | Falls after the onset; noise falls faster too | Rarely: 4.3% of leaks start by day 30 in the final config |
| `neural_loss` | Same early rise, then level | Falls for reasons unrelated to impedance | No |

Z0, A and tau have **the same distributions for all three mechanisms**, so early impedance
cannot show which mechanism a channel has. Any channel can also die from a broken wire
(`abrupt_channel`).

**Signal, noise and slow failure.** SNR = amplitude / noise. A channel fails slowly
(`slow`) at the second consecutive reading with SNR below 1.5. Failure is permanent. The
thermal-noise equation is **not** used to generate noise. It is an assumption of the
assigned model.

**Impedance readings.** Every 3 days up to day 30, then weekly. Readings include slow
biological wander, 10% measurement noise (assumed) and 1% outliers. The wander is a
bounded random process that stands in for the sigma*W(t) term. The values of Z0, A and tau
are described under [Impedance values](#impedance-values).

**Array failure.** An array has failed completely when it fails abruptly, or when fewer
than 5% of its 96 channels are viable (`slow_yield`, 4 channels or fewer). This
approximates the definition in Barrese et al.

**Timing rules**
- Abrupt failure on day *d*: the last reading is before day *d*.
- Slow failure on day *d*: the day-*d* reading is kept, because it confirms the failure.
- After a `slow_yield` failure, the few remaining channels are censored that day
  (`censor_reason = array_retired`).
- Same-day ties: array level, abrupt > yield > censoring; channel level, abrupt array >
  broken wire > slow.

## Calibration targets

A target passes when the mean over 5 seeds is within 30% of the published value. Targets
are never changed to make them pass. The two definition changes below correct how the
published numbers were interpreted.

| Target | How it is computed |
|---|---|
| T1a | Plain median and mean recording duration over **all** arrays (to failure or censoring) |
| T1b | Plain median and mean failure day over the arrays that failed |
| T2a, T2b | Failed arrays / all arrays; abrupt array failures / failed arrays |
| T3a, T3b | Arrays with at least 40% of 96 channels at SNR >= 1.5 / arrays in the denominator, at the scheduled reading nearest days 365 and 1095 (days 366 and 1094) |
| C1, C2 | Mean amplitude over readings with SNR >= 1.5, near days 30 and 2098, with censoring turned off. Not used in tuning |

T1 to T3 use the normal, censored run.

### Correction 1: T1 (made before any tuning)

The brief compared 182 (median) and 387 (mean) days with failed arrays only. In Barrese
et al., those numbers are the recording duration of **all 78** arrays. The 62 failed
arrays have a median of 133 and a mean of 332 days. The other 16 were stopped for
experimental reasons (9 arrays, mean 486 days) or still active (7 arrays, mean 753 days).
The means agree: (62 x 332 + 9 x 486 + 7 x 753) / 78 = 387.6. T1a and T1b use these
figures. The brief's version is shown in the table as an information row, with no
pass/fail. These figures are verified against the author manuscript of Barrese et al.
(Table 1, Sec. 4.2).

### Correction 2: the T3 denominator (made after tuning round 1)

**Source and rule:** the Fig. 3 caption of Sponheim et al. 2021 (PMC8981395, figure F3).
Arrays with no recording in a time window are skipped. Arrays that stopped because of
hardware failure, medical reasons or study end are excluded after their last recording.
Arrays that faded out from signal loss stay in the count. This is a summary, not a
quotation, and the caption was not read while the simulator was being built.

**ASSUMPTION: our mapping.** The caption does not mention the simulator's event types.
Treating `abrupt_array` as the caption's "hardware failure" is our assumption, as are the
other two matches in the table.

| Rule in the caption | In the simulator (`in_t3_denominator` in `calibrate.py`) |
|---|---|
| No recording in the window: skipped | Never needed while an array is being recorded, because every such array has a reading on every scheduled day (tested) |
| Hardware failure, medical reasons, study end: excluded after the last recording | `abrupt_array` and `censored` arrays leave both numerator and denominator after their last reading |
| Faded out from signal loss: stays in the count | `slow_yield` arrays stay in the denominator for good and count as below threshold |

Three approximations remain:
- T3 uses one reading day, not a time window.
- Every `slow_yield` array counts as signal loss, even if broken wires caused some of its
  channel failures.
- An array that was already below 40% but then failed abruptly is excluded from that point.

The old version used the uncensored run and divided by all 200 arrays, so abrupt failures
counted as below threshold. Four unit tests cover the new rule. One compares the result
with values worked out by hand for five small arrays.

## Calibration result

Final config, mean +/- SD over seeds 1 to 5:

<!-- CALIBRATION:START -->
| Target | Source | Published | Simulated (mean +/- SD) | Relative error | Result |
|---|---|---|---|---|---|
| T1a median recording duration, all arrays (days) | Barrese 2013 | 182.0 | 201.6 +/- 24.3 | +10.8% | PASS |
| T1a mean recording duration, all arrays (days) | Barrese 2013 | 387.0 | 398.0 +/- 26.2 | +2.8% | PASS |
| T1b median time to failure, failed arrays (days) | Barrese 2013 | 133.0 | 116.4 +/- 22.8 | -12.5% | PASS |
| T1b mean time to failure, failed arrays (days) | Barrese 2013 | 332.0 | 273.9 +/- 24.7 | -17.5% | PASS |
| T2a fraction of arrays failing completely | Barrese 2013 | 0.795 | 0.739 +/- 0.018 | -7.0% | PASS |
| T2b abrupt fraction of complete failures | Barrese 2013 | 0.726 | 0.793 +/- 0.028 | +9.3% | PASS |
| T3a arrays with >=40% good channels, day 365 | Sponheim 2021 | 0.500 | 0.614 +/- 0.053 | +22.7% | PASS |
| T3b arrays with >=40% good channels, day 1095 | Sponheim 2021 | 0.100 | 0.082 +/- 0.046 | -17.9% | PASS |
| C1 mean viable-channel amplitude, day 30 (uV) | Barrese 2013 | 104.0 | 99.2 +/- 0.6 | -4.6% | PASS |
| C2 mean viable-channel amplitude, day 2098 (uV) | Barrese 2013 | 48.0 | 38.0 +/- 3.8 | -20.9% | PASS |
| Z1 mean impedance, all measured channels, day 14 (kOhm) | Barrese 2013, Sec. 4.6.1 | 755.0 | 751.1 +/- 6.3 | -0.5% | PASS |
| Z2 slope of impedance, all measured channels, days 150-2000 (kOhm/day) | Barrese 2013, Sec. 4.6.1, Fig. 9/13 | -0.230 | -0.096 +/- 0.005 | -58.2% | FAIL |
| INFO brief's original T1: median, failed arrays only (days) | Brief (see README) | 182.0 | 116.4 +/- 22.8 | -36.0% | info only |
| INFO brief's original T1: mean, failed arrays only (days) | Brief (see README) | 387.0 | 273.9 +/- 24.7 | -29.2% | info only |
<!-- CALIBRATION:END -->

**11 of 12 values pass.** The eight T1 to T3 values, both amplitude checks and the day-14
impedance pass. **The long-term impedance slope fails** (see
[Impedance values](#impedance-values)). The pass rule uses the 5-seed mean. For the first
ten values, how many seeds pass individually matters too:

| Value | Seeds passing on their own (of 5) |
|---|---|
| T1a median, T1a mean, T1b mean, T2a, T2b, C1, C2 | 5 |
| T1b median, T3a | 4 |
| **T3b (day 1095)** | **2.** Seed values are 0.075, 0.091, 0.041, 0.048 and 0.156 |

**T3b passes on average, but not reliably.** Only 42 to 53 arrays per seed are still in
the denominator at day 1095. Describe it as "consistent with the target, but imprecise",
not as a close match.

The score was 0.053 on the 20 tuning seeds and 0.156 on seeds 1 to 5. Some gap is
expected, because the reporting score uses 5 seeds instead of 20 and those seeds were not
used for fitting. The seeds 1 to 5 result is the one to report. With the round-1 config
and the corrected T3 rule, the score on seeds 101-120 was 0.505.

| Knob | Before the search | Final |
|---|---|---|
| `abrupt_hazard_scale` | 1.0 | 1.039 |
| `amp_decay_scale` | 1.2 | 1.378 |
| `leak_onset_median_days` | 240 | 118 |
| Mechanism mix: encapsulation / leak / neural | 0.30 / 0.40 / 0.30 | 0.451 / 0.314 / 0.235 |

## Impedance values

**Source:** Barrese et al. 2013, *J Neural Eng* 10:066014 (author manuscript nihms764578):
Rhesus monkeys, Utah arrays, 1 kHz, 26 arrays, 29,280 points. Every changed field has a
`source` string in the three config files. The same values are used in the calibrated,
original-mix and positive-control configs.

| Parameter | Old | New | Basis |
|---|---|---|---|
| `z0_median_kohm` | 200 | 276 | Population **mean** Z0 of 305 kOhm: the pre-implant mean from manufacturer values (Sec. 4.6.1), used as a day-0 proxy |
| `z0_channel_sd` | 0.35 | 0.40 | Assumed. With `z0_array_sd` = 0.2 the total log-SD is 0.45 |
| `a_median_kohm` | 300 | 395 | Mean impedance of 755 kOhm near day 14, a 2.48x rise within 2 weeks (Sec. 4.6.1). Set on tuning seeds |
| `tau_median_days` | 12 | 3 | Derived from the Fig. 10 caption: about three-fold rise in the first ten days. The caption fixes tau only loosely |
| `leak_z_rate` | 0.0015 | 0.003 | Assumed. Tuned towards the long-term slope |
| `a_sd`, `tau_sd`, measurement noise | unchanged | | Assumed |

**New calibration checks** use the mean over all measured channels on arrays still being
recorded, including channels that are no longer viable. Failed channels have no readings
in a normal run, so these checks regenerate the same random world with the SNR threshold
at 0 and cut each array at its normal end day (tested). Channels with a broken wire stop
at the break. The day-14 value uses the day-15 reading, the nearest scheduled day. The
slope is a least-squares line through all readings from days 150 to 2000. **This is our
interpretation of the Fig. 9/13 regression.**

**The slope target is not reached.**

| Config | Simulated slope (kOhm/day) | Published | Error |
|---|---|---|---|
| Original mix (primary) | -0.126 +/- 0.006 | -0.23 | -45% |
| Calibrated | -0.096 +/- 0.005 | -0.23 | -58% |

Only insulation-leak channels decline, towards 30% of their earlier impedance. That limits
how far the population mean can fall. In the one tuning round (seeds 101-120, primary
config, about 3 minutes of runs), changing `leak_z_rate` alone gave at best -0.13.
Also delaying leak onset gave at best -0.15, still a fail (a pass needs -0.161 or
steeper). Onset was left at 118 days: onset 180 raised the old-target score from 0.058 to
0.092 and doubled the T3a error for a slope of only -0.144. Weighting every day equally
instead of every reading gives a shallower slope. A closer fit would need decline on more
channels or a lower floor, which is a change to the model.

**The swap changed no outcome.** Z0, A and tau do not affect failure (A enters only as
A / median A), and `leak_z_rate` changes impedance only. For the calibrated, original-mix
and positive-control data on seeds 1 to 5, every failure day, event type and mechanism is
identical to the earlier run. The first ten calibration values are also identical. The
earlier run on placeholder values was a pipeline check, kept in
`results/placeholder_run/`.

## Tuning history

| Step | T3 rule | What happened |
|---|---|---|
| Hand tuning | Old | Set the abrupt-hazard shape, frailty, and equal background decline rates for amplitude and noise, using seeds 101-103. The size of the background decline was chosen against C2 |
| Round 1 search | Old | 4 knobs, seeds 101-103, 73 evaluations, 119 s. Score 0.249 -> 0.209. On seeds 1-5 the score was 0.426, and T3a (0.321) and T3b (0.059) failed. Saved in `results/round1/` |
| Overfitting check | Old | The round-1 config scored 0.299 on seeds 101-120, against 0.209 on the 3 seeds it was tuned on. Tuning was partly fitting noise, so later steps used 20 seeds |
| Abandoned second search | Old | More hand changes and a new search were started, then **stopped before giving a result** when the T3 error was found. The hand changes were undone |
| Re-score, no tuning | Corrected | Round-1 config on seeds 101-120: score 0.505. **T3a = 0.719 (+44%) and T3b = 0.148 (+48%), both FAIL.** Every other target passed. Saved in `results/rescore_round1_20seeds/` |
| Round 2 search | Corrected | One search from the round-1 starting values on seeds 101-120, limited to 40 minutes. Run because T3 still failed. It converged after 107 evaluations in 1154 s (19 min). Score 0.510 -> 0.053. On seeds 1-5 the score is 0.156 and every target passes. **Final.** See `results/tuning_log.csv` and `results/tuning_round2_stdout.txt` |
| Impedance swap | Not applicable | New sourced impedance values. One round on seeds 101-120 for `a_median_kohm` and the long-term slope. The slope target still fails |

The four knobs are the abrupt hazard scale, the amplitude decay scale, the median leak
onset and the mechanism mix. The search moves the encapsulation weight and rescales the
other two weights in proportion, so the mix counts as one knob.

**Seeds 1 to 5 are not completely untouched.** They were scored after round 1, and that
result prompted the overfitting check and the move to 20 tuning seeds. No parameter was
fitted to them.

`--tune` repeats round 2. It does not repeat round 1, which used the old T3 rule and 3
seeds. The round-1 config, log and results are saved instead.

## Modelling

**Question:** can a model fitted to each channel's first 30 days of impedance predict which
channels fail between day 30 and day 365, better than a fixed impedance threshold?
Progress: Step 0 and Stages A to E are done on the sourced impedance values. Results
are in `results/model/SUMMARY.md`. **All configs were frozen before Stage C**; their SHA-256 hashes are in `SUMMARY.md` and
`results/model/config_hashes.json`, and Stage C checks them before running.
The headline number is the **any-failure** endpoint.

**The primary config is `config_original_mix.json`** (0.30 / 0.40 / 0.30 mix), and
`config_calibrated.json` is the sensitivity config. Both pass the same 11 of 12 calibration
values. Stages A and B report both.

Modelling has its own environment. lifelines needs pandas below 3, and the simulator uses
pandas 3.1.2. numpy, scipy and pyarrow have the same versions in both. Simulator output was
compared for both configs on seeds 1 and 4 (on the earlier impedance values), and was
identical.

Run commands are in "Reproduce everything" above.

**Data.** Model code reads only folders inside `data/seed_{s}/` and raises an error for
any other folder. Every read names its config:

| Config | Folder |
|---|---|
| Calibrated | `data/seed_{s}/` |
| Original mix (primary) | `data/seed_{s}/original_mix/` |
| Positive control (`encap_gamma` = 1) | `data/seed_{s}/positive_control/` |
| Strong positive control (`encap_gamma` = 10) | `data/seed_{s}/positive_control_strong/` |

Each folder has `observables/` and `truth/`, plus `features/` for saved feature tables.

**Channels and endpoints.** The landmark set is every channel with `end_day` > 30. Time
starts at day 30 and follow-up ends at day 365.
- **Primary:** any failure.
- **Secondary:** the secondary endpoint models the cause-specific hazard of slow failure;
  abrupt failures are competing events and are censored.

**Features.** `model/features.py` reads only `day <= W`, using a pyarrow filter, and stops
with an error if a landmark channel is missing a scheduled reading. The fit of
Z0 + A(1 - exp(-t/tau)) uses these settings:

| Setting | Value |
|---|---|
| Loss | `soft_l1`, `f_scale` = 1 kOhm (scipy default), `x_scale = "jac"` |
| Bounds | Z0 >= 1 kOhm, \|A\| <= 5 x the channel's observed range, tau 1 to 365 days |
| Failed fit | scipy reports no convergence. All 4 features are set to the train-set medians |
| `tau_at_bound` | tau_hat within 1% of either bound |

`f_scale` and `x_scale` were chosen on seed 101 (60 arrays), using only convergence and
parameter recovery. All six combinations tried gave similar recovery. The choice used no
outcomes and no reporting seeds. `f_scale` was not tied to the 10% measurement noise,
because that would give the model knowledge of the simulator.

**Preparing the features.** Every step is fitted on train arrays only, in this order:
1. Fill failed fits with train medians.
2. Clip A_hat and dZdt_early at the train 0.5th and 99.5th percentiles.
3. Take logs of Z0_hat and tau_hat.
4. Standardise.

**Models (fixed in advance, not tuned).**

| Model | Settings |
|---|---|
| Cox | lifelines, with standard errors robust to clustering by array. A 0.01 penalizer is used only if the fit does not converge without it |
| RSF | scikit-survival, 200 trees, at least 50 channels per leaf, `max_features="sqrt"` |
| Band, percentile | Distance (log scale) of the day-30 reading outside the train 2.5th to 97.5th percentile band; 0 inside |
| Band, fixed | The same score for the band 50 to 3000 kOhm (`config_model.json`). 50 is adapted from Barrese Fig. 13, a population-level "shunted to ground" value used here per channel. 3000 is from Chen et al. 2023, *J Neural Eng* 20:036039, Sec. 3.6, where above 3000 kOhm is the authors' stated assumption for a nonfunctional channel (their electrode tips were iridium oxide) |
| Continuous | \|log Z_day30 - log(train median Z_day30)\|. No ties |

**Oracle (diagnostic only, never reported as a model).** `model/oracle.py` fits Cox to
the true latent Z0, A and tau, to show how much signal perfect early-curve knowledge
would give. A test checks that only `run_stage_b.py` and `run_strong_control.py` import it.
On the positive control,
the fitted-feature Cox C must be within 0.05 of the oracle C, and both must have
mean - 2 SD above 0.5. Otherwise Stage B stops.

**Strong positive control.** `encap_gamma` was raised to 3, then 10, until the mean oracle
C on seeds 1 to 5 reached 0.80 (0.797 at 3, 0.908 at 10). It shows only that the pipeline
can reach a high C when the impedance-failure link is strong. It does not describe real
arrays.

**Proportional-hazards check.** This uses an unclustered Cox fit, which has the same
coefficients. With `cluster_col` set, lifelines 0.30.3 scales the residuals with the
naive variance but divides by robust standard errors. On seed 101, that shrank the
log Z0 statistic from 2.14 to 0.33. The unclustered test ignores correlation within
arrays, so its p-values are approximate.

**RSF against the continuous threshold (primary config, any failure).** RSF's C is about
0.011 higher. This is statistically clear but practically negligible, because RSF's C is
only about 0.51.

**Split.** `GroupShuffleSplit` splits arrays 70/30, with `random_state` = data seed. There
are only about 50 test arrays per seed, so the effective sample size is much smaller than
the number of test channels.

## Detailed limitations

- **All results are conditional on `encap_gamma`, which has no published source.**
  Barrese's weak amplitude-impedance correlation (r = 0.0754, n = 9919, Sec. 4.6.3) is
  consistent with a weak link but does not pin its size.
- **Viability is defined differently.** Barrese counts a channel as viable if peak-to-peak
  amplitude is at least 40 uV, noise is below 150 uV and SNR is above 1. The simulator
  uses Sponheim's SNR >= 1.5.
- **The long-term impedance slope is not reproduced** (-0.126 on the primary config and
  -0.096 on the calibrated config, against -0.23 kOhm/day).
- **No separate open-channel cause.** Chen et al. 2023 (*J Neural Eng* 20:036039, Sec. 3.6)
  report counts of channels above 3000 kOhm: array L 22/1024 (day 88) to 98/1024 (day 727),
  array A 6/1024 (day 33) to 34/1024 (day 386). **We calculated about 3 to 4% per year from
  these counts; the paper does not state a yearly rate.** Treating above 3000 kOhm as
  nonfunctional is the authors' stated assumption, and their electrode tips were iridium
  oxide. An open channel was not added as a cause: the simulator's broken-wire
  hazard (`abrupt_channel`, 5e-05 per day or about 1.8% per year before array frailty) is
  already an open circuit, so a second cause would count the same failure twice. The
  existing rate was not raised. A broken channel has no later readings, so the simulator
  never shows its high impedance, and the 3000 kOhm limit cannot detect these failures.
- **The amplitude rise in the first month is missing.** Barrese reports 69 uV in week 1,
  104 uV at 1 month and 48 uV at day 2098 (Sec. 4.6.2, verified). The simulator starts at
  104 uV on day 0, so it does not show the rise from 69 uV.
- **The calibration targets cannot tell the two mechanism mixes apart.** With nothing
  retuned, the original 0.30 / 0.40 / 0.30 mix passes the same values. On seeds 1 to 5 its
  T1 to T3 score is 0.15596, against 0.15591 for the calibrated mix. On the tuning seeds
  it is 0.0577 against 0.0535 (both computed before the impedance swap, which does not
  change these targets). See `results/calibration_original_mix.md`.

- **Calibration increased the share that suits the assigned model.** The search raised
  encapsulation from 0.30 to 0.451 and lowered insulation leak from 0.40 to 0.314. That
  gives the assigned model more channels where its story is true. No source supports this
  mix, and Barrese et al. linked slow decline to insulation damage. The targets describe
  arrays, not channel mechanisms, so they cannot confirm the mix. In the final config,
  encapsulation causes 47% of slow channel failures between days 30 and 365. **Test other
  mixes, including the starting 0.30 / 0.40 / 0.30, before drawing conclusions about the
  assigned model.**
- **Many failures after day 30 cannot be predicted from impedance, by design.** On seeds
  1 to 5, 79% of channels are still being followed after day 30, and 68% of those fail by
  day 365. Of these failures, 55% are abrupt array failures, 1% are broken wires and 43%
  are slow. Abrupt failures hit whole arrays, so channels are not independent. Cluster
  by array when estimating uncertainty.
- **Most parameters have no source.** Every PLACEHOLDER or assumed value below needs a
  citation or a sensitivity analysis. Tuned values were chosen to match the targets and
  are not literature values.
- **How much early impedance can predict is partly an assumption.** It also depends on the
  encapsulation share, the spread of A and tau, and the 10% measurement noise (all
  assumed). A model's performance here is not evidence of performance on real arrays.
- **The targets come from two different groups of arrays.** Barrese (T1, T2, C1, C2) and
  Sponheim (T3) may differ in implants, animals and inclusion rules. One simulated
  population has to match both.
- **T3 at 3 years is noisy.** Few arrays remain in the denominator by then (42 to 53 of
  200 per seed), and only 2 of 5 seeds pass T3b on their own.
- **The 0.1 value at 3 years comes from the brief** and was not checked against the paper.
- **Follow-up times are simplified.** Planned follow-up is uniform from 30 to 2104 days.
  Only the 2104-day maximum is sourced. The mean follow-up of censored arrays is printed
  as a diagnostic. It is about 749 days here. The figures above imply about 603 days in
  Barrese, so censored arrays are followed for too long. This was not a target.
- **The noise trend is only partly realistic.** Background amplitude and noise fall at
  the same rate, but mechanisms also reduce amplitude. Mean viable SNR falls from 5.2 at
  day 30 to 3.2 at day 2098, while Barrese reported it roughly flat. **The simulator
  does not reproduce this finding.** It was not a target.
- **Abrupt failure is independent of everything else by design.** Real infections or
  mechanical problems might give some warning in impedance.
- **Failure is permanent.** Real channels can recover. Channels that start with a weak
  signal can also fail in the first few readings.
- **A few censored channels are not random.** Channels left on a `slow_yield` array (4 or
  fewer) are censored because the array failed, so that censoring is related to outcome.

## TODO: parameters that still need a citation or are assumed

<!-- PLACEHOLDERS:START -->
37 parameters are still PLACEHOLDERs or assumed. "Tuned" values were adjusted by hand or by the search, and still need a source or a sensitivity analysis. `followup_max_days` is sourced, but the uniform shape of follow-up is also a PLACEHOLDER.

| Parameter | Value | Unit | Source |
|---|---|---|---|
| `followup_min_days` | 30.0 | days | PLACEHOLDER, needs citation |
| `abrupt_hazard_scale` | 1.039 | x | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `abrupt_early_rate` | 0.0055 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `abrupt_early_tau_days` | 120.0 | days | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `abrupt_late_rate` | 0.0002 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `array_frailty_sd` | 0.9 | log-sd | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `channel_abrupt_rate` | 5e-05 | 1/day | PLACEHOLDER, needs citation |
| `w_encapsulation` | 0.451 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `w_insulation_leak` | 0.314 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `w_neural_loss` | 0.235 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `z0_array_sd` | 0.2 | log-sd | assumed: array-to-array part of a total log-SD of 0.45 |
| `z0_channel_sd` | 0.4 | log-sd | assumed: with z0_array_sd 0.2 this gives a total log-SD of 0.45 |
| `a_sd` | 0.5 | log-sd | assumed: no published channel-to-channel spread used |
| `tau_sd` | 0.4 | log-sd | assumed: no published channel-to-channel spread used |
| `z_wander_sd` | 0.05 | log-sd | PLACEHOLDER, needs citation |
| `z_wander_tau_days` | 30.0 | days | PLACEHOLDER, needs citation |
| `z_meas_noise_sd` | 0.1 | log-sd | assumed: 10% measurement noise (project design choice) |
| `z_outlier_min_factor` | 2.0 | x | PLACEHOLDER, needs citation |
| `z_outlier_max_factor` | 5.0 | x | PLACEHOLDER, needs citation |
| `leak_onset_median_days` | 118.0 | days | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `leak_onset_sd` | 0.8 | log-sd | PLACEHOLDER, needs citation |
| `leak_z_rate` | 0.003 | 1/day | assumed: tuned on seeds 101-120 towards the -0.23 kOhm/day slope over days 150-2000 in Barrese et al. 2013, J Neural Eng 10:066014 (author manuscript nihms764578; Rhesus, Utah, 1 kHz, 26 arrays, 29,280 points), Sec. 4.6.1, Fig. 9/13 linear fit (our interpretation of that regression). The target is NOT reached |
| `leak_z_rate_sd` | 0.4 | log-sd | PLACEHOLDER, needs citation |
| `leak_z_floor_frac` | 0.3 | fraction | PLACEHOLDER, needs citation |
| `leak_noise_rate` | 0.0003 | 1/day | PLACEHOLDER, needs citation |
| `amp_sd` | 0.5 | log-sd | PLACEHOLDER, needs citation |
| `amp_session_sd` | 0.12 | log-sd | PLACEHOLDER, needs citation |
| `amp_base_rate` | 0.00015 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `amp_decay_scale` | 1.378 | x | PLACEHOLDER, needs citation (tuned to calibration targets) |
| `encap_rate` | 0.002 | 1/day | PLACEHOLDER, needs citation |
| `encap_gamma` | 1.0 | exponent | PLACEHOLDER, needs citation |
| `leak_rate` | 0.004 | 1/day | PLACEHOLDER, needs citation |
| `neural_rate` | 0.002 | 1/day | PLACEHOLDER, needs citation |
| `rate_sd` | 0.5 | log-sd | PLACEHOLDER, needs citation |
| `noise_median_uv` | 20.0 | uV | PLACEHOLDER, needs citation |
| `noise_sd` | 0.25 | log-sd | PLACEHOLDER, needs citation |
| `noise_rate` | 0.00015 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) |
<!-- PLACEHOLDERS:END -->

## All parameters

Source labels:
- **Project brief:** a study-design choice, not a literature value.
- **Barrese / Sponheim:** a value reported for that paper.
- **PLACEHOLDER:** no citation.
- **PLACEHOLDER (tuned):** no citation, and adjusted by hand or by the search.
- **Derived from ...:** worked out from a published value; the string says how.
- **assumed:** a chosen value, with the reason.

<!-- PARAMETERS:START -->
| Parameter | Value | Unit | Source | Meaning |
|---|---|---|---|---|
| `n_arrays` | 200 | arrays | Project brief (design choice) | Number of simulated arrays |
| `n_channels` | 96 | channels | Project brief (design choice) | Recording channels per Utah array |
| `horizon_days` | 2200 | days | Project brief (design choice) | Last simulated day |
| `early_window_days` | 30 | days | Project brief (design choice) | End of the dense early schedule (and of the later model's input window) |
| `early_step_days` | 3 | days | Project brief (design choice) | Measurement interval up to early_window_days |
| `late_step_days` | 7 | days | Project brief (design choice) | Measurement interval afterwards |
| `eval_seeds` | [1, 2, 3, 4, 5] | - | Project brief (design choice) | Seeds used for the reported calibration table |
| `tuning_seeds` | [101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120] | - | Project brief (design choice) | Seeds used only while tuning, kept separate from eval_seeds |
| `followup_min_days` | 30 | days | PLACEHOLDER, needs citation | Shortest planned follow-up. Planned follow-up ~ Uniform(min, max), i.e. staggered implant dates |
| `followup_max_days` | 2104 | days | Barrese et al. 2013 | Longest recording duration reported. Only the maximum is sourced; the uniform shape is a PLACEHOLDER |
| `snr_threshold` | 1.5 | ratio | Sponheim et al. 2021 | A channel is good when SNR >= this value |
| `n_consecutive` | 2 | measurements | Project brief (design choice) | Consecutive sub-threshold measurements that make a slow failure |
| `array_fail_viable_frac` | 0.05 | fraction | Project brief (design choice) | Array fails when its viable fraction drops below this (approximates Barrese's definition) |
| `yield_good_frac` | 0.4 | fraction | Sponheim et al. 2021 | An array counts as good when at least this fraction of channels is above threshold |
| `abrupt_hazard_scale` | 1.039 | x | PLACEHOLDER, needs citation (tuned to calibration targets) | Multiplies the whole abrupt array hazard |
| `abrupt_early_rate` | 0.0055 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) | Extra abrupt hazard at day 0 (surgical/early-connector phase) |
| `abrupt_early_tau_days` | 120.0 | days | PLACEHOLDER, needs citation (tuned to calibration targets) | Decay time of the early abrupt hazard |
| `abrupt_late_rate` | 0.0002 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) | Constant later abrupt hazard |
| `array_frailty_sd` | 0.9 | log-sd | PLACEHOLDER, needs citation (tuned to calibration targets) | Array-level lognormal frailty (median 1). Multiplies mechanism decay rates and the wire-break hazard; independent of impedance and of abrupt array failure |
| `channel_abrupt_rate` | 5e-05 | 1/day | PLACEHOLDER, needs citation | Per-channel broken-wire hazard, before frailty |
| `w_encapsulation` | 0.451 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) | Share of channels with the encapsulation mechanism |
| `w_insulation_leak` | 0.314 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) | Share of channels with the insulation-leak mechanism |
| `w_neural_loss` | 0.235 | fraction | PLACEHOLDER, needs citation (tuned to calibration targets) | Share of channels with the neural-loss mechanism |
| `z0_median_kohm` | 276.0 | kOhm | Derived from Barrese et al. 2013, J Neural Eng 10:066014 (author manuscript nihms764578; Rhesus, Utah, 1 kHz, 26 arrays, 29,280 points), Sec. 4.6.1: median set so the population MEAN Z0 is 305 kOhm, the pre-implant mean (manufacturer values, used as a day-0 proxy) | Median impedance at implant |
| `z0_array_sd` | 0.2 | log-sd | assumed: array-to-array part of a total log-SD of 0.45 | Array-to-array spread of Z0 |
| `z0_channel_sd` | 0.4 | log-sd | assumed: with z0_array_sd 0.2 this gives a total log-SD of 0.45 | Channel-to-channel spread of Z0 |
| `a_median_kohm` | 395.0 | kOhm | Derived from Barrese et al. 2013, J Neural Eng 10:066014 (author manuscript nihms764578; Rhesus, Utah, 1 kHz, 26 arrays, 29,280 points), Sec. 4.6.1: median set on tuning seeds 101-120 so the mean measured impedance near day 14 is about 755 kOhm (2.48x rise within 2 weeks) | Median size A of the early impedance rise |
| `a_sd` | 0.5 | log-sd | assumed: no published channel-to-channel spread used | Spread of A |
| `tau_median_days` | 3.0 | days | Derived by the author from Barrese et al. 2013, J Neural Eng 10:066014 (author manuscript nihms764578; Rhesus, Utah, 1 kHz, 26 arrays, 29,280 points), Fig. 10 caption: about three-fold rise in the first ten days | Median time constant tau of the early rise |
| `tau_sd` | 0.4 | log-sd | assumed: no published channel-to-channel spread used | Spread of tau |
| `z_wander_sd` | 0.05 | log-sd | PLACEHOLDER, needs citation | Slow biological wander of impedance (stationary OU process on log Z; a bounded stand-in for sigma*W(t)) |
| `z_wander_tau_days` | 30.0 | days | PLACEHOLDER, needs citation | Correlation time of the wander |
| `z_meas_noise_sd` | 0.1 | log-sd | assumed: 10% measurement noise (project design choice) | Multiplicative measurement noise (~10%) |
| `z_outlier_prob` | 0.01 | probability | Project brief (design choice) | Chance that a reading is an outlier |
| `z_outlier_min_factor` | 2.0 | x | PLACEHOLDER, needs citation | Smallest outlier factor (applied up or down at random) |
| `z_outlier_max_factor` | 5.0 | x | PLACEHOLDER, needs citation | Largest outlier factor |
| `leak_onset_median_days` | 118.0 | days | PLACEHOLDER, needs citation (tuned to calibration targets) | Median leak onset t_leak |
| `leak_onset_sd` | 0.8 | log-sd | PLACEHOLDER, needs citation | Spread of t_leak (most onsets fall after day 30) |
| `leak_z_rate` | 0.003 | 1/day | assumed: tuned on seeds 101-120 towards the -0.23 kOhm/day slope over days 150-2000 in Barrese et al. 2013, J Neural Eng 10:066014 (author manuscript nihms764578; Rhesus, Utah, 1 kHz, 26 arrays, 29,280 points), Sec. 4.6.1, Fig. 9/13 linear fit (our interpretation of that regression). The target is NOT reached | Median rate of impedance decline after t_leak |
| `leak_z_rate_sd` | 0.4 | log-sd | PLACEHOLDER, needs citation | Spread of the impedance decline rate |
| `leak_z_floor_frac` | 0.3 | fraction | PLACEHOLDER, needs citation | Impedance falls towards this fraction of its pre-leak value |
| `leak_noise_rate` | 0.0003 | 1/day | PLACEHOLDER, needs citation | Extra noise decline after t_leak |
| `amp_mean_uv` | 104.0 | uV | Barrese et al. 2013 | Mean starting amplitude. Reported near day 30, used here at day 0; the gap is checked as C1 |
| `amp_sd` | 0.5 | log-sd | PLACEHOLDER, needs citation | Channel-to-channel spread of amplitude |
| `amp_session_sd` | 0.12 | log-sd | PLACEHOLDER, needs citation | Session-to-session variation of measured amplitude |
| `amp_base_rate` | 0.00015 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) | Background amplitude decline on every channel. Hand-set equal to noise_rate so SNR stays flat until a mechanism acts; its size was chosen by hand against C2 |
| `amp_decay_scale` | 1.378 | x | PLACEHOLDER, needs citation (tuned to calibration targets) | Multiplies all three mechanism-specific decay rates |
| `encap_rate` | 0.002 | 1/day | PLACEHOLDER, needs citation | Encapsulation amplitude decay when A equals its median |
| `encap_gamma` | 1.0 | exponent | PLACEHOLDER, needs citation | Strength of the A link: rate = encap_rate * (A / A_median)^gamma |
| `leak_rate` | 0.004 | 1/day | PLACEHOLDER, needs citation | Amplitude decay after t_leak (signal shunting) |
| `neural_rate` | 0.002 | 1/day | PLACEHOLDER, needs citation | Neural-loss amplitude decay, unrelated to impedance |
| `rate_sd` | 0.5 | log-sd | PLACEHOLDER, needs citation | Channel-to-channel spread of mechanism decay rates |
| `noise_median_uv` | 20.0 | uV | PLACEHOLDER, needs citation | Median noise floor at day 0 |
| `noise_sd` | 0.25 | log-sd | PLACEHOLDER, needs citation | Channel-to-channel spread of noise |
| `noise_rate` | 0.00015 | 1/day | PLACEHOLDER, needs citation (tuned to calibration targets) | Slow noise decline, hand-set equal to amp_base_rate. Only the direction (noise falls) is from Barrese |
<!-- PARAMETERS:END -->
