# Methods specification

This file lists the equations that the simulator and the models actually implement, every symbol with its unit, and a table of every parameter with its value, unit and source. It describes the code as it stands at the end of Stage E. All simulator parameters are frozen (see the hashes in results/model/SUMMARY.md).

A source is either a citation or "assumed", with the reason. A value that was set from a published number says so and says how it was derived.

## 0. Conventions

- Time t is in days since implant, with day 0 the implant day. Model time s is in days since the landmark, so s = t - 30.
- Impedance is the 1 kHz magnitude in kOhm. Spike amplitude and noise are in microvolts (uV).
- Logarithms are natural. N(0,1) is the standard normal distribution. LogNormal(m, s) means exp(ln m + s ε) with ε drawn from N(0,1), so m is the median and s is the standard deviation on the log scale ("log-sd"). Uniform(a, b) and Exp(1) have their usual meaning.
- Every random draw comes from one generator seeded with the dataset seed. The order of draws is fixed, so a seed, a config and the library versions give identical data.
- Seeds 1 to 5 are the reporting seeds. Seeds 101 to 120 were used only for tuning and for choosing a few simulator values.
- Channel c belongs to array a(c). There are N_arr arrays of N_ch channels.

## 1. Symbols used in the equations

Simulator quantities (parameter symbols are listed in the parameter table in section 6):

| Symbol | Meaning | Unit |
|---|---|---|
| t, t_k | Day since implant; the k-th scheduled reading day | day |
| f_a | Frailty of array a (shared by its channels) | none |
| u_a | Array factor on Z0 | none |
| D_ab | Day of abrupt failure of an array | day |
| F | Planned follow-up of an array | day |
| M | Mechanism of a channel: E (encapsulation), L (insulation leak) or N (neural loss) | none |
| Z0, A, τ | Early impedance curve parameters of a channel: starting level, rise, time constant | kOhm, kOhm, day |
| t_leak | Leak onset of a channel (used only if M = L) | day |
| κ | Rate of impedance decline after the leak onset | 1/day |
| Amp0, Noise0 | Spike amplitude and noise level at day 0 | uV |
| q | Channel factor on the amplitude decay rate | none |
| k | Amplitude decay rate of a channel | 1/day |
| s(t) | Time since leak onset, max(t - t_leak, 0) if M = L, else 0 | day |
| u(t) | Time over which the mechanism acts: t if M is E or N; s(t) if M = L | day |
| Amp(t), Noise(t), SNR(t) | Spike amplitude, noise level and their ratio | uV, uV, none |
| η_t | Session variation of the amplitude, N(0,1) per reading | none |
| W(t) | Slow wander of log impedance | none |
| Z_true(t) | Smooth impedance before leak, wander, noise and outliers | kOhm |
| ℓ(t) | Impedance factor after a leak | none |
| Z_meas(t) | Measured impedance (the only observable) | kOhm |
| D_w | Day a channel's wire breaks | day |
| D_s | Day of slow failure of a channel | day |
| D_own | Failure day of a channel itself, min(D_w, D_s) | day |
| D_yield | Day an array drops below the viable fraction | day |
| E_a | End day of an array | day |
| end_day | End day of a channel (failure or censoring) | day |

Modelling quantities:

| Symbol | Meaning | Unit |
|---|---|---|
| W_win | Feature window: only readings with t ≤ W_win are used (30 by default; 21, 14 and 7 in Stage E) | day |
| Ẑ0, Â, τ̂ | Fitted early-curve parameters | kOhm, kOhm, day |
| dZ/dt | Early slope: least-squares slope of Z_meas on day over readings with t ≤ min(14, W_win) | kOhm/day |
| x | Vector of the four prepared features of a channel | none |
| β | Cox coefficients, one per prepared feature | none per SD |
| T_i | Follow-up time of channel i from the landmark, in (0, 335] | day |
| δ_i | Event indicator of channel i for the chosen endpoint | none |
| r_i | Risk score of channel i (higher means expected earlier failure) | none |
| G(s) | Kaplan-Meier estimate of the censoring distribution, from train channels | none |
| Z30 | Measured impedance at day 30 | kOhm |

## 2. Simulator

