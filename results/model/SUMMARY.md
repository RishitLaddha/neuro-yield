# Modelling results

<!-- LIMITATION_SLOPE:START -->
## Failing calibration target (Limitations)

Slope of mean impedance, all measured channels, days 150 to 2000 (Barrese 2013, Sec. 4.6.1, Fig. 9/13; our interpretation of that regression). The other 11 calibration values pass.

| Config | Published (kOhm/day) | Simulated, mean +/- SD (seeds 1-5) | Error | Result |
|---|---|---|---|---|
| original_mix (primary) | -0.230 | -0.126 +/- 0.006 | -45.3% (too shallow) | FAIL |
| calibrated (sensitivity) | -0.230 | -0.096 +/- 0.005 | -58.2% (too shallow) | FAIL |

<!-- LIMITATION_SLOPE:END -->

<!-- FREEZE:START -->
## Config freeze

Frozen 2026-12-01 22:23 IST, before Stage C. No parameter changes after this. Stage C onwards checks these hashes before running.

**Edit after Stage E (2026-12-02):** only the `threshold_band_kohm_source` text in `config_model.json` was corrected (Chen 2023 wording). The band values `[50, 3000]` are unchanged (checked), so no result is affected. Its hash above is the new one. The other four hashes are unchanged.

| File | SHA-256 |
|---|---|
| config_calibrated.json | `e055dbae388ad68850fb2607eee607c4ba6e9d716df7f443007e97d98a7db7ab` |
| config_model.json | `c775ac2bd92c7d2dc9f35fecfedb4cfe502eb56c065afb13e94276753e9bcea8` |
| config_original_mix.json | `f6951d323a71f540d72a9b927ec901f2ac92290e439609367a9f66fc8706fea2` |
| config_positive_control.json | `4d7469539c7742c3f1fdda07b1676fd754bdbd8b4ae23331770db88290558d51` |
| config_positive_control_strong.json | `a21c9c470018d34a7b0b79c8046e9e173b8d9119d9aa2b249db9608c2ddd1cb3` |
<!-- FREEZE:END -->

<!-- STAGE_A:START -->
## Stage A: landmark set, features, survival curves

**Primary config: original_mix.** Sensitivity config: calibrated. Seeds [1, 2, 3, 4, 5], features from day <= 30. Landmark set: `end_day` > 30. Follow-up is censored at day 365. SD is across seeds.

**Endpoints.** The headline endpoint is **any failure** (primary). The secondary endpoint models the cause-specific hazard of slow failure; abrupt failures are competing events and are censored.

### Counts, fit quality and time, original_mix

| Quantity | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean +/- SD |
|---|---|---|---|---|---|---|
| Landmark channels (n) | 15,247 | 14,528 | 15,501 | 15,798 | 15,127 | 15,240 +/- 474 |
| Landmark arrays (n) | 166 | 159 | 170 | 173 | 165 | 167 +/- 5 |
| Train arrays (n) | 116 | 111 | 119 | 121 | 115 | 116 +/- 4 |
| Test arrays (n) | 50 | 48 | 51 | 52 | 50 | 50 +/- 1 |
| Train channels (n) | 10,612 | 10,145 | 10,814 | 10,997 | 10,549 | 10,623 +/- 320 |
| Test channels (n) | 4,635 | 4,383 | 4,687 | 4,801 | 4,578 | 4,617 +/- 154 |
| Primary events: any failure (n) | 10,063 | 9,711 | 10,728 | 10,907 | 10,413 | 10,364 +/- 487 |
| Primary events on test arrays (n) | 3,088 | 3,186 | 3,258 | 3,308 | 3,102 | 3,188 +/- 96 |
| Secondary events: slow failure (n) | 4,390 | 4,390 | 4,477 | 5,002 | 3,916 | 4,435 +/- 386 |
| Secondary events on test arrays (n) | 1,115 | 1,203 | 1,143 | 1,370 | 1,269 | 1,220 +/- 103 |
| Failed: abrupt_array (n) | 5,520 | 5,159 | 6,120 | 5,750 | 6,366 | 5,783 +/- 478 |
| Failed: abrupt_channel (n) | 153 | 162 | 131 | 155 | 131 | 146 +/- 14 |
| Failed: slow (n) | 4,390 | 4,390 | 4,477 | 5,002 | 3,916 | 4,435 +/- 386 |
| Censored: day_365 (n) | 3,913 | 3,812 | 3,157 | 3,631 | 3,645 | 3,632 +/- 290 |
| Censored: end_of_followup (n) | 1,259 | 997 | 1,613 | 1,256 | 1,061 | 1,237 +/- 240 |
| Censored: array_retired (n) | 12 | 8 | 3 | 4 | 8 | 7 +/- 4 |
| Fit failure rate (%) | 0.033 | 0.028 | 0.045 | 0.000 | 0.033 | 0.028 +/- 0.017 |
| tau_at_bound rate (%) | 9.097 | 9.210 | 9.045 | 8.963 | 9.341 | 9.131 +/- 0.148 |
| tau_at_bound, lower bound (%) | 8.913 | 8.969 | 8.825 | 8.767 | 9.103 | 8.915 +/- 0.131 |
| tau_at_bound, upper bound (%) | 0.184 | 0.241 | 0.219 | 0.196 | 0.238 | 0.216 +/- 0.025 |
| Fit R^2, 25th percentile | 0.639 | 0.636 | 0.635 | 0.627 | 0.636 | 0.635 +/- 0.005 |
| Fit R^2, median | 0.783 | 0.780 | 0.782 | 0.778 | 0.781 | 0.781 +/- 0.002 |
| Fit R^2, 75th percentile | 0.865 | 0.862 | 0.863 | 0.862 | 0.861 | 0.863 +/- 0.001 |
| Fit rmse (kOhm), 25th percentile | 45.4 | 45.3 | 45.8 | 46.1 | 45.5 | 45.6 +/- 0.3 |
| Fit rmse (kOhm), median | 62.2 | 63.2 | 63.3 | 63.6 | 63.0 | 63.1 +/- 0.5 |
| Fit rmse (kOhm), 75th percentile | 88.4 | 89.7 | 90.0 | 90.1 | 89.0 | 89.5 +/- 0.7 |
| 99.9th percentile of |A_hat| (kOhm) | 3,069.2 | 3,277.8 | 2,783.9 | 2,854.6 | 2,940.4 | 2,985.2 +/- 195.1 |
| Channels with A_hat < 0 (%) | 0.400 | 0.427 | 0.458 | 0.399 | 0.423 | 0.421 +/- 0.024 |
| Feature extraction time (s) | 14.0 | 14.9 | 17.2 | 14.8 | 14.5 | 15.1 +/- 1.2 |

**Reading the fit R^2.** R^2 and rmse are worked out per channel on its noisy readings (Z_meas, days 0 to 30). R^2 compares the residual with the spread of that channel's own readings. The median is moderately high (see the table) because the early rise is large relative to the noise: the median A_hat, about 400 kOhm, is about 6 times the median rmse. It does not show that Z0, A and tau are each recovered accurately, and it says nothing about predicting failure. With tau near 3 days and a reading every 3 days, most of the rise falls between the first two or three readings.

