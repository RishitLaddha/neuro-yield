# Modelling results

<!-- STAGE_A:START -->
## Stage A: landmark set, features, survival curves

Calibrated config, seeds [1, 2, 3, 4, 5], features from day <= 30. Landmark set: `end_day` > 30. Follow-up is censored at day 365. SD is across seeds.

### Counts, fit quality and time

| Quantity | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean +/- SD |
|---|---|---|---|---|---|---|
| Landmark channels (n) | 15,226 | 14,489 | 15,448 | 15,766 | 15,090 | 15,204 +/- 474 |
| Landmark arrays (n) | 166 | 159 | 170 | 173 | 165 | 167 +/- 5 |
| Train arrays (n) | 116 | 111 | 119 | 121 | 115 | 116 +/- 4 |
| Test arrays (n) | 50 | 48 | 51 | 52 | 50 | 50 +/- 1 |
| Train channels (n) | 10,594 | 10,115 | 10,770 | 10,967 | 10,517 | 10,593 +/- 318 |
| Test channels (n) | 4,632 | 4,374 | 4,678 | 4,799 | 4,573 | 4,611 +/- 156 |
| Primary events: any failure (n) | 10,060 | 9,674 | 10,694 | 10,871 | 10,427 | 10,345 +/- 484 |
| Primary events on test arrays (n) | 3,089 | 3,186 | 3,260 | 3,318 | 3,121 | 3,195 +/- 95 |
| Secondary events: slow failure (n) | 4,422 | 4,406 | 4,487 | 5,020 | 4,007 | 4,468 +/- 362 |
| Secondary events on test arrays (n) | 1,126 | 1,221 | 1,152 | 1,395 | 1,298 | 1,238 +/- 110 |
| Failed: abrupt_array (n) | 5,489 | 5,112 | 6,080 | 5,703 | 6,295 | 5,736 +/- 470 |
| Failed: abrupt_channel (n) | 149 | 156 | 127 | 148 | 125 | 141 +/- 14 |
| Failed: slow (n) | 4,422 | 4,406 | 4,487 | 5,020 | 4,007 | 4,468 +/- 362 |
| Censored: day_365 (n) | 3,906 | 3,808 | 3,152 | 3,635 | 3,595 | 3,619 +/- 290 |
| Censored: end_of_followup (n) | 1,249 | 995 | 1,590 | 1,252 | 1,052 | 1,228 +/- 233 |
| Censored: array_retired (n) | 11 | 12 | 12 | 8 | 16 | 12 +/- 3 |
| Fit failure rate (%) | 0.000 | 0.007 | 0.013 | 0.006 | 0.000 | 0.005 +/- 0.005 |
| tau_at_bound rate (%) | 1.386 | 1.215 | 1.444 | 1.300 | 1.325 | 1.334 +/- 0.087 |
| tau_at_bound, lower bound (%) | 0.749 | 0.649 | 0.796 | 0.647 | 0.822 | 0.732 +/- 0.082 |
| tau_at_bound, upper bound (%) | 0.637 | 0.566 | 0.647 | 0.653 | 0.504 | 0.601 +/- 0.065 |
| Median fit rmse (kOhm) | 38.1 | 38.9 | 38.8 | 39.1 | 38.7 | 38.7 +/- 0.4 |
| 99.9th percentile of |A_hat| (kOhm) | 4,898.8 | 4,336.6 | 4,649.8 | 4,064.5 | 4,131.0 | 4,416.1 +/- 353.1 |
| Channels with A_hat < 0 (%) | 0.460 | 0.428 | 0.492 | 0.457 | 0.431 | 0.453 +/- 0.026 |
| Feature extraction time (s) | 9.3 | 8.0 | 9.0 | 9.2 | 9.7 | 9.0 +/- 0.6 |

`tau_at_bound` means tau_hat is within 1% of a bound (1 or 365 days).

### Features by true mechanism (diagnostic only)

The quartiles are worked out per seed, then averaged. The true mechanism is used only in this table. No model sees it.