### 2.1 Reading schedule

Readings are at t = 0, 3, 6, ..., 30 (every Δ_early = 3 days up to t_early = 30), then at t = 37, 44, 51, ... every Δ_late = 7 days up to T_max = 2200. Day 30 is a scheduled reading. There are 321 scheduled days.

### 2.2 Array-level draws

- Frailty: f_a = exp(σ_f ε). It multiplies the channels' amplitude decay rates and the wire-break hazard. It is independent of impedance and of abrupt array failure.
- Impedance array factor: u_a = exp(σ_Z0,a ε).
- Abrupt array failure. The cumulative hazard is H(t) = s_ab [ r_e τ_e (1 - exp(-t/τ_e)) + r_l t ]. Draw E ~ Exp(1). The failure day is D_ab = max(1, ceil(H^-1(E))), where H^-1 is found by interpolation on a daily grid from day 0 to T_max. If E is larger than H(T_max), the array never fails abruptly. This failure kills every channel still alive on that day and does not depend on impedance.
- Planned follow-up: F = floor(F_min + U (F_max - F_min)) with U ~ Uniform(0,1).

### 2.3 Channel-level draws

All of these are drawn for every channel, whatever its mechanism, so Z0, A and τ have the same distribution for all three mechanisms.

- Mechanism: M = E, L or N with probabilities w_E, w_L, w_N.
- Z0 = u_a m_Z0 exp(σ_Z0,c ε)
- A = m_A exp(σ_A ε)
- τ = m_τ exp(σ_τ ε)
- t_leak = m_leak exp(σ_leak ε)
- κ = m_κ exp(σ_κ ε)
- Amp0 = μ_amp exp(-σ_amp²/2) exp(σ_amp ε). The factor exp(-σ_amp²/2) makes the mean of Amp0 equal to μ_amp.
- Noise0 = m_noise exp(σ_noise ε)
- q = exp(σ_k ε)
- Wire break: D_w = max(1, ceil(E_w / (λ_w f_a))) with E_w ~ Exp(1). If λ_w = 0 there are no wire breaks.

Amplitude decay rate. The base rate is k_base = k_E (A / m_A)^γ for M = E, k_L for M = L and k_N for M = N. Because A / m_A = exp(σ_A ε), only encapsulation channels have a decay rate tied to A. The rate of a channel is k = s_dec f_a q k_base.

### 2.4 Amplitude, noise and SNR

- Amp(t) = Amp0 exp(-β_amp t - k u(t)) exp(σ_ses η_t)
- Noise(t) = Noise0 exp(-β_noise t - ν_leak s(t))
- SNR(t) = Amp(t) / Noise(t)

For M = E or N the mechanism acts from day 0 (u = t). For M = L it starts at the leak onset (u = s). The session term η_t multiplies the amplitude only. The noise used in SNR is the true noise level, not a measurement.

### 2.5 Impedance

- Z_true(t) = Z0 + A (1 - exp(-t/τ))
- Leak factor: ℓ(t) = φ_z + (1 - φ_z) exp(-κ s(t)). It equals 1 before the leak and for non-leak channels, and falls towards φ_z after the leak.
- Wander W(t) is a stationary Ornstein-Uhlenbeck process on the log scale, sampled exactly at the reading days: W_0 = σ_W ξ_0 and W_k = ρ_k W_(k-1) + σ_W sqrt(1 - ρ_k²) ξ_k, with ρ_k = exp(-(t_k - t_(k-1)) / τ_W) and ξ_k ~ N(0,1).
- Measured impedance: Z_meas(t) = Z_true(t) ℓ(t) exp(W(t)) exp(σ_m ζ_t) O(t), with ζ_t ~ N(0,1).
- Outliers: the number of outlier readings is drawn from a Binomial distribution with p_o over all readings, and their positions are chosen without replacement. An outlier has O(t) = exp(±u) with u ~ Uniform(ln g_min, ln g_max) and the sign equally likely up or down. All other readings have O(t) = 1.

### 2.6 Events and censoring

