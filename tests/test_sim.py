"""Run with:  python -m pytest tests -q"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from calibrate import in_t3_denominator, yield_curve
from sim.config import Config, placeholders
from sim.simulate import MECHANISMS, SimResult, generate, measurement_days, save

CFG = Config(n_arrays=60)
KEYS = ["array_id", "channel_id"]
ABRUPT = ["abrupt_array", "abrupt_channel"]


@pytest.fixture(scope="module")
def result():
    return generate(CFG, seed=7)


@pytest.fixture(scope="module")
def readings(result):
    """Every impedance reading joined to its channel's truth row."""
    return result.measurements.merge(result.channels, on=KEYS, validate="many_to_one")


# --- reproducibility ---

def test_same_seed_gives_identical_output(result):
    again = generate(CFG, seed=7)
    for name in ["measurements", "channels", "arrays", "trajectories"]:
        pd.testing.assert_frame_equal(getattr(result, name), getattr(again, name))


def test_different_seed_gives_different_output(result):
    other = generate(CFG, seed=8)
    assert not np.allclose(result.channels["Z0_kohm"], other.channels["Z0_kohm"])


def test_turning_censoring_off_keeps_the_same_world(result):
    full = generate(CFG.without_censoring(), seed=7)
    for col in ["mechanism", "Z0_kohm", "amp0_uv", "t_leak_days"]:
        pd.testing.assert_series_equal(result.channels[col], full.channels[col])
    for col in ["latent_abrupt_day", "latent_yield_day"]:
        pd.testing.assert_series_equal(result.arrays[col], full.arrays[col])


# --- events are consistent ---

def test_failure_day_matches_censored_flag(result):
    for df in (result.channels, result.arrays):
        assert (df["failure_day"].isna() == df["censored"]).all()
        assert ((df["event_type"] == "censored") == df["censored"]).all()
        failed = df[~df["censored"]]
        assert (failed["failure_day"] == failed["end_day"]).all()
        assert (failed["failure_day"] >= 1).all()


def test_channels_agree_with_their_array(result):
    arrays = result.arrays[["array_id", "event_type", "end_day"]]
    ch = result.channels.merge(arrays, on="array_id", suffixes=("", "_array"))

    # No channel lasts longer than its array.
    assert (ch["end_day"] <= ch["end_day_array"]).all()

    # An abrupt_array channel exists only on an abruptly failed array, on that exact day.
    hit = ch[ch["event_type"] == "abrupt_array"]
    assert len(hit) > 0
    assert (hit["event_type_array"] == "abrupt_array").all()
    assert (hit["end_day"] == hit["end_day_array"]).all()

    # On an abruptly failed array, every other channel failed strictly earlier.
    rest = ch[(ch["event_type_array"] == "abrupt_array") & (ch["event_type"] != "abrupt_array")]
    assert (rest["end_day"] < rest["end_day_array"]).all()
    assert not rest["censored"].any()

    # Censored channels end with their array.
    cens = ch[ch["censored"]]
    assert (cens["end_day"] == cens["end_day_array"]).all()


def test_yield_failure_leaves_under_5_percent_of_channels(result):
    retired = result.arrays.loc[result.arrays["event_type"] == "slow_yield", "array_id"]
    assert len(retired) > 0
    ch = result.channels[result.channels["array_id"].isin(retired)]
    alive = ch.groupby("array_id")["censored"].mean()
    assert (alive < CFG.array_fail_viable_frac).all()
    assert (ch.loc[ch["censored"], "censor_reason"] == "array_retired").all()


def test_slow_failure_is_the_first_pair_of_low_snr_readings(result):
    tr = result.trajectories.merge(result.channels[KEYS + ["event_type", "end_day"]], on=KEYS)
    tr = tr.sort_values(KEYS + ["day"])
    low = tr["snr"] < CFG.snr_threshold
    prev_low = low.groupby([tr["array_id"], tr["channel_id"]]).shift(fill_value=False)
    confirmed = low & prev_low
    slow = tr["event_type"] == "slow"
    # Slow channels: exactly one confirming pair, on failure_day.
    assert (tr.loc[confirmed & slow, "day"] == tr.loc[confirmed & slow, "end_day"]).all()
    assert (confirmed & slow).sum() == (result.channels["event_type"] == "slow").sum()
    # All other channels: no confirming pair.
    assert not (confirmed & ~slow).any()


# --- no post-failure data ---

def test_measurements_stop_at_failure(readings):
    assert (readings["day"] <= readings["end_day"]).all()
    abrupt = readings[readings["event_type"].isin(ABRUPT)]
    assert (abrupt["day"] < abrupt["failure_day"]).all()


def test_measurements_stop_when_the_array_ends(result):
    merged = result.measurements.merge(
        result.arrays[["array_id", "end_day", "event_type"]], on="array_id")
    assert (merged["day"] <= merged["end_day"]).all()
    abrupt = merged[merged["event_type"] == "abrupt_array"]
    assert (abrupt["day"] < abrupt["end_day"]).all()


def test_early_window_has_no_post_failure_readings(readings):
    early = readings[readings["day"] <= CFG.early_window_days]
    failed = early[~early["censored"]]
    # Make sure the test has cases: some channels must fail inside the window.
    assert (failed["failure_day"] <= CFG.early_window_days).any()
    assert (failed["day"] <= failed["failure_day"]).all()
    abrupt = failed[failed["event_type"].isin(ABRUPT)]
    assert (abrupt["day"] < abrupt["failure_day"]).all()