### Counts and fit quality, calibrated (sensitivity)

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
| Fit failure rate (%) | 0.033 | 0.028 | 0.045 | 0.000 | 0.033 | 0.028 +/- 0.017 |
| tau_at_bound rate (%) | 9.123 | 9.241 | 9.056 | 8.975 | 9.344 | 9.148 +/- 0.147 |
| tau_at_bound, lower bound (%) | 8.932 | 9.000 | 8.830 | 8.778 | 9.105 | 8.929 +/- 0.131 |
| tau_at_bound, upper bound (%) | 0.190 | 0.242 | 0.227 | 0.197 | 0.239 | 0.219 +/- 0.024 |
| Fit R^2, 25th percentile | 0.639 | 0.635 | 0.634 | 0.627 | 0.636 | 0.634 +/- 0.005 |
| Fit R^2, median | 0.783 | 0.780 | 0.782 | 0.778 | 0.781 | 0.781 +/- 0.002 |
| Fit R^2, 75th percentile | 0.865 | 0.862 | 0.863 | 0.862 | 0.861 | 0.862 +/- 0.002 |
| Fit rmse (kOhm), 25th percentile | 45.4 | 45.3 | 45.8 | 46.0 | 45.4 | 45.6 +/- 0.3 |
| Fit rmse (kOhm), median | 62.2 | 63.2 | 63.2 | 63.6 | 63.0 | 63.0 +/- 0.5 |
| Fit rmse (kOhm), 75th percentile | 88.3 | 89.7 | 90.0 | 90.1 | 89.0 | 89.4 +/- 0.8 |
| 99.9th percentile of |A_hat| (kOhm) | 3,070.1 | 3,278.1 | 2,784.3 | 2,881.7 | 2,940.6 | 2,991.0 +/- 191.0 |
| Channels with A_hat < 0 (%) | 0.401 | 0.421 | 0.460 | 0.393 | 0.424 | 0.420 +/- 0.026 |
| Feature extraction time (s) | 17.5 | 13.7 | 14.7 | 17.5 | 17.4 | 16.1 +/- 1.8 |

`tau_at_bound` means tau_hat is within 1% of a bound (1 or 365 days). Most such fits are at the 1-day bound: tau cannot be pinned down when the rise is nearly complete by the second reading.

### Features by true mechanism (diagnostic only)

The quartiles are worked out per seed, then averaged. The true mechanism is used only in this table. No model sees it.

| Feature | True mechanism | 25th percentile | Median | 75th percentile |
|---|---|---|---|---|
| Z0_hat (kOhm) | encapsulation | 200.75 +/- 2.83 | 274.36 +/- 3.99 | 372.50 +/- 7.35 |
| Z0_hat (kOhm) | insulation_leak | 202.71 +/- 3.24 | 275.78 +/- 3.67 | 377.29 +/- 5.70 |
| Z0_hat (kOhm) | neural_loss | 201.63 +/- 1.18 | 275.02 +/- 3.18 | 377.67 +/- 5.94 |
| A_hat (kOhm) | encapsulation | 286.32 +/- 2.86 | 404.84 +/- 3.94 | 568.90 +/- 4.86 |
| A_hat (kOhm) | insulation_leak | 287.51 +/- 1.04 | 408.76 +/- 1.44 | 574.00 +/- 3.59 |
| A_hat (kOhm) | neural_loss | 285.74 +/- 2.83 | 405.91 +/- 4.36 | 571.37 +/- 9.17 |
| tau_hat (days) | encapsulation | 2.13 +/- 0.02 | 3.20 +/- 0.03 | 4.92 +/- 0.06 |
| tau_hat (days) | insulation_leak | 2.10 +/- 0.03 | 3.18 +/- 0.04 | 4.84 +/- 0.05 |
| tau_hat (days) | neural_loss | 2.11 +/- 0.05 | 3.16 +/- 0.04 | 4.80 +/- 0.05 |
| dZdt_early (kOhm/day) | encapsulation | 19.71 +/- 0.08 | 29.12 +/- 0.31 | 42.30 +/- 0.16 |
| dZdt_early (kOhm/day) | insulation_leak | 19.83 +/- 0.24 | 29.38 +/- 0.16 | 42.45 +/- 0.27 |
| dZdt_early (kOhm/day) | neural_loss | 19.82 +/- 0.28 | 29.34 +/- 0.45 | 42.06 +/- 0.62 |
<!-- STAGE_A:END -->

<!-- STAGE_B:START -->
## Stage B: models

**Primary config: original_mix (0.30 / 0.40 / 0.30 mix). Sensitivity config: calibrated.** Seeds [1, 2, 3, 4, 5]. Trained on 70% of arrays and scored on the other 30%. Values are mean +/- SD over seeds unless marked otherwise. "Clearly above" means mean - 2 SD is above the reference.

**Endpoints.** The headline number is the **any-failure** endpoint. The secondary endpoint models the cause-specific hazard of slow failure; abrupt failures are competing events and are censored.

**Impedance values.** These results use the Barrese-based impedance values (see the config source strings). The earlier run on placeholder values was a pipeline check and is kept in `results/placeholder_run/`. 11 of 12 calibration values pass. The long-term impedance slope fails (see the README).

**encap_gamma** is 1 on the primary, sensitivity and positive-control configs. The strong positive control uses 10, chosen as the first of 3 and 10 with a mean oracle C of at least 0.80 (3 gave 0.797). It shows only that the pipeline can reach a high C. All results are conditional on encap_gamma, which has no published source.

### Gate: positive control and oracle

Harrell C on test arrays. The oracle is a Cox model on the true latent log Z0, A and log tau. **It uses truth. It is a diagnostic, never a reported model.** The positive controls have no abrupt failures and only encapsulation channels, so their two endpoints are the same.

| Config | Endpoint | Cox, fitted features | Oracle Cox (truth, diagnostic) | Fitted - oracle | Fitted C per seed | Oracle C per seed |
|---|---|---|---|---|---|---|
| positive_control | any = slow | 0.631 +/- 0.008 | 0.641 +/- 0.009 | -0.010 +/- 0.002 | 0.633, 0.641, 0.626, 0.621, 0.635 | 0.645, 0.649, 0.636, 0.628, 0.646 |
| positive_control_strong | any = slow | 0.827 +/- 0.007 | 0.908 +/- 0.005 | -0.081 +/- 0.006 | 0.823, 0.834, 0.828, 0.816, 0.834 | 0.912, 0.909, 0.907, 0.900, 0.910 |
| original_mix | any failure (primary) | 0.509 +/- 0.011 | 0.512 +/- 0.009 | -0.004 +/- 0.003 | 0.516, 0.490, 0.514, 0.517, 0.506 | 0.518, 0.496, 0.516, 0.517, 0.514 |
| original_mix | slow failure (secondary) | 0.547 +/- 0.012 | 0.552 +/- 0.010 | -0.005 +/- 0.005 | 0.557, 0.534, 0.549, 0.559, 0.536 | 0.563, 0.542, 0.560, 0.556, 0.540 |
| calibrated | any failure (primary) | 0.519 +/- 0.008 | 0.523 +/- 0.006 | -0.004 +/- 0.003 | 0.524, 0.506, 0.521, 0.526, 0.517 | 0.527, 0.513, 0.524, 0.527, 0.524 |
| calibrated | slow failure (secondary) | 0.572 +/- 0.010 | 0.580 +/- 0.011 | -0.008 +/- 0.004 | 0.581, 0.575, 0.568, 0.580, 0.557 | 0.591, 0.585, 0.579, 0.582, 0.562 |

Pass rules, checked on the positive control (encap_gamma = 1) only:
- PASS: |mean fitted C - mean oracle C| <= 0.05 (gap 0.010)
- PASS: fitted C clearly above 0.5 (mean - 2 SD = 0.615)
- PASS: oracle C clearly above 0.5 (mean - 2 SD = 0.623)

**Gate result: PASS**

### Harrell C on test arrays

Both band baselines give a risk of exactly 0 to every channel inside the band. Tied pairs count as one half, which holds their C near 0.5. The continuous baseline has no ties, so **it is the fair static comparison**.