| Feature | True mechanism | 25th percentile | Median | 75th percentile |
|---|---|---|---|---|
| Z0_hat (kOhm) | encapsulation | 150.24 +/- 1.98 | 198.80 +/- 2.72 | 262.25 +/- 4.24 |
| Z0_hat (kOhm) | insulation_leak | 150.85 +/- 1.93 | 199.67 +/- 2.38 | 264.78 +/- 3.62 |
| Z0_hat (kOhm) | neural_loss | 150.45 +/- 1.02 | 198.94 +/- 1.70 | 263.89 +/- 4.62 |
| A_hat (kOhm) | encapsulation | 225.49 +/- 1.91 | 337.34 +/- 2.06 | 524.35 +/- 4.39 |
| A_hat (kOhm) | insulation_leak | 224.17 +/- 2.20 | 337.23 +/- 5.68 | 514.04 +/- 9.68 |
| A_hat (kOhm) | neural_loss | 223.79 +/- 3.32 | 336.35 +/- 4.63 | 520.13 +/- 8.98 |
| tau_hat (days) | encapsulation | 7.65 +/- 0.09 | 11.63 +/- 0.14 | 20.03 +/- 0.28 |
| tau_hat (days) | insulation_leak | 7.61 +/- 0.08 | 11.50 +/- 0.17 | 19.48 +/- 0.35 |
| tau_hat (days) | neural_loss | 7.61 +/- 0.11 | 11.51 +/- 0.09 | 19.68 +/- 0.44 |
| dZdt_early (kOhm/day) | encapsulation | 9.94 +/- 0.10 | 15.36 +/- 0.22 | 22.68 +/- 0.14 |
| dZdt_early (kOhm/day) | insulation_leak | 9.96 +/- 0.21 | 15.44 +/- 0.28 | 22.96 +/- 0.25 |
| dZdt_early (kOhm/day) | neural_loss | 10.08 +/- 0.13 | 15.41 +/- 0.14 | 22.77 +/- 0.27 |
<!-- STAGE_A:END -->

<!-- STAGE_B:START -->
## Stage B: models

**Primary config: original_mix (0.30 / 0.40 / 0.30 mix). Sensitivity config: calibrated.** Seeds [1, 2, 3, 4, 5]. Trained on 70% of arrays and scored on the other 30%. Values are mean +/- SD over seeds unless marked otherwise. "Clearly above" means mean - 2 SD is above the reference.

### Gate: positive control and oracle

Harrell C on test arrays. The oracle is a Cox model on the true latent log Z0, A and log tau. **It uses truth. It is a diagnostic, never a reported model.** The positive control has no abrupt failures and only encapsulation channels, so its two endpoints are the same.

| Config | Endpoint | Cox, fitted features | Oracle Cox (truth, diagnostic) | Fitted - oracle | Fitted C per seed | Oracle C per seed |
|---|---|---|---|---|---|---|
| positive_control | any = slow | 0.617 +/- 0.007 | 0.640 +/- 0.009 | -0.024 +/- 0.005 | 0.619, 0.627, 0.608, 0.612, 0.618 | 0.644, 0.649, 0.636, 0.627, 0.646 |
| original_mix | any failure (primary) | 0.505 +/- 0.012 | 0.511 +/- 0.010 | -0.006 +/- 0.003 | 0.512, 0.484, 0.509, 0.515, 0.505 | 0.519, 0.494, 0.516, 0.516, 0.511 |
| original_mix | slow failure (secondary) | 0.542 +/- 0.014 | 0.552 +/- 0.011 | -0.009 +/- 0.009 | 0.546, 0.533, 0.545, 0.562, 0.525 | 0.563, 0.541, 0.560, 0.556, 0.538 |

Pass rules, checked on the positive control only:
- PASS: |mean fitted C - mean oracle C| <= 0.05 (gap 0.024)
- PASS: fitted C clearly above 0.5 (mean - 2 SD = 0.602)
- PASS: oracle C clearly above 0.5 (mean - 2 SD = 0.623)

**Gate result: PASS**

### Harrell C on test arrays

The threshold gives most channels a risk of exactly 0. Tied pairs count as one half, which pulls its C towards 0.5.

| Config | Endpoint | Cox | RSF | Threshold |
|---|---|---|---|---|
| original_mix | any failure (primary) | 0.505 +/- 0.012 | 0.504 +/- 0.006 | 0.499 +/- 0.002 |
| original_mix | slow failure (secondary) | 0.542 +/- 0.014 | 0.535 +/- 0.011 | 0.502 +/- 0.006 |
| calibrated | any failure (primary) | 0.515 +/- 0.007 | 0.512 +/- 0.005 | 0.499 +/- 0.002 |
| calibrated | slow failure (secondary) | 0.565 +/- 0.015 | 0.558 +/- 0.008 | 0.504 +/- 0.006 |
| positive_control | any = slow | 0.617 +/- 0.007 | 0.626 +/- 0.008 | 0.504 +/- 0.002 |

### Do the models beat the threshold? (paired by seed)

