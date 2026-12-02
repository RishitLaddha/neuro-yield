# Failures between day 30 and day 365

Channels with `end_day` > 30; failures with `end_day` in (30, 365]. Seeds [1, 2, 3, 4, 5]. Each percentage is worked out per seed, then averaged. SD is across seeds. The mechanism comes from truth and is used only to describe the data.

| Quantity | calibrated (mean +/- SD) | original_mix (mean +/- SD) |
|---|---|---|
| Channels alive at day 30 (n) | 15204 +/- 474 | 15240 +/- 474 |
| Failures in (30, 365] (n) | 10345 +/- 484 | 10364 +/- 487 |
| Failures / alive channels (%) | 68.0 +/- 1.5 | 68.0 +/- 1.5 |
| Failures that are abrupt_array (%) | 55.4 +/- 3.3 | 55.8 +/- 3.4 |
| Failures that are abrupt_channel (%) | 1.4 +/- 0.2 | 1.4 +/- 0.2 |
| Failures that are slow (%) | 43.2 +/- 3.1 | 42.8 +/- 3.3 |
| Slow failures in (30, 365] (n) | 4468 +/- 362 | 4435 +/- 386 |
| Slow failures caused by encapsulation (%) | 46.9 +/- 0.4 | 31.6 +/- 0.5 |
| Slow failures caused by insulation_leak (%) | 29.4 +/- 0.4 | 37.9 +/- 0.8 |
| Slow failures caused by neural_loss (%) | 23.8 +/- 0.4 | 30.5 +/- 0.5 |
