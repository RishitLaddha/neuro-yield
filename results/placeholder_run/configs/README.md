# Utah-array failure simulator and calibration check

Synthetic data for the idea paper "An Impedance-Drift Model Predicting Electrode Channel
Yield Over Implant Lifetime". This folder holds the simulator, its calibration check and
the prediction models tested on the simulated data (see [Modelling](#modelling)).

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
biological wander, about 10% measurement noise and 1% outliers. The wander is a bounded
random process that stands in for the sigma*W(t) term.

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

## How to run

Run these from this folder. Setup is needed once.

| Task | Command |
|---|---|
| Set up | `python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt` |
| Run the tests | `.venv/bin/python -m pytest tests -q` |
| Check calibration (saved config, seeds 1-5) | `.venv/bin/python calibrate.py` |
| Repeat the final search (overwrites `config_calibrated.json`) | `.venv/bin/python calibrate.py --tune --max-evals 200 --time-budget-min 40` |
| Draw the figures | `.venv/bin/python make_figures.py` |
| Write one dataset | `.venv/bin/python -m sim.simulate --config config_calibrated.json --seed 1 --out data/seed_1` |

All randomness comes from `numpy.random.default_rng(seed)`. The same seed, config and
library versions (`requirements.txt`) give identical output, and a test checks this. The
search also has a time limit, so a slower computer could stop it earlier.

## Output files

| File | Contents |
|---|---|
| `data/seed_{s}/observables/measurements.parquet` | **The only file a model may use as input:** array_id, channel_id, day, Z_meas_kohm |
| `data/seed_{s}/truth/channels_truth.parquet` | Mechanism, failure day, event type, censoring, all latent channel parameters |
| `data/seed_{s}/truth/arrays_truth.parquet` | Array outcome, follow-up, frailty. The `latent_*_day` columns can hold events after censoring |
| `data/seed_{s}/truth/trajectories_truth.parquet` | Amplitude, noise and SNR at each reading |
| `data/old_single_run/` | The earlier single dataset, identical to `data/seed_1/`. Not used: model code refuses to read it |
| `config_calibrated.json` | Every parameter with its value, unit, source and meaning, plus both seed lists |
| `results/` | Calibration tables, per-seed values, search logs and the saved earlier rounds |

**For the modelling step:** failure labels come from the truth files, but no truth column
may be used as a feature. The day-30 analysis should include only channels whose `end_day`
is after day 30. Train/test splits should keep whole arrays together, because channels on
one array share frailty.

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
pass/fail. These figures were confirmed from search-result excerpts, not by reading the
full paper, so check them against the paper before citing them.

### Correction 2: the T3 denominator (made after tuning round 1)

**Source and rule:** Rule follows Sponheim et al. (2021), Fig. 3 caption: arrays with no
recording in a time window are skipped; arrays that stopped because of hardware failure,
medical reasons or study end are excluded after their last recording; arrays that faded
out from signal loss stay in the count. (PMC8981395. This is a summary supplied by the
author, not a quotation. The caption was not checked independently while building the
simulator, because PMC blocked automated access.)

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
| INFO brief's original T1: median, failed arrays only (days) | Brief (see README) | 182.0 | 116.4 +/- 22.8 | -36.0% | info only |
| INFO brief's original T1: mean, failed arrays only (days) | Brief (see README) | 387.0 | 273.9 +/- 24.7 | -29.2% | info only |
<!-- CALIBRATION:END -->

**All ten values pass: the eight T1 to T3 values and the two amplitude checks.** The pass
rule uses the 5-seed mean. How many seeds pass individually matters too:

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

## Tuning history

All tuning used seeds that are separate from the reporting seeds (1 to 5). The score is
the sum of squared relative errors over the eight T1 to T3 values. Lower is better.
Scores under the old and corrected T3 rules cannot be compared with each other.

| Step | T3 rule | What happened |
|---|---|---|
| Hand tuning | Old | Set the abrupt-hazard shape, frailty, and equal background decline rates for amplitude and noise, using seeds 101-103. The size of the background decline was chosen against C2 |
| Round 1 search | Old | 4 knobs, seeds 101-103, 73 evaluations, 119 s. Score 0.249 -> 0.209. On seeds 1-5 the score was 0.426, and T3a (0.321) and T3b (0.059) failed. Saved in `results/round1/` |
| Overfitting check | Old | The round-1 config scored 0.299 on seeds 101-120, against 0.209 on the 3 seeds it was tuned on. Tuning was partly fitting noise, so later steps used 20 seeds |
| Abandoned second search | Old | More hand changes and a new search were started, then **stopped before giving a result** when the T3 error was found. The hand changes were undone |
| Re-score, no tuning | Corrected | Round-1 config on seeds 101-120: score 0.505. **T3a = 0.719 (+44%) and T3b = 0.148 (+48%), both FAIL.** Every other target passed. Saved in `results/rescore_round1_20seeds/` |
| Round 2 search | Corrected | One search from the round-1 starting values on seeds 101-120, limited to 40 minutes. Run because T3 still failed. It converged after 107 evaluations in 1154 s (19 min). Score 0.510 -> 0.053. On seeds 1-5 the score is 0.156 and every target passes. **Final.** See `results/tuning_log.csv` and `results/tuning_round2_stdout.txt` |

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
Progress: Step 0, Stage A and Stage B are done. Results are in `results/model/SUMMARY.md`.

**The primary config is `config_original_mix.json`** (0.30 / 0.40 / 0.30 mix), and
`config_calibrated.json` is the sensitivity config. Both pass calibration equally well.
This applies from Stage B onwards. Stage A describes the calibrated config.

Modelling has its own environment. lifelines needs pandas below 3, and the simulator uses
pandas 3.1.2. numpy, scipy and pyarrow have the same versions in both. Simulator output was
compared for both configs on seeds 1 and 4, and was identical.

| Task | Command |
|---|---|
| Set up | `python3.11 -m venv .venv-model && .venv-model/bin/pip install -r requirements-model.txt` |
| Step 0: datasets, original-mix check, window events | `.venv/bin/python run_step0.py` |
| Stage A: labels, features, survival curves | `.venv-model/bin/python run_stage_a.py` |
| Datasets for Stage B (original mix, positive control) | `.venv/bin/python run_datasets.py` |
| Stage B: models and controls (about 16 min) | `.venv-model/bin/python run_stage_b.py` |
| Model tests | `.venv-model/bin/python -m pytest tests/test_model.py -q` |

**Data.** Model code reads only folders inside `data/seed_{s}/` and raises an error for
any other folder. Every read names its config:

| Config | Folder |
|---|---|
| Calibrated | `data/seed_{s}/` |
| Original mix (primary) | `data/seed_{s}/original_mix/` |
| Positive control | `data/seed_{s}/positive_control/` |

Each folder has `observables/` and `truth/`, plus `features/` for saved feature tables.

**Channels and endpoints.** The landmark set is every channel with `end_day` > 30. Time
starts at day 30 and follow-up ends at day 365.
- **Primary:** any failure.
- **Secondary:** slow failure. Abrupt failures are censored on their day.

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
| Threshold | Distance (log scale) of the day-30 reading from the train 2.5th to 97.5th percentile band. The fixed-band version is pending: `threshold_band_kohm` is null in `config_model.json` until there is a sourced value |

**Oracle (diagnostic only, never reported as a model).** `model/oracle.py` fits Cox to
the true latent Z0, A and tau, to show how much signal perfect early-curve knowledge
would give. A test checks that only `run_stage_b.py` imports it. On the positive control,
the fitted-feature Cox C must be within 0.05 of the oracle C, and both must have
mean - 2 SD above 0.5. Otherwise Stage B stops.

**Proportional-hazards check.** This uses an unclustered Cox fit, which has the same
coefficients. With `cluster_col` set, lifelines 0.30.3 scales the residuals with the
naive variance but divides by robust standard errors. On seed 101, that shrank the
log Z0 statistic from 2.14 to 0.33. The unclustered test ignores correlation within
arrays, so its p-values are approximate.

**Split.** `GroupShuffleSplit` splits arrays 70/30, with `random_state` = data seed. There
are only about 50 test arrays per seed, so the effective sample size is much smaller than
the number of test channels.

## Known limitations

- **The calibration targets cannot tell the two mechanism mixes apart.** With nothing
  retuned, the original 0.30 / 0.40 / 0.30 mix also passes all ten values. On seeds 1 to 5
  its score is 0.15596, against 0.15591 for the calibrated mix. On the tuning seeds it is
  0.0577 against 0.0535. See `results/calibration_original_mix.md`. Report model results
  for both mixes.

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
- **Most parameters have no source.** Every PLACEHOLDER below, including all impedance
  values, needs a citation or a sensitivity analysis. Tuned values were chosen to match
  the targets and are not literature values.
- **How much early impedance can predict is partly an assumption.** It depends on the
  encapsulation share, `encap_gamma`, the A and tau distributions, and measurement noise,
  all of which are unsourced except the 10% noise level from the brief. A later model's
  performance here is not evidence of performance on real arrays. Vary these values and
  report the results.
- **The targets come from two different groups of arrays.** Barrese (T1, T2, C1, C2) and
  Sponheim (T3) may differ in implants, animals and inclusion rules. One simulated
  population has to match both.
- **T3 at 3 years is noisy.** Few arrays remain in the denominator by then (42 to 53 of
  200 per seed), and only 2 of 5 seeds pass T3b on their own.
- **The 0.1 value at 3 years and the 104 and 48 uV amplitudes come from the brief.** They
  were not checked against the papers. Search-result excerpts did support a value near
  0.5 at 1 year.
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

## TODO: parameters that still need a citation

<!-- PLACEHOLDERS:START -->
39 parameters are PLACEHOLDERs. "Tuned" values were adjusted by hand or by the search, and still need a source or a sensitivity analysis. `followup_max_days` is sourced, but the uniform shape of follow-up is also a PLACEHOLDER.

| Parameter | Value | Unit | Tuned? |
|---|---|---|---|
| `followup_min_days` | 30.0 | days | no |
| `abrupt_hazard_scale` | 1.039 | x | yes |
| `abrupt_early_rate` | 0.0055 | 1/day | yes |
| `abrupt_early_tau_days` | 120.0 | days | yes |
| `abrupt_late_rate` | 0.0002 | 1/day | yes |
| `array_frailty_sd` | 0.9 | log-sd | yes |
| `channel_abrupt_rate` | 5e-05 | 1/day | no |
| `w_encapsulation` | 0.451 | fraction | yes |
| `w_insulation_leak` | 0.314 | fraction | yes |
| `w_neural_loss` | 0.235 | fraction | yes |
| `z0_median_kohm` | 200.0 | kOhm | no |
| `z0_array_sd` | 0.2 | log-sd | no |
| `z0_channel_sd` | 0.35 | log-sd | no |
| `a_median_kohm` | 300.0 | kOhm | no |
| `a_sd` | 0.5 | log-sd | no |
| `tau_median_days` | 12.0 | days | no |
| `tau_sd` | 0.4 | log-sd | no |
| `z_wander_sd` | 0.05 | log-sd | no |
| `z_wander_tau_days` | 30.0 | days | no |
| `z_outlier_min_factor` | 2.0 | x | no |
| `z_outlier_max_factor` | 5.0 | x | no |
| `leak_onset_median_days` | 118.0 | days | yes |
| `leak_onset_sd` | 0.8 | log-sd | no |
| `leak_z_rate` | 0.0015 | 1/day | no |
| `leak_z_rate_sd` | 0.4 | log-sd | no |
| `leak_z_floor_frac` | 0.3 | fraction | no |
| `leak_noise_rate` | 0.0003 | 1/day | no |
| `amp_sd` | 0.5 | log-sd | no |
| `amp_session_sd` | 0.12 | log-sd | no |
| `amp_base_rate` | 0.00015 | 1/day | yes |
| `amp_decay_scale` | 1.378 | x | yes |
| `encap_rate` | 0.002 | 1/day | no |
| `encap_gamma` | 1.0 | exponent | no |
| `leak_rate` | 0.004 | 1/day | no |
| `neural_rate` | 0.002 | 1/day | no |
| `rate_sd` | 0.5 | log-sd | no |
| `noise_median_uv` | 20.0 | uV | no |
| `noise_sd` | 0.25 | log-sd | no |
| `noise_rate` | 0.00015 | 1/day | yes |
<!-- PLACEHOLDERS:END -->

## All parameters

Source labels:
- **Project brief:** a study-design choice, not a literature value.
- **Barrese / Sponheim:** a value reported for that paper.
- **PLACEHOLDER:** no citation.
- **PLACEHOLDER (tuned):** no citation, and adjusted by hand or by the search.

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
| `z0_median_kohm` | 200.0 | kOhm | PLACEHOLDER, needs citation | Median impedance at implant |
| `z0_array_sd` | 0.2 | log-sd | PLACEHOLDER, needs citation | Array-to-array spread of Z0 |
| `z0_channel_sd` | 0.35 | log-sd | PLACEHOLDER, needs citation | Channel-to-channel spread of Z0 |
| `a_median_kohm` | 300.0 | kOhm | PLACEHOLDER, needs citation | Median size A of the early impedance rise |
| `a_sd` | 0.5 | log-sd | PLACEHOLDER, needs citation | Spread of A |
| `tau_median_days` | 12.0 | days | PLACEHOLDER, needs citation | Median time constant tau of the early rise |
| `tau_sd` | 0.4 | log-sd | PLACEHOLDER, needs citation | Spread of tau |
| `z_wander_sd` | 0.05 | log-sd | PLACEHOLDER, needs citation | Slow biological wander of impedance (stationary OU process on log Z; a bounded stand-in for sigma*W(t)) |
| `z_wander_tau_days` | 30.0 | days | PLACEHOLDER, needs citation | Correlation time of the wander |
| `z_meas_noise_sd` | 0.1 | log-sd | Project brief (design choice) | Multiplicative measurement noise (~10%) |
| `z_outlier_prob` | 0.01 | probability | Project brief (design choice) | Chance that a reading is an outlier |
| `z_outlier_min_factor` | 2.0 | x | PLACEHOLDER, needs citation | Smallest outlier factor (applied up or down at random) |
| `z_outlier_max_factor` | 5.0 | x | PLACEHOLDER, needs citation | Largest outlier factor |
| `leak_onset_median_days` | 118.0 | days | PLACEHOLDER, needs citation (tuned to calibration targets) | Median leak onset t_leak |
| `leak_onset_sd` | 0.8 | log-sd | PLACEHOLDER, needs citation | Spread of t_leak (most onsets fall after day 30) |
| `leak_z_rate` | 0.0015 | 1/day | PLACEHOLDER, needs citation | Median rate of impedance decline after t_leak |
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

## Figures

| File | Shows |
|---|---|
| `figures/fig_trajectories.png` | Example impedance readings for each mechanism, with day 30 marked. Examples are a seeded random pick from channels that lasted at least 900 days. Leak examples also need an onset before day 450, so the figure is not representative |
| `figures/fig_array_survival.png` | Kaplan-Meier array survival. Barrese's 182 and 133 days are plain medians, not Kaplan-Meier medians, so they are reference marks only |
| `figures/fig_amplitude.png` | Mean viable-channel amplitude, with censoring off, against the two Barrese points |
| `figures/fig_yield.png` | T3 over time, with the corrected denominator, against the two Sponheim points. Later days use fewer arrays and are noisier |

## References

- J. C. Barrese et al., "Failure mode analysis of silicon-based intracortical
  microelectrode arrays in non-human primates," *J. Neural Eng.*, vol. 10, no. 6, 2013,
  Art. 066014.
- C. Sponheim et al., "Longevity and reliability of chronic unit recordings using the
  Utah, intracortical multi-electrode arrays," *J. Neural Eng.*, vol. 18, no. 6, 2021,
  Art. 066044.