| Config | Endpoint | Comparison | Difference in C | Seeds where model wins | Clearly beats the threshold? |
|---|---|---|---|---|---|
| original_mix | any failure (primary) | Cox - Threshold | 0.007 +/- 0.012 | 4/5 | NO |
| original_mix | any failure (primary) | RSF - Threshold | 0.005 +/- 0.006 | 4/5 | NO |
| original_mix | slow failure (secondary) | Cox - Threshold | 0.040 +/- 0.015 | 5/5 | yes |
| original_mix | slow failure (secondary) | RSF - Threshold | 0.033 +/- 0.012 | 5/5 | yes |
| calibrated | any failure (primary) | Cox - Threshold | 0.015 +/- 0.008 | 5/5 | NO |
| calibrated | any failure (primary) | RSF - Threshold | 0.013 +/- 0.006 | 5/5 | yes |
| calibrated | slow failure (secondary) | Cox - Threshold | 0.060 +/- 0.014 | 5/5 | yes |
| calibrated | slow failure (secondary) | RSF - Threshold | 0.054 +/- 0.007 | 5/5 | yes |
| positive_control | any = slow | Cox - Threshold | 0.113 +/- 0.008 | 5/5 | yes |
| positive_control | any = slow | RSF - Threshold | 0.122 +/- 0.010 | 5/5 | yes |

Primary config (original_mix):
- any failure (primary): Cox **does NOT clearly beat** the threshold (difference 0.007 +/- 0.012, wins 4/5 seeds)
- any failure (primary): RSF **does NOT clearly beat** the threshold (difference 0.005 +/- 0.006, wins 4/5 seeds)
- slow failure (secondary): Cox **clearly beats** the threshold (difference 0.040 +/- 0.015, wins 5/5 seeds)
- slow failure (secondary): RSF **clearly beats** the threshold (difference 0.033 +/- 0.012, wins 5/5 seeds)

### Negative control: features shuffled among train channels

Each seed's value is the mean of 20 shuffles. PASS means the 5-seed mean is within 0.05 of 0.5. Single shuffles vary more, because the sign of each fitted effect is random.

| Config | Endpoint | Test C | Range over single shuffles | Result |
|---|---|---|---|---|
| original_mix | any failure (primary) | 0.501 +/- 0.004 | 0.441 to 0.551 | PASS |
| original_mix | slow failure (secondary) | 0.500 +/- 0.003 | 0.434 to 0.556 | PASS |
| calibrated | any failure (primary) | 0.497 +/- 0.008 | 0.442 to 0.565 | PASS |
| calibrated | slow failure (secondary) | 0.501 +/- 0.011 | 0.427 to 0.588 | PASS |

### Cox hazard ratios, original_mix (primary)

Hazard ratio per 1 train SD. Brackets are 95% CIs from standard errors robust to clustering by array. Penalizer used in 0 of 25 fits (all converged without one). HRs are adjusted for the other features, which are correlated (see below).

| Endpoint | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | HR, mean +/- SD | Seeds where CI excludes 1 |
|---|---|---|---|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 1.07 (0.98 to 1.16) | 0.97 (0.88 to 1.07) | 1.02 (0.94 to 1.11) | 0.95 (0.87 to 1.03) | 1.05 (0.96 to 1.16) | 1.01 +/- 0.05 | 0/5 |
| any failure (primary) | A_hat | 1.06 (1.02 to 1.10) | 1.01 (0.96 to 1.05) | 1.01 (0.98 to 1.05) | 1.06 (1.02 to 1.10) | 1.02 (0.99 to 1.06) | 1.03 +/- 0.02 | 2/5 |
| any failure (primary) | log_tau_hat | 0.94 (0.91 to 0.98) | 1.00 (0.96 to 1.05) | 1.00 (0.96 to 1.03) | 0.97 (0.94 to 1.01) | 0.99 (0.96 to 1.02) | 0.98 +/- 0.02 | 1/5 |
| any failure (primary) | dZdt_early | 1.02 (1.00 to 1.05) | 1.06 (1.03 to 1.10) | 1.04 (1.00 to 1.07) | 1.03 (1.00 to 1.06) | 1.03 (1.00 to 1.06) | 1.04 +/- 0.02 | 3/5 |
| slow failure (secondary) | log_Z0_hat | 0.98 (0.90 to 1.07) | 0.95 (0.86 to 1.06) | 1.01 (0.92 to 1.10) | 0.97 (0.90 to 1.05) | 1.07 (0.97 to 1.18) | 1.00 +/- 0.05 | 0/5 |
| slow failure (secondary) | A_hat | 1.08 (1.03 to 1.14) | 1.03 (0.97 to 1.09) | 1.04 (0.99 to 1.10) | 1.08 (1.03 to 1.14) | 1.03 (0.98 to 1.09) | 1.05 +/- 0.03 | 2/5 |
| slow failure (secondary) | log_tau_hat | 0.94 (0.89 to 1.00) | 1.00 (0.94 to 1.06) | 1.00 (0.95 to 1.06) | 0.96 (0.92 to 1.01) | 1.01 (0.96 to 1.06) | 0.98 +/- 0.03 | 1/5 |
| slow failure (secondary) | dZdt_early | 1.07 (1.03 to 1.11) | 1.11 (1.06 to 1.16) | 1.09 (1.05 to 1.14) | 1.08 (1.04 to 1.13) | 1.11 (1.07 to 1.16) | 1.09 +/- 0.02 | 5/5 |