- Slow failure. D_s is the first scheduled day at which the last n_c readings in a row have SNR below θ_SNR. It is computed over all scheduled days up to T_max, whatever else happens.
- Channel's own failure: D_own = min(D_w, D_s).
- Array yield failure. Let n* be the smallest k with (N_ch - k) / N_ch < φ_fail (n* = 92 for 96 channels and φ_fail = 0.05, which leaves 4 viable channels). D_yield is the n*-th smallest D_own among the channels of the array.
- Array end: E_a = min(D_ab, D_yield, F). Ties between array events are settled in this order: abrupt failure, then yield failure, then planned follow-up. The array event is "abrupt array", "yield" or "censored" accordingly.
- Channel outcome when the array fails abruptly: channels with D_own < E_a keep their own event, and all others fail on E_a with event type abrupt_array.
- Channel outcome otherwise: channels with D_own ≤ E_a keep their own event, and all others are censored on E_a. The censoring reason is array_retired if the array event is yield, and end_of_followup if it is planned follow-up.
- A channel's own event is abrupt_channel if D_w = D_own (a broken wire wins a same-day tie with slow failure), and slow otherwise. end_day is D_own for a channel with its own event, and E_a otherwise.

### 2.7 Observed data

A channel has a reading on every scheduled day t_k with t_k < end_day if its event is abrupt (array or channel), and with t_k ≤ end_day if its event is slow or censored. A slow failure keeps its confirming reading on the failure day. Models may use only these readings: array_id, channel_id, day and Z_meas. Everything else (mechanism, latent parameters, failure day, event type) is truth and is used only for labels and for diagnostic tables.

## 3. Calibration checks

A target passes when the mean over seeds 1 to 5 is within 30% of the published value (relative error, mean divided by published value minus 1). T1 to T3 use the normal, censored run.

- T1a: mean and median of end_day over all arrays (recording duration).
- T1b: mean and median of the failure day over the arrays that failed completely.
- T2a: number of arrays that failed completely divided by all arrays. T2b: abrupt array failures divided by arrays that failed completely.
- T3(d): the arrays in the denominator at reading day d that have at least φ_good N_ch channels with SNR ≥ θ_SNR, divided by the arrays in the denominator. It is evaluated at the scheduled reading nearest day 365 and day 1095 (days 366 and 1094). An abrupt-failure array is in the denominator only while d < end day. A censored array is in the denominator while d ≤ end day. A yield-failure array always stays in the denominator and counts as below the threshold. This rule follows the Fig. 3 caption of Sponheim et al. 2021; mapping the simulator's abrupt array failure to the caption's "hardware failure" is our assumption.
- C1 and C2: the mean spike amplitude over readings with SNR ≥ θ_SNR at the scheduled reading nearest day 30 and nearest day 2098, in a run with no censoring (same random world, every array followed to T_max).
- Z1: the mean of Z_meas over all measured channels on arrays still being recorded, at the scheduled reading nearest day 14 (day 15). Channels that are no longer viable are included. To obtain their readings, the same random world is regenerated with the SNR threshold set to 0 (so no channel fails slowly) and each array is cut at its end day in the normal run. Channels with a broken wire stop at the break.
- Z2: the least-squares slope of Z_meas against day over all readings in that set with 150 ≤ t ≤ 2000. This is our interpretation of the regression in Fig. 9/13 of Barrese et al. 2013.

## 4. Models

### 4.1 Landmark set, time and endpoints

The landmark set is all channels with end_day > 30. For channel i:

- T_i = min(end_day, 365) - 30, so T_i is in (0, 335] days. Follow-up is cut at day 365 (administrative censoring).
- Primary endpoint, any failure: δ_i = 1 if end_day ≤ 365 and the event is abrupt_array, abrupt_channel or slow. Otherwise the channel is censored at T_i.
- Secondary endpoint, slow failure: δ_i = 1 if end_day ≤ 365 and the event is slow. All other channels are censored at T_i, including abrupt failures at their end day. This models the cause-specific hazard of slow failure; abrupt failures are competing events and are censored.
- Censoring from array_retired and end_of_followup applies to both endpoints.

### 4.2 Features from the early curve

Features use only readings with t ≤ W_win (30 days by default) of one channel, and never use the number of readings, the last reading day or any truth. Every landmark channel must have all scheduled readings in [0, W_win], or the code stops.