| Config | Endpoint | Cox | RSF | Band percentile | Band fixed | Continuous |
|---|---|---|---|---|---|---|
| original_mix | any failure (primary) | 0.509 +/- 0.011 | 0.509 +/- 0.006 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.498 +/- 0.005 |
| original_mix | slow failure (secondary) | 0.547 +/- 0.012 | 0.534 +/- 0.012 | 0.502 +/- 0.007 | 0.500 +/- 0.001 | 0.504 +/- 0.011 |
| calibrated | any failure (primary) | 0.519 +/- 0.008 | 0.517 +/- 0.006 | 0.500 +/- 0.002 | 0.500 +/- 0.000 | 0.499 +/- 0.005 |
| calibrated | slow failure (secondary) | 0.572 +/- 0.010 | 0.560 +/- 0.011 | 0.504 +/- 0.006 | 0.500 +/- 0.001 | 0.505 +/- 0.011 |
| positive_control | any = slow | 0.631 +/- 0.008 | 0.632 +/- 0.009 | 0.503 +/- 0.003 | 0.500 +/- 0.001 | 0.514 +/- 0.005 |
| positive_control_strong | any = slow | 0.827 +/- 0.007 | 0.861 +/- 0.006 | 0.504 +/- 0.003 | 0.500 +/- 0.001 | 0.514 +/- 0.020 |

### Do the models beat the static baselines? (paired by seed)

| Config | Endpoint | Comparison | Difference in C | Seeds where model wins | Clearly beats it? |
|---|---|---|---|---|---|
| original_mix | any failure (primary) | Cox - Band percentile | 0.010 +/- 0.012 | 4/5 | NO |
| original_mix | any failure (primary) | Cox - Band fixed | 0.008 +/- 0.011 | 4/5 | NO |
| original_mix | any failure (primary) | Cox - Continuous | 0.011 +/- 0.007 | 4/5 | NO |
| original_mix | any failure (primary) | RSF - Band percentile | 0.010 +/- 0.008 | 4/5 | NO |
| original_mix | any failure (primary) | RSF - Band fixed | 0.009 +/- 0.007 | 4/5 | NO |
| original_mix | any failure (primary) | RSF - Continuous | 0.011 +/- 0.004 | 5/5 | yes |
| original_mix | slow failure (secondary) | Cox - Band percentile | 0.045 +/- 0.015 | 5/5 | yes |
| original_mix | slow failure (secondary) | Cox - Band fixed | 0.047 +/- 0.011 | 5/5 | yes |
| original_mix | slow failure (secondary) | Cox - Continuous | 0.043 +/- 0.011 | 5/5 | yes |
| original_mix | slow failure (secondary) | RSF - Band percentile | 0.032 +/- 0.018 | 5/5 | NO |
| original_mix | slow failure (secondary) | RSF - Band fixed | 0.034 +/- 0.012 | 5/5 | yes |
| original_mix | slow failure (secondary) | RSF - Continuous | 0.030 +/- 0.015 | 5/5 | yes |
| calibrated | any failure (primary) | Cox - Band percentile | 0.019 +/- 0.009 | 5/5 | yes |
| calibrated | any failure (primary) | Cox - Band fixed | 0.019 +/- 0.008 | 5/5 | yes |
| calibrated | any failure (primary) | Cox - Continuous | 0.020 +/- 0.005 | 5/5 | yes |
| calibrated | any failure (primary) | RSF - Band percentile | 0.017 +/- 0.008 | 5/5 | yes |
| calibrated | any failure (primary) | RSF - Band fixed | 0.016 +/- 0.006 | 5/5 | yes |
| calibrated | any failure (primary) | RSF - Continuous | 0.018 +/- 0.004 | 5/5 | yes |
| calibrated | slow failure (secondary) | Cox - Band percentile | 0.068 +/- 0.012 | 5/5 | yes |
| calibrated | slow failure (secondary) | Cox - Band fixed | 0.072 +/- 0.010 | 5/5 | yes |
| calibrated | slow failure (secondary) | Cox - Continuous | 0.067 +/- 0.013 | 5/5 | yes |
| calibrated | slow failure (secondary) | RSF - Band percentile | 0.056 +/- 0.013 | 5/5 | yes |
| calibrated | slow failure (secondary) | RSF - Band fixed | 0.060 +/- 0.010 | 5/5 | yes |
| calibrated | slow failure (secondary) | RSF - Continuous | 0.054 +/- 0.012 | 5/5 | yes |
| positive_control | any = slow | Cox - Band percentile | 0.128 +/- 0.010 | 5/5 | yes |
| positive_control | any = slow | Cox - Band fixed | 0.131 +/- 0.008 | 5/5 | yes |
| positive_control | any = slow | Cox - Continuous | 0.117 +/- 0.011 | 5/5 | yes |
| positive_control | any = slow | RSF - Band percentile | 0.129 +/- 0.011 | 5/5 | yes |
| positive_control | any = slow | RSF - Band fixed | 0.131 +/- 0.010 | 5/5 | yes |
| positive_control | any = slow | RSF - Continuous | 0.118 +/- 0.012 | 5/5 | yes |
| positive_control_strong | any = slow | Cox - Band percentile | 0.323 +/- 0.008 | 5/5 | yes |
| positive_control_strong | any = slow | Cox - Band fixed | 0.327 +/- 0.008 | 5/5 | yes |
| positive_control_strong | any = slow | Cox - Continuous | 0.313 +/- 0.016 | 5/5 | yes |
| positive_control_strong | any = slow | RSF - Band percentile | 0.357 +/- 0.006 | 5/5 | yes |
| positive_control_strong | any = slow | RSF - Band fixed | 0.361 +/- 0.007 | 5/5 | yes |
| positive_control_strong | any = slow | RSF - Continuous | 0.347 +/- 0.018 | 5/5 | yes |

Primary config (original_mix):
- any failure (primary): Cox **does NOT clearly beat** Band percentile (difference 0.010 +/- 0.012, wins 4/5 seeds)
- any failure (primary): Cox **does NOT clearly beat** Band fixed (difference 0.008 +/- 0.011, wins 4/5 seeds)
- any failure (primary): Cox **does NOT clearly beat** Continuous (difference 0.011 +/- 0.007, wins 4/5 seeds)
- any failure (primary): RSF **does NOT clearly beat** Band percentile (difference 0.010 +/- 0.008, wins 4/5 seeds)
- any failure (primary): RSF **does NOT clearly beat** Band fixed (difference 0.009 +/- 0.007, wins 4/5 seeds)
- any failure (primary): RSF **clearly beats** Continuous (difference 0.011 +/- 0.004, wins 5/5 seeds)
- slow failure (secondary): Cox **clearly beats** Band percentile (difference 0.045 +/- 0.015, wins 5/5 seeds)
- slow failure (secondary): Cox **clearly beats** Band fixed (difference 0.047 +/- 0.011, wins 5/5 seeds)
- slow failure (secondary): Cox **clearly beats** Continuous (difference 0.043 +/- 0.011, wins 5/5 seeds)
- slow failure (secondary): RSF **does NOT clearly beat** Band percentile (difference 0.032 +/- 0.018, wins 5/5 seeds)
- slow failure (secondary): RSF **clearly beats** Band fixed (difference 0.034 +/- 0.012, wins 5/5 seeds)
- slow failure (secondary): RSF **clearly beats** Continuous (difference 0.030 +/- 0.015, wins 5/5 seeds)

**How to read RSF's +0.011 over the continuous threshold (primary config, any failure):** it is statistically clear (wins 5/5 seeds; mean - 2 SD is above 0) but **practically negligible**: RSF's C is only 0.509, where 0.5 is chance.

### Negative control: features shuffled among train channels

Each seed's value is the mean of 20 shuffles. PASS means the 5-seed mean is within 0.05 of 0.5. Single shuffles vary more, because the sign of each fitted effect is random.

| Config | Endpoint | Test C | Range over single shuffles | Result |
|---|---|---|---|---|
| original_mix | any failure (primary) | 0.501 +/- 0.004 | 0.447 to 0.549 | PASS |
| original_mix | slow failure (secondary) | 0.501 +/- 0.005 | 0.440 to 0.569 | PASS |
| calibrated | any failure (primary) | 0.497 +/- 0.009 | 0.445 to 0.550 | PASS |
| calibrated | slow failure (secondary) | 0.499 +/- 0.013 | 0.423 to 0.588 | PASS |

### Cox hazard ratios, original_mix (primary)

