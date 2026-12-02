# Calibration check: original mechanism mix

`config_original_mix.json` is `config_calibrated.json` with the mix (encapsulation / leak / neural loss) set to 0.30 / 0.40 / 0.30. Nothing else differs and **nothing was tuned**.

Seeds [1, 2, 3, 4, 5]. PASS means the 5-seed mean is within 30% of the published value. **11 of 12 values pass.** Failing: Z2 slope of impedance, all measured channels, days 150-2000 (kOhm/day).

Score (T1 to T3, seeds 1 to 5, lower is better): 0.156.

| Target | Source | Published | Simulated (mean +/- SD) | Relative error | Result |
|---|---|---|---|---|---|
| T1a median recording duration, all arrays (days) | Barrese 2013 | 182.0 | 202.6 +/- 25.4 | +11.3% | PASS |
| T1a mean recording duration, all arrays (days) | Barrese 2013 | 387.0 | 394.6 +/- 25.9 | +2.0% | PASS |
| T1b median time to failure, failed arrays (days) | Barrese 2013 | 133.0 | 117.9 +/- 23.0 | -11.4% | PASS |
| T1b mean time to failure, failed arrays (days) | Barrese 2013 | 332.0 | 284.2 +/- 33.3 | -14.4% | PASS |
| T2a fraction of arrays failing completely | Barrese 2013 | 0.795 | 0.746 +/- 0.020 | -6.1% | PASS |
| T2b abrupt fraction of complete failures | Barrese 2013 | 0.726 | 0.786 +/- 0.033 | +8.2% | PASS |
| T3a arrays with >=40% good channels, day 365 | Sponheim 2021 | 0.500 | 0.613 +/- 0.054 | +22.5% | PASS |
| T3b arrays with >=40% good channels, day 1095 | Sponheim 2021 | 0.100 | 0.078 +/- 0.035 | -21.9% | PASS |
| C1 mean viable-channel amplitude, day 30 (uV) | Barrese 2013 | 104.0 | 100.3 +/- 0.6 | -3.6% | PASS |
| C2 mean viable-channel amplitude, day 2098 (uV) | Barrese 2013 | 48.0 | 37.3 +/- 4.1 | -22.2% | PASS |
| Z1 mean impedance, all measured channels, day 14 (kOhm) | Barrese 2013, Sec. 4.6.1 | 755.0 | 751.1 +/- 6.3 | -0.5% | PASS |
| Z2 slope of impedance, all measured channels, days 150-2000 (kOhm/day) | Barrese 2013, Sec. 4.6.1, Fig. 9/13 | -0.230 | -0.126 +/- 0.006 | -45.3% | FAIL |
| INFO brief's original T1: median, failed arrays only (days) | Brief (see README) | 182.0 | 117.9 +/- 23.0 | -35.2% | info only |
| INFO brief's original T1: mean, failed arrays only (days) | Brief (see README) | 387.0 | 284.2 +/- 33.3 | -26.6% | info only |

## Values per seed

| Target | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 |
|---|---|---|---|---|---|
| T1a median recording duration, all arrays (days) | 226.5 | 221.5 | 173.5 | 214.5 | 177.0 |
| T1a mean recording duration, all arrays (days) | 436.8 | 399.9 | 373.3 | 388.5 | 374.8 |
| T1b median time to failure, failed arrays (days) | 146.0 | 93.0 | 116.0 | 136.0 | 98.5 |
| T1b mean time to failure, failed arrays (days) | 325.6 | 241.5 | 297.4 | 296.1 | 260.2 |
| T2a fraction of arrays failing completely | 0.755 | 0.715 | 0.745 | 0.745 | 0.770 |
| T2b abrupt fraction of complete failures | 0.755 | 0.811 | 0.745 | 0.805 | 0.812 |
| T3a arrays with >=40% good channels, day 365 | 0.585 | 0.590 | 0.571 | 0.610 | 0.706 |
| T3b arrays with >=40% good channels, day 1095 | 0.074 | 0.114 | 0.042 | 0.048 | 0.114 |
| C1 mean viable-channel amplitude, day 30 (uV) | 100.9 | 99.4 | 100.6 | 100.7 | 99.8 |
| C2 mean viable-channel amplitude, day 2098 (uV) | 34.7 | 35.6 | 41.8 | 41.6 | 33.0 |
| Z1 mean impedance, all measured channels, day 14 (kOhm) | 745.4 | 748.5 | 759.3 | 756.3 | 746.0 |
| Z2 slope of impedance, all measured channels, days 150-2000 (kOhm/day) | -0.125 | -0.121 | -0.134 | -0.119 | -0.130 |