Fit of the early curve. For readings (t_j, Z_j), let r_j = Z0 + A (1 - exp(-t_j/τ)) - Z_j. The fit minimizes the robust cost

cost(Z0, A, τ) = Σ_j f² [ sqrt(1 + (r_j / f)²) - 1 ]

with f = 1 kOhm. This is the soft-L1 loss of scipy.optimize.least_squares. It was chosen because 1% of readings are outliers. The constraints are Z0 ≥ 1 kOhm, |A| ≤ 5 (max Z - min Z) and 1 ≤ τ ≤ 365 days. The start is Z0 = max(Z at day 0, 2 kOhm), A = (last Z - first Z) and τ = 10 days. The solver is the trust-region reflective method with an analytic Jacobian. The wander and noise are not fitted; they stay in the residual.

Fit quality:

- rmse = sqrt(mean_j r_j²), from the plain (not robust) residuals, in kOhm.
- R² = 1 - Σ_j r_j² / Σ_j (Z_j - mean Z)².
- A fit has converged if the solver reports success and all estimates are finite. A channel whose readings are all equal counts as failed.
- τ at a bound: the fit converged and τ̂ ≤ 1.01 days or τ̂ ≥ 361.35 days (within 1% of a bound).

Early slope: dZ/dt = Σ_j (t_j - t̄)(Z_j) / Σ_j (t_j - t̄)², over readings with t_j ≤ min(14, W_win).

The four features per channel are Ẑ0, Â, τ̂ and dZ/dt. No other features are used.

### 4.3 Preparation (fitted on train channels only)

1. Failed fits: all four features are replaced by the medians of the converged train channels.
2. Â and dZ/dt are winsorised: values below the 0.5th or above the 99.5th percentile of the train values are set to that percentile.
3. The model inputs are x1 = ln Ẑ0, x2 = Â, x3 = ln τ̂ and x4 = dZ/dt.
4. Each input is standardised with the train mean and the train standard deviation (divisor N, not N - 1). A hazard ratio is therefore per one train standard deviation.

### 4.4 Models

Cox proportional hazards model (lifelines).

- Hazard: h_i(s) = h_0(s) exp(β·x_i), fitted by maximizing the partial likelihood with Efron's treatment of ties.
- Standard errors are robust (sandwich) and clustered by array. Coefficients are the same with or without clustering.
- Hazard ratio of feature k: HR_k = exp(β_k), with 95% interval exp(β_k ± 1.96 SE_k).
- Risk score: r_i = β·x_i.
- Predicted probability of failure by day 365: 1 - exp(-H_0(335) exp(β·x_i)), with the baseline cumulative hazard H_0 estimated by lifelines (a Breslow-type estimate).
- A ridge penalty of 0.01 is used only if the unpenalized fit does not converge. It was never needed.
- Proportional-hazards check: scaled Schoenfeld residuals against the rank of the event time. The statistic for feature k is T_k = (Σ_e g_e ρ_ek)² / (D SE_k² Σ_e g_e²), where e runs over events, ρ_ek is the scaled residual, g_e is the centred rank of the event time, D is the number of events and SE_k is the standard error of an unclustered fit. T_k is compared with a chi-square distribution with 1 degree of freedom. The unclustered fit is used because lifelines mixes naive and robust variances when clusters are set. The test ignores correlation within arrays, so its p-values are approximate.

Random survival forest (scikit-survival).

- An ensemble of 200 survival trees, each grown on a bootstrap sample of the train channels. Splits are chosen by the log-rank statistic, with 2 of the 4 features tried at each split (the square root of 4) and at least 50 channels in each leaf. The random seed is the dataset seed. There is no tuning.
- Each leaf gives a Nelson-Aalen cumulative hazard. The forest's cumulative hazard H(s | x) is the average over trees, and the predicted survival is exp(-H(s | x)).
- Risk score: the scikit-survival score, which is the sum of H(s | x) over the unique event times.

Static baselines (use only Z30, the measured impedance at day 30; all limits are fitted on train channels only).