Hazard ratio per 1 train SD. Brackets are 95% CIs from standard errors robust to clustering by array. Penalizer used in 0 of 30 fits (all converged without one). HRs are adjusted for the other features, which are correlated (see below).

| Endpoint | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | HR, mean +/- SD | Seeds where CI excludes 1 |
|---|---|---|---|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 1.06 (0.98 to 1.15) | 0.97 (0.89 to 1.06) | 1.03 (0.95 to 1.11) | 0.96 (0.89 to 1.04) | 1.05 (0.96 to 1.14) | 1.01 +/- 0.05 | 0/5 |
| any failure (primary) | A_hat | 1.08 (1.04 to 1.12) | 1.03 (0.99 to 1.08) | 1.03 (0.99 to 1.07) | 1.05 (1.02 to 1.09) | 1.00 (0.96 to 1.04) | 1.04 +/- 0.03 | 2/5 |
| any failure (primary) | log_tau_hat | 0.96 (0.94 to 0.99) | 0.97 (0.95 to 1.00) | 0.99 (0.96 to 1.01) | 0.98 (0.96 to 1.01) | 0.98 (0.95 to 1.00) | 0.98 +/- 0.01 | 1/5 |
| any failure (primary) | dZdt_early | 0.99 (0.95 to 1.02) | 1.03 (0.99 to 1.07) | 1.02 (0.98 to 1.07) | 1.02 (0.98 to 1.05) | 1.04 (1.00 to 1.08) | 1.02 +/- 0.02 | 1/5 |
| slow failure (secondary) | log_Z0_hat | 0.98 (0.91 to 1.06) | 0.96 (0.87 to 1.05) | 1.02 (0.94 to 1.11) | 0.98 (0.91 to 1.05) | 1.06 (0.97 to 1.16) | 1.00 +/- 0.04 | 0/5 |
| slow failure (secondary) | A_hat | 1.14 (1.09 to 1.20) | 1.05 (0.99 to 1.11) | 1.04 (0.99 to 1.10) | 1.08 (1.03 to 1.13) | 1.08 (1.02 to 1.15) | 1.08 +/- 0.04 | 3/5 |
| slow failure (secondary) | log_tau_hat | 0.94 (0.91 to 0.97) | 0.96 (0.93 to 1.00) | 0.99 (0.96 to 1.03) | 0.97 (0.94 to 1.00) | 0.96 (0.92 to 1.00) | 0.96 +/- 0.02 | 1/5 |
| slow failure (secondary) | dZdt_early | 0.99 (0.94 to 1.04) | 1.08 (1.02 to 1.14) | 1.09 (1.03 to 1.15) | 1.06 (1.01 to 1.12) | 1.06 (1.00 to 1.12) | 1.05 +/- 0.04 | 4/5 |

### Cox hazard ratios, calibrated (sensitivity)

| Endpoint | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | HR, mean +/- SD | Seeds where CI excludes 1 |
|---|---|---|---|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 1.07 (0.99 to 1.16) | 0.97 (0.90 to 1.06) | 1.03 (0.95 to 1.11) | 0.96 (0.89 to 1.03) | 1.05 (0.96 to 1.14) | 1.02 +/- 0.05 | 0/5 |
| any failure (primary) | A_hat | 1.10 (1.06 to 1.14) | 1.06 (1.01 to 1.10) | 1.05 (1.01 to 1.09) | 1.08 (1.04 to 1.12) | 1.02 (0.98 to 1.06) | 1.06 +/- 0.03 | 4/5 |
| any failure (primary) | log_tau_hat | 0.96 (0.94 to 0.98) | 0.97 (0.94 to 1.00) | 0.97 (0.95 to 1.00) | 0.98 (0.96 to 1.00) | 0.97 (0.95 to 1.00) | 0.97 +/- 0.01 | 3/5 |
| any failure (primary) | dZdt_early | 1.00 (0.97 to 1.04) | 1.04 (1.00 to 1.08) | 1.03 (0.99 to 1.08) | 1.02 (0.99 to 1.06) | 1.05 (1.01 to 1.09) | 1.03 +/- 0.02 | 1/5 |
| slow failure (secondary) | log_Z0_hat | 1.00 (0.93 to 1.08) | 0.96 (0.87 to 1.05) | 1.02 (0.94 to 1.10) | 0.98 (0.92 to 1.06) | 1.06 (0.97 to 1.15) | 1.00 +/- 0.04 | 0/5 |
| slow failure (secondary) | A_hat | 1.19 (1.14 to 1.25) | 1.10 (1.03 to 1.16) | 1.09 (1.03 to 1.16) | 1.14 (1.09 to 1.19) | 1.13 (1.07 to 1.20) | 1.13 +/- 0.04 | 5/5 |
| slow failure (secondary) | log_tau_hat | 0.93 (0.90 to 0.96) | 0.95 (0.91 to 0.99) | 0.97 (0.93 to 1.01) | 0.96 (0.93 to 1.00) | 0.95 (0.91 to 0.99) | 0.95 +/- 0.02 | 4/5 |
| slow failure (secondary) | dZdt_early | 1.01 (0.96 to 1.06) | 1.08 (1.03 to 1.14) | 1.10 (1.05 to 1.16) | 1.08 (1.03 to 1.13) | 1.08 (1.02 to 1.15) | 1.07 +/- 0.03 | 4/5 |

### Proportional-hazards check (scaled Schoenfeld, rank-transformed time)

**A log Z0 violation is likely an artefact:** part of Z0 is shared by a whole array, abrupt failures remove whole arrays at once, and the test ignores clustering. This explanation has not been tested separately.

Reported only. Violations are not fixed. The test uses an unclustered fit with the same coefficients, because lifelines mixes naive and robust variances when `cluster_col` is set. It ignores correlation within arrays, so its p-values are approximate and can be too small.

original_mix (primary):

| Endpoint | Feature | Chi-square (1 df), mean +/- SD | p per seed | Seeds with p < 0.05 |
|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 16.55 +/- 19.34 | <0.001, 0.051, <0.001, <0.001, 0.395 | 3/5 |
| any failure (primary) | A_hat | 1.08 +/- 1.03 | 0.568, 0.093, 0.308, 0.588, 0.338 | 0/5 |
| any failure (primary) | log_tau_hat | 1.35 +/- 1.16 | 0.764, 0.145, 0.163, 0.116, 0.743 | 0/5 |
| any failure (primary) | dZdt_early | 0.61 +/- 0.75 | 0.653, 0.166, 0.481, 0.510, 0.876 | 0/5 |
| slow failure (secondary) | log_Z0_hat | 1.85 +/- 2.10 | 0.304, 0.089, 0.025, 0.791, 0.657 | 1/5 |
| slow failure (secondary) | A_hat | 0.56 +/- 0.74 | 0.780, 0.745, 0.426, 0.692, 0.177 | 0/5 |
| slow failure (secondary) | log_tau_hat | 0.35 +/- 0.38 | 0.813, 0.758, 0.678, 0.485, 0.327 | 0/5 |
| slow failure (secondary) | dZdt_early | 1.52 +/- 1.25 | 0.083, 0.416, 0.097, 0.360, 0.553 | 0/5 |

calibrated (sensitivity):

| Endpoint | Feature | Chi-square (1 df), mean +/- SD | p per seed | Seeds with p < 0.05 |
|---|---|---|---|---|
| any failure (primary) | log_Z0_hat | 14.52 +/- 15.98 | <0.001, 0.041, <0.001, <0.001, 0.463 | 4/5 |
| any failure (primary) | A_hat | 1.50 +/- 1.99 | 0.881, 0.027, 0.430, 0.560, 0.205 | 1/5 |
| any failure (primary) | log_tau_hat | 1.06 +/- 1.07 | 0.507, 0.090, 0.283, 0.430, 0.631 | 0/5 |
| any failure (primary) | dZdt_early | 0.59 +/- 0.77 | 0.723, 0.171, 0.385, 0.667, 0.939 | 0/5 |
| slow failure (secondary) | log_Z0_hat | 1.48 +/- 1.77 | 0.646, 0.081, 0.053, 0.971, 0.517 | 0/5 |
| slow failure (secondary) | A_hat | 1.13 +/- 1.38 | 0.794, 0.062, 0.577, 0.431, 0.275 | 0/5 |
| slow failure (secondary) | log_tau_hat | 0.42 +/- 0.48 | 0.749, 0.279, 0.871, 0.434, 0.659 | 0/5 |
| slow failure (secondary) | dZdt_early | 2.25 +/- 1.85 | 0.025, 0.724, 0.087, 0.166, 0.260 | 1/5 |