def test_no_readings_are_missing_before_the_end(readings):
    days = measurement_days(CFG)
    counts = readings.groupby(KEYS).agg(
        n=("day", "size"), end=("end_day", "first"), event=("event_type", "first"))
    side = np.where(counts["event"].isin(ABRUPT), "left", "right")
    expected = [np.searchsorted(days, e, side=s) for e, s in zip(counts["end"], side)]
    assert len(counts) == CFG.n_arrays * CFG.n_channels
    assert (counts["n"] == expected).all()


# --- distributions, schedule, files ---

def test_mechanism_proportions_match_config(result):
    share = result.channels["mechanism"].value_counts(normalize=True)
    weights = [CFG.w_encapsulation, CFG.w_insulation_leak, CFG.w_neural_loss]
    for name, weight in zip(MECHANISMS, weights):
        assert share[name] == pytest.approx(weight, abs=0.03)


def test_leak_onset_is_mostly_after_day_30(result):
    onset = result.channels["t_leak_days"].dropna()
    assert (onset > 30).mean() > 0.95


def test_leak_onset_is_mostly_after_day_30_in_calibrated_config():
    path = Path(__file__).parent.parent / "config_calibrated.json"
    if not path.exists():
        pytest.skip("not calibrated yet")
    onset = generate(Config.load(path), seed=1).channels["t_leak_days"].dropna()
    assert (onset > 30).mean() > 0.90


def test_early_impedance_parameters_do_not_depend_on_mechanism(result):
    groups = result.channels.groupby("mechanism")
    for col in ["Z0_kohm", "A_kohm", "tau_days"]:
        medians = groups[col].median()
        assert medians.max() / medians.min() < 1.10


def test_measurement_schedule():
    days = measurement_days(CFG)
    assert list(days[:11]) == list(range(0, 31, 3))
    assert set(np.diff(days[10:])) == {7}
    assert days[-1] <= CFG.horizon_days


def test_observables_and_truth_are_saved_separately(result, tmp_path):
    save(result, tmp_path)
    observed = pd.read_parquet(tmp_path / "observables" / "measurements.parquet")
    assert list(observed.columns) == ["array_id", "channel_id", "day", "Z_meas_kohm"]
    assert {p.name for p in (tmp_path / "observables").iterdir()} == {"measurements.parquet"}
    assert {p.name for p in (tmp_path / "truth").iterdir()} == {
        "channels_truth.parquet", "arrays_truth.parquet", "trajectories_truth.parquet"}


def test_config_round_trip_and_placeholder_labels(tmp_path):
    path = tmp_path / "config.json"
    CFG.save(path)
    assert Config.load(path) == CFG
    for name in ["z0_median_kohm", "a_median_kohm", "tau_median_days", "leak_z_rate"]:
        assert name in placeholders()


def test_invalid_mechanism_weights_are_rejected():
    with pytest.raises(ValueError):
        Config(w_encapsulation=0.9)


# --- T3 denominator rule (Sponheim 2021, Fig. 3 caption) ---

def hand_built_run():
    """Five arrays of 10 channels, read on days 0, 3, 6, 9, 12. 4 good channels = 40%."""
    cfg = Config(n_arrays=5, n_channels=10, horizon_days=12, early_window_days=12)
    arrays = pd.DataFrame(
        [(0, "abrupt_array", 6),   # good until it fails abruptly on day 6 (last reading: 3)
         (1, "censored", 6),       # good, last recording on day 6
         (2, "slow_yield", 6),     # lost gradually: never leaves the denominator
         (3, "censored", 12),      # good (exactly 40%) throughout
         (4, "censored", 12)],     # recorded throughout but always below 40%
        columns=["array_id", "event_type", "end_day"])
    n_good = {0: {0: 10, 3: 10}, 1: {0: 10, 3: 10, 6: 10}, 2: {0: 10, 3: 3, 6: 0},
              3: dict.fromkeys([0, 3, 6, 9, 12], 4), 4: dict.fromkeys([0, 3, 6, 9, 12], 3)}
    rows = [(a, c, day, 5.0 if c < good else 1.0)
            for a, per_day in n_good.items() for day, good in per_day.items()
            for c in range(10)]
    tr = pd.DataFrame(rows, columns=["array_id", "channel_id", "day", "snr"])
    return cfg, SimResult(None, None, arrays, tr)


def test_t3_denominator_rule():
    cfg, run = hand_built_run()
    counted = in_t3_denominator(run.arrays, measurement_days(cfg))
    assert counted[0].tolist() == [True, True, False, False, False]  # abrupt: excluded
    assert counted[1].tolist() == [True, True, True, False, False]   # censored: excluded
    assert counted[2].all()                                          # gradual: kept
    assert counted.sum(axis=1).tolist() == [5, 5, 4, 3, 3]


def test_t3_yield_uses_the_denominator_rule():
    cfg, run = hand_built_run()
    # Good arrays per day: {0,1,2,3}, {0,1,3}, {1,3}, {3}, {3}
    assert yield_curve(cfg, run).tolist() == pytest.approx([4/5, 3/5, 2/4, 1/3, 1/3])


def test_t3_rejects_unknown_event_types():
    arrays = pd.DataFrame({"array_id": [0], "event_type": ["mystery"], "end_day": [5]})
    with pytest.raises(ValueError):
        in_t3_denominator(arrays, [0])


def test_t3_never_excludes_an_array_with_readings(result):
    counted = in_t3_denominator(result.arrays, measurement_days(CFG))
    read = result.trajectories[["day", "array_id"]].drop_duplicates()
    assert all(counted.at[d, a] for d, a in read.itertuples(index=False))