- Band, percentile: the band [lo, hi] is the 2.5th to the 97.5th percentile of Z30 over train channels. Risk = max(0, ln lo - ln Z30, ln Z30 - ln hi). It is 0 inside the band.
- Band, fixed: the same risk with the band [50, 3000] kOhm. The 50 kOhm limit is adapted from the population-level "shunted to ground" value in Fig. 13 of Barrese et al. 2013 and used here per channel. The 3000 kOhm limit is from Chen et al. 2023 (J Neural Eng 20:036039, Sec. 3.6), where above 3000 kOhm is the authors' stated assumption for a nonfunctional channel (their electrode tips were iridium oxide).
- Continuous: risk = |ln Z30 - ln median(Z30 over train channels)|. This score has no ties.

Oracle (diagnostic only, never reported as a model). A Cox model fitted on the true latent ln Z0, A and ln τ of each channel from the truth files, standardised on train channels, without winsorising. It shows how much signal perfect knowledge of the early curve gives.

### 4.5 Train and test split

Arrays are split, not channels. A random 30% of the arrays form the test set and the rest form the train set (scikit-learn GroupShuffleSplit with the dataset seed as random state). All channels of an array are in the same part. Every fitted quantity (imputation values, winsorising limits, standardisation, Cox, RSF, band limits, the median, false-alarm cut-offs, the censoring distribution G) is fitted on train channels only. All reported metrics are on test channels.

### 4.6 Metrics

- Harrell C: the share of comparable pairs in which the channel that fails first has the higher risk. A pair (i, j) is comparable if T_i < T_j and δ_i = 1. A tied risk counts one half.
- Uno C: the same, with each comparable pair weighted by 1 / G(T_i)², restricted to T_i < 334 days. G is the Kaplan-Meier estimate of the censoring distribution of the train channels.
- Time-dependent AUC (cumulative/dynamic, inverse-probability-of-censoring weighted, scikit-survival): at horizon s, cases are channels that fail at or before s, and controls are channels still working after s. AUC(s) is the weighted probability that a randomly chosen case has a higher risk than a randomly chosen control. Horizons are 90, 180 and 334 days after the landmark (60 and 152 days also saved). A horizon of 365 days after the landmark is past the end of follow-up. For the AUC only, failures after day 334 after the landmark are treated as still working.
- Calibration at day 365 (Cox and RSF): test channels are sorted by predicted failure probability by day 365 and split into ten groups of equal size. In each group the observed risk is 1 minus the Kaplan-Meier survival at 335 days after the landmark. For the secondary endpoint the predicted and observed values are cause-specific risks (abrupt failures censored), not the share that fail this way.
- Paired difference between two methods: computed per seed. A model "clearly beats" a baseline if the mean difference over seeds minus 2 standard deviations is above 0.
- Reported values are the mean and the sample standard deviation (divisor 4) over the 5 seeds.

### 4.7 Lead time at matched false-alarm rate (any failure)

Survivors are test or train channels with end_day > 365. Failures are channels with δ = 1 for the any-failure endpoint, with failure day t_fail = T_i + 30.

- Continuous monitor: it reads every reading with 30 < t ≤ 365 of a channel. It flags on the day of the second consecutive reading with Z_meas outside the train percentile band [lo, hi]. A flag on or after the failure day is a miss.
- False-alarm rate (FAR): the share of survivors that are flagged.
- Sensitivity: the share of failures that were flagged before their failure day. Lead time of a caught failure: t_fail minus the flag day.
- Models and the continuous baseline flag at day 30 if their risk is above a cut-off. The cut-off is chosen on train survivors so that the share above it is the largest value not exceeding the monitor's FAR on train channels. Test FAR, sensitivity and lead times are then measured on test channels. A test FAR different from the train FAR is reported as it is, and the cut-off is never changed.
- The two band baselines use their own rule (risk above 0). Their FAR is not matched.
- Reference for day-30 flags: a random flag at day 30 would give a sensitivity equal to the FAR and a lead time equal to the usual time from day 30 to failure. This reference does not apply to the monitor, because survivors are read for the whole year and failing channels only until they fail, so survivors have more chances to be flagged.

## 5. Experiment designs

Configs. The primary config is the original mechanism mix. All others change only the settings listed.