### Train feature correlations, original_mix

Pearson correlation of the prepared features on train channels.

| Feature | log_Z0_hat | A_hat | log_tau_hat | dZdt_early |
|---|---|---|---|---|
| log_Z0_hat | 1.00 +/- 0.00 | 0.01 +/- 0.01 | 0.09 +/- 0.01 | -0.05 +/- 0.01 |
| A_hat | 0.01 +/- 0.01 | 1.00 +/- 0.00 | 0.22 +/- 0.01 | 0.77 +/- 0.01 |
| log_tau_hat | 0.09 +/- 0.01 | 0.22 +/- 0.01 | 1.00 +/- 0.00 | -0.04 +/- 0.01 |
| dZdt_early | -0.05 +/- 0.01 | 0.77 +/- 0.01 | -0.04 +/- 0.01 | 1.00 +/- 0.00 |

### Winsorising, original_mix

Channels clipped at the train 0.5th and 99.5th percentiles:

| Rows | Feature | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean +/- SD |
|---|---|---|---|---|---|---|---|
| train | A_hat | 108 | 102 | 110 | 110 | 106 | 107.2 +/- 3.3 |
| train | dZdt_early | 108 | 102 | 110 | 110 | 106 | 107.2 +/- 3.3 |
| train | either feature | 175 | 170 | 172 | 189 | 179 | 177.0 +/- 7.5 |
| test | A_hat | 48 | 34 | 37 | 67 | 42 | 45.6 +/- 13.1 |
| test | dZdt_early | 59 | 26 | 46 | 56 | 45 | 46.4 +/- 12.9 |
| test | either feature | 84 | 49 | 72 | 103 | 72 | 76.0 +/- 19.7 |

Effect on Cox C. **Seed 1 only, as requested, so there is no SD:**

| Endpoint | Cox C, winsorised | Cox C, not winsorised | Difference |
|---|---|---|---|
| any failure (primary) | 0.5159 | 0.5158 | +0.0000 |
| slow failure (secondary) | 0.5567 | 0.5525 | +0.0041 |

### Static baselines, original_mix

All three use only the day-30 reading. Band risk is the distance outside the band in log(Z), and 0 inside. Percentile band: 2.5th to 97.5th percentile on train arrays. Fixed band: 50 to 3000 kOhm (`config_model.json`). The 50 kOhm limit is adapted from a population-level "shunted to ground" value in Barrese 2013, Fig. 13, used here per channel. The 3000 kOhm limit is from Chen et al. 2023, Sec. 3.6, where above 3000 kOhm is the authors' stated assumption for a nonfunctional channel (their tips were iridium oxide). Continuous: |log Z - log(train median Z)|.

| Quantity | mean +/- SD |
|---|---|
| Train median of day-30 Z (kOhm) | 702.8 +/- 3.3 |
| Band percentile: lower limit (kOhm) | 335.8 +/- 2.2 |
| Band percentile: upper limit (kOhm) | 1500.7 +/- 11.9 |
| Band percentile: test channels flagged (%) | 4.7 +/- 0.3 |
| Band percentile: test channels below the lower limit (n) | 109.6 +/- 4.0 |
| Band percentile: test channels above the upper limit (n) | 109.6 +/- 14.6 |
| Band fixed: lower limit (kOhm) | 50.0 +/- 0.0 |
| Band fixed: upper limit (kOhm) | 3000.0 +/- 0.0 |
| Band fixed: test channels flagged (%) | 0.1 +/- 0.1 |
| Band fixed: test channels below the lower limit (n) | 0.0 +/- 0.0 |
| Band fixed: test channels above the upper limit (n) | 6.4 +/- 2.2 |
<!-- STAGE_B:END -->

<!-- STAGE_C:START -->
## Stage C: metrics on test arrays

**Primary config: original_mix. Sensitivity config: calibrated.** Seeds [1, 2, 3, 4, 5], mean +/- SD. **Any failure is the headline endpoint.** The secondary endpoint models the cause-specific hazard of slow failure; abrupt failures are competing events and are censored. Harrell C was checked against Stage B and matches.

### Discrimination

Uno C is truncated at 334 days, with censoring weights from train arrays. AUC is cumulative/dynamic, at days after the day-30 landmark. **The requested 365 days after the landmark is past the end of follow-up (335 days), so 334 is used.** The original plan's 60 and 152 days (implant days 90 and 182) are in the CSV files. For the AUC only, failures after day 334 count as still working at day 334. The weights assume censoring unrelated to risk; for the secondary endpoint this includes abrupt failures.

| Config | Endpoint | Model | Harrell C | Uno C | AUC at 90 d | AUC at 180 d | AUC at 334 d |
|---|---|---|---|---|---|---|---|
| original_mix | any failure (primary) | Cox | 0.509 +/- 0.011 | 0.509 +/- 0.011 | 0.507 +/- 0.020 | 0.514 +/- 0.018 | 0.528 +/- 0.013 |
| original_mix | any failure (primary) | RSF | 0.509 +/- 0.006 | 0.509 +/- 0.006 | 0.511 +/- 0.010 | 0.513 +/- 0.008 | 0.518 +/- 0.011 |
| original_mix | any failure (primary) | Band percentile | 0.499 +/- 0.002 | 0.499 +/- 0.002 | 0.499 +/- 0.002 | 0.498 +/- 0.003 | 0.498 +/- 0.005 |
| original_mix | any failure (primary) | Band fixed | 0.500 +/- 0.000 | 0.500 +/- 0.000 | 0.500 +/- 0.001 | 0.500 +/- 0.001 | 0.500 +/- 0.001 |
| original_mix | any failure (primary) | Continuous | 0.498 +/- 0.005 | 0.498 +/- 0.005 | 0.499 +/- 0.004 | 0.497 +/- 0.012 | 0.500 +/- 0.009 |
| original_mix | slow failure (secondary) | Cox | 0.547 +/- 0.012 | 0.543 +/- 0.010 | 0.560 +/- 0.019 | 0.554 +/- 0.016 | 0.554 +/- 0.007 |
| original_mix | slow failure (secondary) | RSF | 0.534 +/- 0.012 | 0.529 +/- 0.011 | 0.551 +/- 0.016 | 0.536 +/- 0.019 | 0.534 +/- 0.014 |
| original_mix | slow failure (secondary) | Band percentile | 0.502 +/- 0.007 | 0.501 +/- 0.007 | 0.505 +/- 0.010 | 0.501 +/- 0.009 | 0.500 +/- 0.008 |
| original_mix | slow failure (secondary) | Band fixed | 0.500 +/- 0.001 | 0.500 +/- 0.000 | 0.500 +/- 0.001 | 0.501 +/- 0.001 | 0.500 +/- 0.001 |
| original_mix | slow failure (secondary) | Continuous | 0.504 +/- 0.011 | 0.502 +/- 0.013 | 0.505 +/- 0.010 | 0.502 +/- 0.021 | 0.504 +/- 0.016 |
| calibrated | any failure (primary) | Cox | 0.519 +/- 0.008 | 0.519 +/- 0.008 | 0.518 +/- 0.013 | 0.529 +/- 0.011 | 0.545 +/- 0.010 |
| calibrated | any failure (primary) | RSF | 0.517 +/- 0.006 | 0.517 +/- 0.006 | 0.518 +/- 0.012 | 0.526 +/- 0.007 | 0.534 +/- 0.007 |
| calibrated | any failure (primary) | Band percentile | 0.500 +/- 0.002 | 0.500 +/- 0.002 | 0.500 +/- 0.003 | 0.500 +/- 0.003 | 0.498 +/- 0.005 |
| calibrated | any failure (primary) | Band fixed | 0.500 +/- 0.000 | 0.500 +/- 0.000 | 0.500 +/- 0.001 | 0.500 +/- 0.001 | 0.500 +/- 0.001 |
| calibrated | any failure (primary) | Continuous | 0.499 +/- 0.005 | 0.499 +/- 0.005 | 0.500 +/- 0.005 | 0.499 +/- 0.013 | 0.498 +/- 0.009 |
| calibrated | slow failure (secondary) | Cox | 0.572 +/- 0.010 | 0.564 +/- 0.009 | 0.592 +/- 0.016 | 0.583 +/- 0.008 | 0.577 +/- 0.005 |
| calibrated | slow failure (secondary) | RSF | 0.560 +/- 0.011 | 0.553 +/- 0.010 | 0.580 +/- 0.013 | 0.565 +/- 0.016 | 0.562 +/- 0.008 |
| calibrated | slow failure (secondary) | Band percentile | 0.504 +/- 0.006 | 0.502 +/- 0.006 | 0.506 +/- 0.011 | 0.504 +/- 0.007 | 0.500 +/- 0.007 |
| calibrated | slow failure (secondary) | Band fixed | 0.500 +/- 0.001 | 0.500 +/- 0.000 | 0.501 +/- 0.001 | 0.501 +/- 0.001 | 0.500 +/- 0.001 |
| calibrated | slow failure (secondary) | Continuous | 0.505 +/- 0.011 | 0.502 +/- 0.012 | 0.510 +/- 0.012 | 0.506 +/- 0.021 | 0.501 +/- 0.015 |