### Cox hazard ratios, calibrated (sensitivity)

| Endpoint | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | HR, mean +/- SD | Seeds where CI excludes 1 |
|---|---|---|---|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 1.07 (0.98 to 1.17) | 0.97 (0.89 to 1.07) | 1.03 (0.95 to 1.11) | 0.95 (0.87 to 1.03) | 1.05 (0.96 to 1.15) | 1.01 +/- 0.05 | 0/5 |
| any failure (primary) | A_hat | 1.07 (1.03 to 1.11) | 1.02 (0.97 to 1.07) | 1.02 (0.99 to 1.06) | 1.07 (1.03 to 1.11) | 1.03 (0.99 to 1.06) | 1.04 +/- 0.03 | 2/5 |
| any failure (primary) | log_tau_hat | 0.94 (0.91 to 0.98) | 1.00 (0.96 to 1.04) | 0.99 (0.96 to 1.03) | 0.97 (0.94 to 1.00) | 0.99 (0.96 to 1.02) | 0.98 +/- 0.02 | 1/5 |
| any failure (primary) | dZdt_early | 1.05 (1.02 to 1.08) | 1.08 (1.04 to 1.11) | 1.07 (1.03 to 1.10) | 1.05 (1.02 to 1.08) | 1.05 (1.02 to 1.08) | 1.06 +/- 0.01 | 5/5 |
| slow failure (secondary) | log_Z0_hat | 0.99 (0.91 to 1.08) | 0.95 (0.86 to 1.05) | 1.01 (0.92 to 1.10) | 0.98 (0.91 to 1.06) | 1.06 (0.97 to 1.17) | 1.00 +/- 0.04 | 0/5 |
| slow failure (secondary) | A_hat | 1.11 (1.06 to 1.17) | 1.05 (0.99 to 1.12) | 1.06 (1.01 to 1.12) | 1.10 (1.05 to 1.16) | 1.05 (1.00 to 1.10) | 1.08 +/- 0.03 | 3/5 |
| slow failure (secondary) | log_tau_hat | 0.93 (0.88 to 0.97) | 0.98 (0.93 to 1.05) | 1.00 (0.95 to 1.05) | 0.96 (0.91 to 1.01) | 1.01 (0.96 to 1.06) | 0.97 +/- 0.03 | 1/5 |
| slow failure (secondary) | dZdt_early | 1.11 (1.07 to 1.15) | 1.14 (1.09 to 1.19) | 1.15 (1.10 to 1.20) | 1.13 (1.09 to 1.18) | 1.17 (1.13 to 1.22) | 1.14 +/- 0.02 | 5/5 |

### Proportional-hazards check (scaled Schoenfeld, rank-transformed time)

Reported only. Violations are not fixed. The test uses an unclustered fit with the same coefficients, because lifelines mixes naive and robust variances when `cluster_col` is set. It ignores correlation within arrays, so its p-values are approximate and can be too small.

original_mix (primary):

| Endpoint | Feature | Chi-square (1 df), mean +/- SD | p per seed | Seeds with p < 0.05 |
|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 20.85 +/- 24.40 | <0.001, 0.097, <0.001, <0.001, 0.361 | 3/5 |
| any failure (primary) | A_hat | 0.56 +/- 0.70 | 0.412, 0.189, 0.877, 0.686, 0.648 | 0/5 |
| any failure (primary) | log_tau_hat | 0.35 +/- 0.58 | 0.893, 0.240, 0.667, 0.845, 0.747 | 0/5 |
| any failure (primary) | dZdt_early | 1.17 +/- 1.62 | 0.860, 0.477, 0.503, 0.045, 0.361 | 1/5 |
| slow failure (secondary) | log_Z0_hat | 2.01 +/- 2.60 | 0.227, 0.135, 0.012, 0.882, 0.916 | 1/5 |
| slow failure (secondary) | A_hat | 0.28 +/- 0.25 | 0.985, 0.576, 0.762, 0.533, 0.431 | 0/5 |
| slow failure (secondary) | log_tau_hat | 0.23 +/- 0.31 | 0.760, 0.660, 0.377, 0.814, 0.836 | 0/5 |
| slow failure (secondary) | dZdt_early | 4.37 +/- 4.08 | 0.057, 0.294, <0.001, 0.258, 0.029 | 2/5 |