| Config | Differences from the primary config |
|---|---|
| Original mix (primary) | Mechanism mix w_E / w_L / w_N = 0.30 / 0.40 / 0.30 |
| Calibrated (sensitivity) | Mix 0.451 / 0.314 / 0.235 |
| Positive control | s_ab = 0 (no abrupt array failures), λ_w = 0 (no wire breaks), w_E = 1 (all encapsulation) |
| Strong positive control | The positive control with γ = 10. It is the first of γ = 3 and 10 for which the mean oracle C-index on seeds 1 to 5 is at least 0.80 (γ = 3 gave 0.797) |

Positive-control gate. Fitted-feature Cox must be within 0.05 of the oracle Cox C-index on the positive control (γ = 1), and both must have mean minus 2 standard deviations above 0.5. Otherwise the run stops.

Negative control. The prepared features are shuffled among train channels, Cox is refitted, and the test C-index should be about 0.5 (the mean of 20 shuffles per seed, accepted within 0.05 of 0.5).

Stage D grid (primary config with two settings changed in memory). The abrupt-hazard multiplier is 0, 1 or 4 (s_ab = 0, 1.039 or 4.156). The mechanism weights are (w_E, w_L) = (0, 0.70), (0.30, 0.40) or (0.70, 0) with w_N = 0.30. The achieved crash share is the share of failures in days 30 to 365, among channels alive at day 30, that are abrupt array failures, measured from truth. Only Cox and the three static baselines are run in every cell. RSF is run only at the primary cell.

Stage E stress tests (primary config, one change at a time). Window: features from t ≤ 21, 14 or 7 days (labels and landmark unchanged; the static baselines still use the day-30 reading, and a same-window continuous baseline uses the last reading inside the window). Noise: σ_m multiplied by 2 or 3 (0.1 becomes 0.2 or 0.3).

Scaling. One seed, N_arr = 200, 400 and 800, with each stage (simulate, features, models) run in its own process. Peak memory is the larger of the stage's own maximum and the summed memory of the stage and its worker processes.

## 6. Parameters

### 6.1 Simulator parameters

Values are from config_original_mix.json (the primary config). The next column gives the calibrated config's value where it differs. All other values are the same in the two configs and in the positive controls, except the settings in section 5. The simulation does not use the seed lists; they are listed for completeness.