**RSF's edge over the continuous threshold on any failure (primary config) is statistically clear but practically negligible** (Harrell C about +0.011, with RSF only about 0.51).

### Calibration at day 365 (Cox and RSF only)

The static baselines give no probability, so they are excluded.

| Config | Endpoint | Model | Mean predicted risk by day 365 (%) | Observed, Kaplan-Meier (%) | Mean abs(predicted - observed) over deciles (points) | Predicted risk, top minus bottom decile (points) | Observed risk, top minus bottom decile (points) |
|---|---|---|---|---|---|---|---|
| original_mix | any failure (primary) | Cox | 70.7 +/- 3.4 | 71.9 +/- 1.9 | 3.0 +/- 2.9 | 8.8 +/- 1.8 | 7.0 +/- 2.5 |
| original_mix | any failure (primary) | RSF | 71.0 +/- 3.3 | 71.9 +/- 1.9 | 4.0 +/- 2.4 | 16.1 +/- 1.6 | 5.6 +/- 3.4 |
| original_mix | slow failure (secondary) | Cox | 47.5 +/- 4.4 | 45.2 +/- 4.1 | 6.4 +/- 2.7 | 15.3 +/- 1.0 | 15.5 +/- 1.3 |
| original_mix | slow failure (secondary) | RSF | 47.8 +/- 4.4 | 45.2 +/- 4.1 | 6.9 +/- 2.6 | 23.8 +/- 1.1 | 11.5 +/- 1.9 |
| calibrated | any failure (primary) | Cox | 70.6 +/- 3.4 | 72.1 +/- 1.9 | 3.6 +/- 2.7 | 11.8 +/- 2.1 | 10.0 +/- 3.0 |
| calibrated | any failure (primary) | RSF | 70.9 +/- 3.4 | 72.1 +/- 1.9 | 3.6 +/- 2.7 | 18.3 +/- 1.8 | 9.1 +/- 1.7 |
| calibrated | slow failure (secondary) | Cox | 47.4 +/- 4.1 | 45.6 +/- 4.2 | 6.6 +/- 2.2 | 21.9 +/- 1.9 | 21.5 +/- 3.1 |
| calibrated | slow failure (secondary) | RSF | 47.6 +/- 4.2 | 45.6 +/- 4.2 | 6.7 +/- 2.8 | 28.3 +/- 1.4 | 16.2 +/- 3.3 |

### Lead time at matched false-alarm rate (any failure)

**Continuous monitor:** reads every reading after day 30 and flags at the second consecutive reading outside the train percentile band. A flag on or after the failure day is a miss. **FAR** is the share of channels still working after day 365 that get flagged by day 365. Cox, RSF and the continuous baseline flag at day 30, with a cut-off set on train survivors to match the monitor's train FAR. The two static bands use their own rule (outside the band), so **their FAR is not matched**.

Monitor FAR (%):

| Config | train | test |
|---|---|---|
| original_mix | 15.1 +/- 1.0 | 14.7 +/- 2.1 |
| calibrated | 13.6 +/- 1.0 | 14.2 +/- 1.3 |

Results on test arrays:

| Config | Method | FAR (%) | Sensitivity (%) | Sensitivity - FAR (points) | Lead time, 25th percentile (days) | Lead time, median (days) | Lead time, 75th percentile (days) | Caught failures (n) |
|---|---|---|---|---|---|---|---|---|
| original_mix | Continuous monitor | 14.7 +/- 2.1 | 6.6 +/- 0.6 | -8.1 +/- 2.0 | 35 +/- 7 | 74 +/- 13 | 134 +/- 11 | 210 +/- 16 |
| original_mix | Cox | 15.3 +/- 1.3 | 18.0 +/- 1.3 | 2.7 +/- 1.1 | 42 +/- 16 | 91 +/- 18 | 164 +/- 11 | 572 +/- 39 |
| original_mix | RSF | 31.5 +/- 5.1 | 33.9 +/- 4.5 | 2.4 +/- 1.9 | 43 +/- 15 | 90 +/- 16 | 165 +/- 11 | 1082 +/- 144 |
| original_mix | Continuous | 14.6 +/- 1.0 | 14.3 +/- 0.8 | -0.3 +/- 0.9 | 42 +/- 16 | 92 +/- 20 | 169 +/- 13 | 455 +/- 21 |
| original_mix | Band percentile | 5.0 +/- 0.8 | 4.6 +/- 0.4 | -0.4 +/- 1.0 | 41 +/- 16 | 92 +/- 21 | 167 +/- 28 | 146 +/- 13 |
| original_mix | Band fixed | 0.1 +/- 0.1 | 0.2 +/- 0.1 | 0.0 +/- 0.2 | 43 +/- 26 | 84 +/- 44 | 115 +/- 28 | 5 +/- 2 |
| calibrated | Continuous monitor | 14.2 +/- 1.3 | 6.4 +/- 0.5 | -7.9 +/- 1.4 | 34 +/- 9 | 74 +/- 14 | 130 +/- 12 | 203 +/- 10 |
| calibrated | Cox | 13.4 +/- 1.4 | 17.6 +/- 1.5 | 4.2 +/- 0.3 | 40 +/- 14 | 88 +/- 18 | 160 +/- 11 | 562 +/- 46 |
| calibrated | RSF | 26.6 +/- 2.9 | 30.8 +/- 3.7 | 4.2 +/- 1.2 | 43 +/- 15 | 91 +/- 18 | 161 +/- 13 | 984 +/- 122 |
| calibrated | Continuous | 12.9 +/- 2.0 | 12.8 +/- 0.9 | -0.1 +/- 1.1 | 42 +/- 16 | 90 +/- 20 | 162 +/- 15 | 408 +/- 28 |
| calibrated | Band percentile | 5.0 +/- 0.7 | 4.6 +/- 0.4 | -0.4 +/- 1.0 | 40 +/- 17 | 87 +/- 23 | 155 +/- 29 | 148 +/- 13 |
| calibrated | Band fixed | 0.1 +/- 0.1 | 0.1 +/- 0.1 | 0.0 +/- 0.1 | 36 +/- 25 | 77 +/- 46 | 115 +/- 32 | 5 +/- 2 |

