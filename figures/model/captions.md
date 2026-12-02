# Figure captions

<!-- fig_km_cumulative_incidence:START -->
## fig_km_cumulative_incidence

**Most channels that work at day 30 fail within the first year, and abrupt array failures, which impedance cannot predict by design, are the largest cause.** Left: Kaplan-Meier estimate for the primary endpoint (any failure). Survival at day 365 is 28.8 +/- 2.3%. Right: Aalen-Johansen cumulative incidence by failure type. At day 365: abrupt array 39.1 +/- 3.2%, slow 31.1 +/- 2.2%, broken wire 1.0 +/- 0.1%. Solid lines are seed 1. Dashed lines and bands are the mean +/- SD over seeds 1 to 5. n = 15,240 +/- 474 channels per seed (15,247 in seed 1), original-mix (primary) config, all landmark channels (end_day > 30), not only test arrays. Follow-up ends at day 365. Steps are large because each abrupt array failure removes up to 96 channels on one day. The bands show variation between simulated datasets, not a confidence interval.
<!-- fig_km_cumulative_incidence:END -->

<!-- fig_time_dependent_auc:START -->
## fig_time_dependent_auc

**Day-30 impedance ranks channels barely better than chance at every horizon: Cox AUC is 0.507 to 0.528 for any failure and 0.554 to 0.560 for slow failure.** Points, not bars, because the axis does not start at zero. Dashed line: chance. Original-mix (primary) config, test arrays only (about 50 per seed), mean ± SD over seeds 1 to 5. Any failure is the primary endpoint and slow failure the secondary one. Horizons are 90, 180 and 334 days after day 30 (implant days 120, 210 and 364).
<!-- fig_time_dependent_auc:END -->

<!-- fig_calibration:START -->
## fig_calibration

**Average predicted risk is close to the observed value, but predictions separate channels only weakly, and RSF's spread between deciles is much wider than the observed spread (overconfident).** Each point is one decile of predicted risk; error bars are the SD of observed risk over seeds. Original-mix (primary) config, test arrays only (about 50 per seed), mean ± SD over seeds 1 to 5. For slow failure, both axes are the cause-specific (net) risk with abrupt failures censored, not the share of channels that actually fail this way. The static baselines give no probability, so they are excluded.
<!-- fig_calibration:END -->

<!-- fig_lead_time_sensitivity:START -->
## fig_lead_time_sensitivity

**Day-30 scores catch only slightly more failures than random day-30 flags would (sensitivity minus FAR: Cox +2.7 points, RSF +2.4), and the continuous monitor catches only 6.6% of failures at a 14.7% false-alarm rate.** The dashed diagonal applies only to flags issued at day 30. It is NOT a chance level for the monitor: survivors are read all year and failing channels only until they fail, so survivors get more chances to be flagged. RSF's rate was matched on train data but is 31.5% on test, so its sensitivity is not comparable at equal FAR. Original-mix (primary) config, test arrays only (about 50 per seed), mean ± SD over seeds 1 to 5. Any-failure endpoint. Cox, RSF and the continuous baseline use cut-offs matched to the monitor's false-alarm rate on train arrays. The two static bands use their own fixed rule, so their false-alarm rates are not matched. Right: the dashed line is the median time from day 30 to failure over all test failures (91 days).
<!-- fig_lead_time_sensitivity:END -->

<!-- fig_headline_sweep:START -->
## fig_headline_sweep

**Cox beats the static thresholds only when whole-array crashes are rare or the mix is mostly encapsulation, and even then Uno C is modest: 0.585 at its best (no crashes, 0.70 encapsulation), 0.509 at the primary point and 0.503 when about 89% of failures are crashes.** Any-failure endpoint (top row) and slow-failure endpoint (bottom row), Uno C on test arrays (about 50 per seed), mean ± SD over seeds 1 to 5, original-mix config with two settings changed (abrupt-hazard multiplier 0, 1, 4 and the encapsulation/leak mix). Horizontal position is the achieved crash share measured from truth. The orange dotted line and square mark the primary point, the only place RSF was run. With no encapsulation channels, impedance cannot predict failure and Cox sits at chance. The slow-failure endpoint has only 184 to 250 test events at the highest crash level, so its points are noisy.
<!-- fig_headline_sweep:END -->

<!-- fig_stress_tests:START -->
## fig_stress_tests

**Cutting the feature window from 30 to 7 days barely changes Cox or RSF (slow-failure Cox Uno C 0.543 to 0.541), while tripling the measurement noise lowers it more (0.524); the day-30 thresholds stay at chance throughout.** For any failure (headline) every model is within about 0.01 of chance in every setting. Uno C on test arrays (about 50 per seed), mean ± SD over seeds 1 to 5, original-mix (primary) config, one change at a time. Left: features from days 0 to the window (the thresholds still use the day-30 reading). Right: measurement noise. The 30-day and 1x points are Stage C. Top: any failure. Bottom: slow failure.
<!-- fig_stress_tests:END -->

<!-- fig_scaling:START -->
## fig_scaling

**Nothing broke up to 800 arrays: the three stages (RSF on one endpoint) take 17.0 minutes at 800 arrays, nearly all in model fitting, and peak memory never exceeds 1.2 GB (simulate stage).** One seed (1), original-mix (primary) config with the number of arrays changed, any-failure endpoint; no SD because there is one run per size. Each stage ran in its own process. Memory is the larger of the stage's own peak and the summed memory of the stage and its worker processes (an upper bound). Left: log scale. Dashed line: the 5 GB limit.
<!-- fig_scaling:END -->