| Parameter | Symbol | Unit | Value (primary config) | Calibrated config, if different | Source |
|---|---|---|---|---|---|
| n_arrays | N_arr | arrays | 200 |  | assumed: study design choice |
| n_channels | N_ch | channels | 96 |  | assumed: study design choice (a Utah array has 96 channels) |
| horizon_days | T_max | days | 2200 |  | assumed: study design choice |
| early_window_days | t_early | days | 30 |  | assumed: study design choice |
| early_step_days | Δ_early | days | 3 |  | assumed: study design choice |
| late_step_days | Δ_late | days | 7 |  | assumed: study design choice |
| eval_seeds | - | - | 1 to 5 |  | assumed: study design choice |
| tuning_seeds | - | - | 101 to 120 (20 seeds) |  | assumed: study design choice |
| followup_min_days | F_min | days | 30 |  | assumed: placeholder, no citation |
| followup_max_days | F_max | days | 2104 |  | Barrese et al. 2013, J Neural Eng 10:066014 (longest recording duration, 2104 days). The uniform shape between the minimum and maximum is assumed |
| snr_threshold | θ_SNR | ratio | 1.5 |  | Sponheim et al. 2021, J Neural Eng 18:066044 |
| n_consecutive | n_c | measurements | 2 |  | assumed: study design choice |
| array_fail_viable_frac | φ_fail | fraction | 0.05 |  | assumed: study design choice |
| yield_good_frac | φ_good | fraction | 0.4 |  | Sponheim et al. 2021, J Neural Eng 18:066044 |
| abrupt_hazard_scale | s_ab | x | 1.039 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| abrupt_early_rate | r_e | 1/day | 0.0055 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| abrupt_early_tau_days | τ_e | days | 120.0 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| abrupt_late_rate | r_l | 1/day | 0.0002 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| array_frailty_sd | σ_f | log-sd | 0.9 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| channel_abrupt_rate | λ_w | 1/day | 5e-05 |  | assumed: placeholder, no citation |
| w_encapsulation | w_E | fraction | 0.3 | 0.451 | assumed: starting value before tuning (primary). The calibrated value was tuned to the calibration targets |
| w_insulation_leak | w_L | fraction | 0.4 | 0.314 | assumed: starting value before tuning (primary). The calibrated value was tuned to the calibration targets |
| w_neural_loss | w_N | fraction | 0.3 | 0.235 | assumed: starting value before tuning (primary). The calibrated value was tuned to the calibration targets |
| z0_median_kohm | m_Z0 | kOhm | 276.0 |  | Barrese et al. 2013, J Neural Eng 10:066014, Sec. 4.6.1: pre-implant mean 305 kOhm (manufacturer values, used as a day-0 proxy). The median is derived so that the population mean is 305 kOhm |
| z0_array_sd | σ_Z0,a | log-sd | 0.2 |  | assumed: array-to-array part of a total log-SD of 0.45 |
| z0_channel_sd | σ_Z0,c | log-sd | 0.4 |  | assumed: with the array part (0.2) gives a total log-SD of 0.45 |
| a_median_kohm | m_A | kOhm | 395.0 |  | Barrese et al. 2013, J Neural Eng 10:066014, Sec. 4.6.1: mean impedance about 755 kOhm (2.48 times the pre-implant mean) within 2 weeks. The median was set on tuning seeds 101-120 so that the mean measured impedance near day 14 is about 755 kOhm |
| a_sd | σ_A | log-sd | 0.5 |  | assumed: no published spread used |
| tau_median_days | m_τ | days | 3.0 |  | Barrese et al. 2013, J Neural Eng 10:066014, Fig. 10 caption (about three-fold rise in the first ten days), derived by the author. The caption constrains tau only loosely |
| tau_sd | σ_τ | log-sd | 0.4 |  | assumed: no published spread used |
| z_wander_sd | σ_W | log-sd | 0.05 |  | assumed: placeholder, no citation |
| z_wander_tau_days | τ_W | days | 30.0 |  | assumed: placeholder, no citation |
| z_meas_noise_sd | σ_m | log-sd | 0.1 |  | assumed: 10% measurement noise (project design choice) |
| z_outlier_prob | p_o | probability | 0.01 |  | assumed: project design choice |
| z_outlier_min_factor | g_min | x | 2.0 |  | assumed: placeholder, no citation |
| z_outlier_max_factor | g_max | x | 5.0 |  | assumed: placeholder, no citation |
| leak_onset_median_days | m_leak | days | 118.0 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| leak_onset_sd | σ_leak | log-sd | 0.8 |  | assumed: placeholder, no citation |
| leak_z_rate | m_κ | 1/day | 0.003 |  | assumed: tuned on seeds 101-120 towards the slope of -0.23 kOhm/day in Barrese et al. 2013, J Neural Eng 10:066014, Sec. 4.6.1, Fig. 9/13 (our interpretation of that regression). The target is not reached |
| leak_z_rate_sd | σ_κ | log-sd | 0.4 |  | assumed: placeholder, no citation |
| leak_z_floor_frac | φ_z | fraction | 0.3 |  | assumed: placeholder, no citation |
| leak_noise_rate | ν_leak | 1/day | 0.0003 |  | assumed: placeholder, no citation |
| amp_mean_uv | μ_amp | uV | 104.0 |  | Barrese et al. 2013, J Neural Eng 10:066014, Sec. 4.6.2 (104 uV at 1 month, used here at day 0) |
| amp_sd | σ_amp | log-sd | 0.5 |  | assumed: placeholder, no citation |
| amp_session_sd | σ_ses | log-sd | 0.12 |  | assumed: placeholder, no citation |
| amp_base_rate | β_amp | 1/day | 0.00015 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| amp_decay_scale | s_dec | x | 1.378 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |
| encap_rate | k_E | 1/day | 0.002 |  | assumed: placeholder, no citation |
| encap_gamma | γ | exponent | 1.0 |  | assumed: placeholder, no citation |
| leak_rate | k_L | 1/day | 0.004 |  | assumed: placeholder, no citation |
| neural_rate | k_N | 1/day | 0.002 |  | assumed: placeholder, no citation |
| rate_sd | σ_k | log-sd | 0.5 |  | assumed: placeholder, no citation |
| noise_median_uv | m_noise | uV | 20.0 |  | assumed: placeholder, no citation |
| noise_sd | σ_noise | log-sd | 0.25 |  | assumed: placeholder, no citation |
| noise_rate | β_noise | 1/day | 0.00015 |  | assumed: tuned to calibration targets (fitted on tuning seeds only) |