**How to read lead time:** for flags issued at day 30, random flagging would give sensitivity equal to FAR, and a lead time close to the usual time to failure after day 30 (below). So a long lead time is useful only if sensitivity is well above FAR. The models' median lead times match that reference.

**Sensitivity minus FAR is not a chance comparison for the monitor.** Survivors are read all year, but failing channels only until they fail, so survivors get more chances to be flagged. Its low sensitivity at this FAR is still a real result for this rule.

**RSF's false-alarm rate did not transfer.** Its cut-off was matched on train survivors, as planned, but the test FAR is about twice the monitor's (see the table). A likely cause, not tested, is that a forest scores the rows it was trained on differently from new rows. The cut-off was not changed after seeing test results. Compare RSF by sensitivity minus FAR, not by sensitivity.

| Config | Lead time, median (days) |
|---|---|
| original_mix | 91 +/- 18 |
| calibrated | 90 +/- 18 |
<!-- STAGE_C:END -->

<!-- STAGE_D:START -->
## Stage D: crash share x mechanism mix

**Primary config: original_mix** with two settings changed per cell, in memory (frozen files untouched). Seeds [1, 2, 3, 4, 5], 5 seeds per cell, test arrays, mean +/- SD, Uno C. Rows: abrupt-hazard multiplier x0, x1, x4 (x1 is the primary). Columns: encapsulation weight 0, 0.30, 0.70, with neural loss fixed at 0.30 and leak taking the rest. The **achieved crash share** (abrupt array failures among failures in days 30 to 365, measured from truth) is what the figure uses, not the multiplier. **The calibrated config's mix is not on this grid.** The primary cell reproduces Stage C exactly. Cox converged without a penalizer in every fit. **RSF is not in the grid** (about 54 extra minutes); at the primary point its Uno C is 0.509 +/- 0.006 (any failure) and 0.529 +/- 0.011 (slow failure).

**Any failure is the headline endpoint.** The secondary endpoint models the cause-specific hazard of slow failure; abrupt failures are competing events and are censored. "Clearly beats" means the mean paired difference minus 2 SD is above 0.

### any failure (primary)

| Crash multiplier | Achieved crash share (%) | Encapsulation / leak weight | Cox | Band percentile | Band fixed | Continuous | Cox - Continuous | Cox wins | Clearly beats Continuous? |
|---|---|---|---|---|---|---|---|---|---|
| x0 | 0.0 +/- 0.0 | 0.00 / 0.70 | 0.491 +/- 0.013 | 0.498 +/- 0.001 | 0.500 +/- 0.000 | 0.499 +/- 0.005 | -0.008 +/- 0.013 | 2/5 | NO |
| x0 | 0.0 +/- 0.0 | 0.30 / 0.40 | 0.531 +/- 0.003 | 0.499 +/- 0.000 | 0.500 +/- 0.000 | 0.502 +/- 0.005 | 0.030 +/- 0.006 | 5/5 | yes |
| x0 | 0.0 +/- 0.0 | 0.70 / 0.00 | 0.585 +/- 0.006 | 0.500 +/- 0.001 | 0.500 +/- 0.000 | 0.504 +/- 0.008 | 0.080 +/- 0.008 | 5/5 | yes |
| x1 | 57.0 +/- 3.6 | 0.00 / 0.70 | 0.489 +/- 0.020 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.498 +/- 0.004 | -0.010 +/- 0.016 | 2/5 | NO |
| x1 (primary) | 55.8 +/- 3.4 | 0.30 / 0.40 (primary) | 0.509 +/- 0.011 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.498 +/- 0.005 | 0.011 +/- 0.007 | 4/5 | NO |
| x1 | 54.1 +/- 3.5 | 0.70 / 0.00 | 0.535 +/- 0.007 | 0.500 +/- 0.002 | 0.500 +/- 0.000 | 0.501 +/- 0.005 | 0.034 +/- 0.005 | 5/5 | yes |
| x4 | 90.0 +/- 0.6 | 0.00 / 0.70 | 0.504 +/- 0.022 | 0.499 +/- 0.001 | 0.500 +/- 0.001 | 0.495 +/- 0.007 | 0.009 +/- 0.024 | 3/5 | NO |
| x4 | 88.8 +/- 0.5 | 0.30 / 0.40 | 0.503 +/- 0.024 | 0.500 +/- 0.001 | 0.500 +/- 0.001 | 0.496 +/- 0.006 | 0.007 +/- 0.025 | 3/5 | NO |
| x4 | 87.0 +/- 0.2 | 0.70 / 0.00 | 0.507 +/- 0.022 | 0.500 +/- 0.002 | 0.500 +/- 0.001 | 0.496 +/- 0.006 | 0.011 +/- 0.023 | 4/5 | NO |

### slow failure (secondary)

| Crash multiplier | Achieved crash share (%) | Encapsulation / leak weight | Cox | Band percentile | Band fixed | Continuous | Cox - Continuous | Cox wins | Clearly beats Continuous? |
|---|---|---|---|---|---|---|---|---|---|
| x0 | 0.0 +/- 0.0 | 0.00 / 0.70 | 0.490 +/- 0.012 | 0.498 +/- 0.001 | 0.500 +/- 0.000 | 0.499 +/- 0.004 | -0.009 +/- 0.011 | 2/5 | NO |
| x0 | 0.0 +/- 0.0 | 0.30 / 0.40 | 0.534 +/- 0.003 | 0.498 +/- 0.001 | 0.500 +/- 0.000 | 0.502 +/- 0.004 | 0.031 +/- 0.004 | 5/5 | yes |
| x0 | 0.0 +/- 0.0 | 0.70 / 0.00 | 0.588 +/- 0.006 | 0.500 +/- 0.001 | 0.500 +/- 0.000 | 0.505 +/- 0.007 | 0.083 +/- 0.007 | 5/5 | yes |
| x1 | 57.0 +/- 3.6 | 0.00 / 0.70 | 0.502 +/- 0.019 | 0.501 +/- 0.006 | 0.500 +/- 0.001 | 0.504 +/- 0.013 | -0.002 +/- 0.018 | 2/5 | NO |
| x1 (primary) | 55.8 +/- 3.4 | 0.30 / 0.40 (primary) | 0.543 +/- 0.010 | 0.501 +/- 0.007 | 0.500 +/- 0.000 | 0.502 +/- 0.013 | 0.041 +/- 0.011 | 5/5 | yes |
| x1 | 54.1 +/- 3.5 | 0.70 / 0.00 | 0.597 +/- 0.010 | 0.502 +/- 0.005 | 0.500 +/- 0.001 | 0.506 +/- 0.012 | 0.091 +/- 0.015 | 5/5 | yes |
| x4 | 90.0 +/- 0.6 | 0.00 / 0.70 | 0.496 +/- 0.029 | 0.506 +/- 0.007 | 0.499 +/- 0.001 | 0.518 +/- 0.034 | -0.022 +/- 0.052 | 3/5 | NO |
| x4 | 88.8 +/- 0.5 | 0.30 / 0.40 | 0.534 +/- 0.025 | 0.504 +/- 0.012 | 0.499 +/- 0.001 | 0.514 +/- 0.039 | 0.020 +/- 0.043 | 4/5 | NO |
| x4 | 87.0 +/- 0.2 | 0.70 / 0.00 | 0.595 +/- 0.019 | 0.507 +/- 0.010 | 0.500 +/- 0.001 | 0.509 +/- 0.023 | 0.086 +/- 0.027 | 5/5 | yes |

**RSF's +0.011 over the continuous threshold at the primary point (any failure) is statistically clear but practically negligible.**
<!-- STAGE_D:END -->

<!-- STAGE_E_A:START -->
## Stage E (a): window and noise stress tests