calibrated (sensitivity):

| Endpoint | Feature | Chi-square (1 df), mean +/- SD | p per seed | Seeds with p < 0.05 |
|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 18.94 +/- 21.29 | <0.001, 0.076, <0.001, <0.001, 0.402 | 3/5 |
| any failure (primary) | A_hat | 0.85 +/- 1.10 | 0.229, 0.114, 0.602, 1.000, 0.857 | 0/5 |
| any failure (primary) | log_tau_hat | 0.32 +/- 0.68 | 0.881, 0.215, 0.999, 0.863, 0.952 | 0/5 |
| any failure (primary) | dZdt_early | 0.55 +/- 0.63 | 0.966, 0.755, 0.628, 0.231, 0.325 | 0/5 |
| slow failure (secondary) | log_Z0_hat | 1.62 +/- 2.16 | 0.431, 0.125, 0.024, 0.914, 0.823 | 1/5 |
| slow failure (secondary) | A_hat | 0.72 +/- 0.88 | 0.747, 0.146, 0.302, 0.629, 0.788 | 0/5 |
| slow failure (secondary) | log_tau_hat | 0.93 +/- 1.29 | 0.944, 0.431, 0.077, 0.984, 0.338 | 0/5 |
| slow failure (secondary) | dZdt_early | 8.83 +/- 4.42 | 0.002, 0.105, <0.001, 0.008, 0.001 | 4/5 |

### Train feature correlations, original_mix

Pearson correlation of the prepared features on train channels.

| Feature | log_Z0_hat | A_hat | log_tau_hat | dZdt_early |
|---|---|---|---|---|
| log_Z0_hat | 1.00 +/- 0.00 | 0.11 +/- 0.00 | 0.07 +/- 0.01 | -0.06 +/- 0.01 |
| A_hat | 0.11 +/- 0.00 | 1.00 +/- 0.00 | 0.66 +/- 0.00 | 0.23 +/- 0.01 |
| log_tau_hat | 0.07 +/- 0.01 | 0.66 +/- 0.00 | 1.00 +/- 0.00 | -0.26 +/- 0.01 |
| dZdt_early | -0.06 +/- 0.01 | 0.23 +/- 0.01 | -0.26 +/- 0.01 | 1.00 +/- 0.00 |

### Winsorising, original_mix

Channels clipped at the train 0.5th and 99.5th percentiles:

| Rows | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean +/- SD |
|---|---|---|---|---|---|---|---|
| train | A_hat | 108 | 102 | 110 | 110 | 106 | 107.2 +/- 3.3 |
| train | dZdt_early | 108 | 102 | 110 | 110 | 106 | 107.2 +/- 3.3 |
| train | either feature | 184 | 171 | 183 | 188 | 182 | 181.6 +/- 6.3 |
| test | A_hat | 50 | 33 | 46 | 54 | 38 | 44.2 +/- 8.6 |
| test | dZdt_early | 64 | 23 | 45 | 56 | 43 | 46.2 +/- 15.5 |
| test | either feature | 96 | 48 | 83 | 92 | 69 | 77.6 +/- 19.5 |

Effect on Cox C. **Seed 1 only, as requested, so there is no SD:**

| Endpoint | Cox C, winsorised | Cox C, not winsorised | Difference |
|---|---|---|---|
| any failure (primary) | 0.5118 | 0.5117 | +0.0001 |
| slow failure (secondary) | 0.5463 | 0.5445 | +0.0018 |

### Threshold baseline, original_mix

| Quantity | mean +/- SD |
|---|---|
| Lower limit (kOhm) | 238.6 +/- 1.2 |
| Upper limit (kOhm) | 1029.4 +/- 8.5 |
| Test channels outside the band (%) | 5.0 +/- 0.3 |

The band is the 2.5th to 97.5th percentile of day-30 impedance on train arrays. **The fixed-band version is pending** (`threshold_band_kohm` is null in `config_model.json`). The simulator's absolute impedance parameters are still placeholders, so a fixed band in kOhm would mean nothing until a sourced value is given.
<!-- STAGE_B:END -->