### 6.2 Analysis settings

| Setting | Symbol or name | Value | Unit | Source |
|---|---|---|---|---|
| Landmark day | - | 30 | day | assumed: study design choice |
| End of follow-up | - | 365 | day | assumed: study design choice |
| Feature window | W_win | 30 (21, 14, 7 in Stage E) | day | assumed: study design choice |
| Slope window | - | readings with t ≤ 14 | day | assumed: study design choice |
| Robust loss scale | f | 1 | kOhm | scipy default; chosen with solver settings on development seed 101 using convergence and parameter recovery only |
| Bounds on Z0 | - | at least 1 | kOhm | assumed: keeps ln Ẑ0 finite |
| Bounds on A | - | absolute value at most 5 times the channel's observed range | kOhm | assumed |
| Bounds on τ | - | 1 to 365 | day | assumed |
| Start of the fit | - | Z0 = first reading, A = last minus first, τ = 10 | kOhm, kOhm, day | assumed: study design choice |
| τ at a bound | - | within 1% of a bound | - | assumed |
| Winsorising | - | 0.5th and 99.5th percentile of train values | - | assumed: study design choice |
| Cox penalty (fallback only) | - | 0.01 (never used) | - | assumed: study design choice |
| RSF trees | - | 200 | - | assumed: fixed in advance, not tuned |
| RSF minimum leaf size | - | 50 | channels | assumed: fixed in advance, not tuned |
| RSF features per split | - | square root of 4 = 2 | - | assumed: fixed in advance, not tuned |
| Train fraction of arrays | - | 0.70 | - | assumed: study design choice |
| Percentile band | - | 2.5th to 97.5th percentile of train Z30 | - | assumed: study design choice |
| Fixed band, lower limit | - | 50 | kOhm | Barrese et al. 2013, J Neural Eng 10:066014, Fig. 13 (population-level "shunted to ground" value, used here per channel) |
| Fixed band, upper limit | - | 3000 | kOhm | Chen et al. 2023, J Neural Eng 20:036039, Sec. 3.6 (the authors' stated assumption for a nonfunctional channel; tips were iridium oxide) |
| Monitor rule | - | 2 consecutive readings outside the band | - | assumed: study design choice |
| Uno C truncation | - | 334 | day | assumed: last time point before the end of follow-up |
| AUC horizons | - | 90, 180, 334 (also 60, 152 saved) | day | assumed: study design choice |
| Calibration groups | - | 10 | - | assumed: study design choice |
| Clearly-better rule | - | mean difference minus 2 SD above 0 | - | assumed: study design choice |
| Negative control shuffles | - | 20 per seed | - | assumed: study design choice |
| Reporting seeds | - | 1 to 5 | - | assumed: study design choice |

## 7. Known approximations

- Z0, A, τ and the leak impedance rate do not affect any failure (A enters the failure process only as A divided by its median), so changing them changes no label.
- The long-term impedance slope target (Z2) is not reproduced: -0.126 kOhm/day for the primary config and -0.096 for the calibrated config, against -0.23 kOhm/day published.
- Open channels are not a separate cause. The broken-wire hazard already represents an open circuit, and a broken channel has no later readings.
- Spike amplitude starts at its Barrese 1-month mean at day 0, so the simulator does not show Barrese's rise from 69 uV in week 1.
- Viability here is SNR ≥ 1.5 (Sponheim). Barrese uses peak-to-peak amplitude of at least 40 uV, noise below 150 uV and SNR above 1.
- The size of the link between early impedance and failure (γ, and the share of encapsulation channels) has no published source. All model results are conditional on it. Barrese's weak amplitude-impedance correlation (r = 0.0754, n = 9919, Sec. 4.6.3) is consistent with a weak link but does not fix its size.