**Primary config: original_mix**, seeds [1, 2, 3, 4, 5], test arrays, Uno C (mean +/- SD), one change at a time. **Window:** features from days 0 to W only (labels and the day-30 landmark unchanged). **Noise:** measurement noise 20% and 30% instead of 10%, set in memory (frozen files untouched). The window 30 / noise x1 row is Stage C. The continuous, band and fixed-band baselines use the **day-30 reading**, so in the window tests the models see less data than they do; the same-window continuous threshold (last reading inside the window) is in the last column. "Clearly beats" means the mean paired difference minus 2 SD is above 0. **Any failure is the headline endpoint.**

### any failure (primary)

| Setting | Cox | RSF | Continuous | Band percentile | Band fixed | Continuous (day-W reading) | Cox - Continuous | Cox clearly beats it? | RSF - Continuous | RSF clearly beats it? |
|---|---|---|---|---|---|---|---|---|---|---|
| window 30 d (Stage C) | 0.509 +/- 0.011 | 0.509 +/- 0.006 | 0.498 +/- 0.005 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | same | 0.011 +/- 0.007 (4/5) | NO | 0.011 +/- 0.004 (5/5) | yes |
| window 21 d | 0.510 +/- 0.010 | 0.507 +/- 0.006 | 0.498 +/- 0.005 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.498 +/- 0.003 | 0.011 +/- 0.007 (5/5) | NO | 0.009 +/- 0.004 (5/5) | yes |
| window 14 d | 0.508 +/- 0.011 | 0.509 +/- 0.006 | 0.498 +/- 0.005 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.498 +/- 0.003 | 0.009 +/- 0.008 (4/5) | NO | 0.010 +/- 0.004 (5/5) | yes |
| window 7 d | 0.509 +/- 0.010 | 0.507 +/- 0.008 | 0.498 +/- 0.005 | 0.499 +/- 0.002 | 0.500 +/- 0.000 | 0.495 +/- 0.003 | 0.010 +/- 0.007 (5/5) | NO | 0.009 +/- 0.005 (5/5) | NO |
| noise x2 (20%) | 0.507 +/- 0.010 | 0.503 +/- 0.007 | 0.500 +/- 0.003 | 0.499 +/- 0.003 | 0.500 +/- 0.000 | 0.500 +/- 0.003 | 0.008 +/- 0.008 (4/5) | NO | 0.004 +/- 0.006 (3/5) | NO |
| noise x3 (30%) | 0.506 +/- 0.009 | 0.503 +/- 0.007 | 0.500 +/- 0.002 | 0.500 +/- 0.003 | 0.500 +/- 0.000 | 0.500 +/- 0.002 | 0.006 +/- 0.008 (4/5) | NO | 0.003 +/- 0.006 (2/5) | NO |

### slow failure (secondary)

| Setting | Cox | RSF | Continuous | Band percentile | Band fixed | Continuous (day-W reading) | Cox - Continuous | Cox clearly beats it? | RSF - Continuous | RSF clearly beats it? |
|---|---|---|---|---|---|---|---|---|---|---|
| window 30 d (Stage C) | 0.543 +/- 0.010 | 0.529 +/- 0.011 | 0.502 +/- 0.013 | 0.501 +/- 0.007 | 0.500 +/- 0.000 | same | 0.041 +/- 0.011 (5/5) | yes | 0.027 +/- 0.016 (5/5) | NO |
| window 21 d | 0.542 +/- 0.008 | 0.530 +/- 0.009 | 0.502 +/- 0.013 | 0.501 +/- 0.007 | 0.500 +/- 0.000 | 0.501 +/- 0.013 | 0.040 +/- 0.010 (5/5) | yes | 0.028 +/- 0.017 (5/5) | NO |
| window 14 d | 0.540 +/- 0.009 | 0.531 +/- 0.008 | 0.502 +/- 0.013 | 0.501 +/- 0.007 | 0.500 +/- 0.000 | 0.500 +/- 0.008 | 0.037 +/- 0.012 (5/5) | yes | 0.029 +/- 0.012 (5/5) | yes |
| window 7 d | 0.541 +/- 0.012 | 0.529 +/- 0.008 | 0.502 +/- 0.013 | 0.501 +/- 0.007 | 0.500 +/- 0.000 | 0.499 +/- 0.014 | 0.039 +/- 0.014 (5/5) | yes | 0.026 +/- 0.011 (5/5) | yes |
| noise x2 (20%) | 0.533 +/- 0.009 | 0.528 +/- 0.005 | 0.503 +/- 0.011 | 0.501 +/- 0.006 | 0.500 +/- 0.000 | 0.503 +/- 0.011 | 0.030 +/- 0.010 (5/5) | yes | 0.024 +/- 0.013 (5/5) | NO |
| noise x3 (30%) | 0.524 +/- 0.008 | 0.523 +/- 0.006 | 0.504 +/- 0.008 | 0.501 +/- 0.005 | 0.501 +/- 0.001 | 0.504 +/- 0.008 | 0.021 +/- 0.009 (5/5) | yes | 0.019 +/- 0.008 (5/5) | yes |

**Where the models stop beating the continuous threshold:**

- any failure (primary): Cox clearly beats the continuous threshold in none of the settings.
- any failure (primary): RSF clearly beats the continuous threshold in window 30 d, window 21 d, window 14 d.
- slow failure (secondary): Cox clearly beats the continuous threshold in window 30 d, window 21 d, window 14 d, window 7 d, noise x2 (20%), noise x3 (30%).
- slow failure (secondary): RSF clearly beats the continuous threshold in window 14 d, window 7 d, noise x3 (30%).

**How to read this.** For any failure, every difference from the continuous threshold is 0.003 to 0.011 in C: **statistically clear in some cells but practically negligible everywhere**, and where the "clearly beats" flag flips (for example RSF at window 7 d versus 30 d) the change is within seed-to-seed noise, not a trend. Cutting the window from 30 to 7 days barely changes Cox or RSF, probably because the early rise has mostly finished within a few days (median tau is 3 days); this was not tested separately. The one systematic trend is noise: slow-failure Cox falls as noise rises. Fits get less stable with fewer readings or more noise (tau at a bound, table below).

Cox needed the 0.01 penalizer in 0 fits.

### Fit quality in each setting

For reference, the 30-day window (Stage A, same primary config) has 9.1% of tau fits at a bound and a fit failure rate of 0.03%.

| Setting | Fit failure rate (%) | tau_at_bound rate (%) | Labels identical to primary |
|---|---|---|---|
| window 21 d | 0.0 +/- 0.0 | 9.7 +/- 0.2 | 5/5 |
| window 14 d | 0.0 +/- 0.0 | 10.7 +/- 0.2 | 5/5 |
| window 7 d | 0.0 +/- 0.0 | 20.9 +/- 0.3 | 5/5 |
| noise x2 (20%) | 0.1 +/- 0.0 | 17.2 +/- 0.3 | 5/5 |
| noise x3 (30%) | 0.1 +/- 0.0 | 22.8 +/- 0.4 | 5/5 |
<!-- STAGE_E_A:END -->

<!-- STAGE_E_B:START -->
## Stage E (b): compute scaling

Seed 1, primary config with `n_arrays` changed in memory, MacBook Air M2, 8 GB RAM. Each stage ran in its own process (simulate; features with 4 workers; models = Cox + RSF on the any-failure endpoint + baselines). Stop rule: first size with peak RAM over 5 GB. Peak RAM is the larger of the stage's own maximum and the summed memory of the stage and its workers (an upper bound).

| Arrays | simulate: Wall time (s) | simulate: Peak RAM (GB) | features: Wall time (s) | features: Peak RAM (GB) | models: Wall time (s) | models: Peak RAM (GB) |
|---|---|---|---|---|---|---|
| 200 | 0.4 | 0.47 | 18.3 | 0.87 | 49.5 | 0.36 |
| 400 | 0.8 | 0.7 | 43.9 | 0.92 | 207.8 | 0.62 |
| 800 | 1.4 | 1.15 | 69.7 | 1.0 | 948.0 | 0.87 |

**Result: no size exceeded 5 GB or failed, so nothing broke up to 800 arrays.**
<!-- STAGE_E_B:END -->
