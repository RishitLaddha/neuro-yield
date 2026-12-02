"""Run with:  .venv-model/bin/python -m pytest tests/test_model.py -q

Uses a small dataset from development seed 101. Seeds 1 to 5 are never used here.
"""
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sksurv", reason="needs the modelling environment (.venv-model)")

from sksurv.nonparametric import cumulative_incidence_competing_risks, kaplan_meier_estimator

from model.features import (FEATURE_TABLE_COLUMNS, KEYS, RAW_FEATURES, early_slope,
                            extract_features, fit_channel, impute_failed,
                            load_early_readings, scheduled_days)
from calibrate import all_channel_impedance
from model.dataset import load_dataset
from model.freeze import verify_frozen
from model.monitor import alarm_summary, cutoff_for_far, monitor_flag_days
from model.labels import LABEL_COLUMNS, landmark_labels, load_mechanisms
from model.models import (BASELINES, baseline_risks, cox_risk, fit_cox, fixed_band, harrell_c,
                          percentile_band, ph_test, threshold_risk)
from model.paths import PRIMARY, SENSITIVITY, dataset_dir, require_seed_dir
from model.preprocess import MODEL_FEATURES, WINSORISED, prepare
from model.split import check_split, train_mask
from sim.config import Config
from sim.simulate import generate, measurement_days, save

CFG = Config.load("config_calibrated.json").with_(n_arrays=12)
DEV_SEED = 101


@pytest.fixture(scope="module")
def data_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("dev") / "seed_101"
    save(generate(CFG, DEV_SEED), out)
    return out


@pytest.fixture(scope="module")
def labels(data_dir):
    return landmark_labels(data_dir / "truth")


def features_from(data_dir, labels, window, n_jobs=1):
    return extract_features(data_dir / "observables" / "measurements.parquet",
                            labels[KEYS], window, n_jobs)


def rewrite(data_dir, out, change):
    """Copy of the measurements with change(df) applied."""
    out = out / "seed_101"
    df = pd.read_parquet(data_dir / "observables" / "measurements.parquet")
    (out / "observables").mkdir(parents=True)
    change(df).to_parquet(out / "observables" / "measurements.parquet", index=False)
    return out


# --- leakage ---

@pytest.mark.parametrize("window", [30, 14])
def test_rows_after_the_window_cannot_change_features(data_dir, labels, tmp_path, window):
    before = features_from(data_dir, labels, window)

    def randomise(df):
        late = (df["day"] > window).to_numpy()
        assert late.sum() > 1000
        df.loc[late, "Z_meas_kohm"] = (np.random.default_rng(0)
                                       .uniform(1, 1e5, late.sum()).astype("float32"))
        return df

    # Dropping the late rows removes all information in row counts and last reading days.
    for name, change in [("randomised", randomise),
                         ("dropped", lambda df: df[df["day"] <= window])]:
        changed = rewrite(data_dir, tmp_path / name, change)
        pd.testing.assert_frame_equal(before, features_from(changed, labels, window),
                                      check_exact=True)


def test_rows_inside_the_window_do_change_features(data_dir, labels, tmp_path):
    """Shows that the leakage test above is able to fail."""
    def scale_day_9(df):
        df.loc[df["day"] == 9, "Z_meas_kohm"] *= 3
        return df

    before = features_from(data_dir, labels, 30)
    after = features_from(rewrite(data_dir, tmp_path / "early", scale_day_9), labels, 30)
    for f in RAW_FEATURES:
        assert not np.allclose(before[f], after[f], equal_nan=True)


@pytest.mark.parametrize("window", [30, 14])
def test_loader_never_returns_later_rows(data_dir, window):
    df = load_early_readings(data_dir / "observables" / "measurements.parquet", window)
    assert df["day"].max() <= window
    assert sorted(df.columns) == sorted(KEYS + ["day", "Z_meas_kohm"])


def test_feature_code_cannot_open_truth_files(data_dir):
    with pytest.raises(ValueError, match="observables"):
        load_early_readings(data_dir / "truth" / "channels_truth.parquet", 30)


@pytest.mark.parametrize("folder", ["data", "old_single_run"])
def test_only_seed_folders_can_be_read(data_dir, labels, tmp_path, folder):
    """Valid files in any other folder must be rejected, not just missing ones."""
    copy = tmp_path / folder
    shutil.copytree(data_dir, copy)
    with pytest.raises(ValueError, match="seed_<n>"):
        features_from(copy, labels, 30)
    for read in (landmark_labels, load_mechanisms):
        with pytest.raises(ValueError, match="seed_<n>"):
            read(copy / "truth")


def test_feature_table_has_no_truth_columns(data_dir, labels):
    table = features_from(data_dir, labels, 30)
    assert list(table.columns) == FEATURE_TABLE_COLUMNS
    assert (table[RAW_FEATURES + ["rmse"]].dtypes == float).all()
    truth = set()
    for name in ["channels", "arrays", "trajectories"]:
        truth |= set(pd.read_parquet(data_dir / "truth" / f"{name}_truth.parquet").columns)
    truth |= set(labels.columns)
    assert set(table.columns) & truth == set(KEYS)


def test_extra_channel_columns_are_rejected(data_dir, labels):
    with pytest.raises(ValueError, match="may only contain"):
        extract_features(data_dir / "observables" / "measurements.parquet", labels, 30, 1)


def test_missing_landmark_reading_fails_loudly(data_dir, labels, tmp_path):
    first = labels.iloc[0]

    def drop_one(df):
        gone = ((df["array_id"] == first["array_id"]) & (df["day"] == 12)
                & (df["channel_id"] == first["channel_id"]))
        assert gone.sum() == 1
        return df[~gone]

    with pytest.raises(AssertionError, match="1 landmark channels lack"):
        features_from(rewrite(data_dir, tmp_path / "gap", drop_one), labels, 30)


def test_schedule_matches_the_simulator():
    for window in (14, 30):
        days = measurement_days(CFG)
        assert list(scheduled_days(window)) == list(days[days <= window])


# --- fit ---

def test_fit_recovers_a_clean_curve_despite_an_outlier():
    t = scheduled_days(30).astype(float)
    z = 200 + 300 * (1 - np.exp(-t / 12))
    z[5] *= 4
    z0, a, tau, rmse, ok = fit_channel(t, z)
    assert ok
    assert [z0, a, tau] == pytest.approx([200, 300, 12], rel=0.05)
    raw = z0 + a * (1 - np.exp(-t / tau)) - z
    assert rmse == pytest.approx(np.sqrt(np.mean(raw ** 2)))  # plain residuals


def test_early_slope_is_the_ols_slope_up_to_day_14():
    t = scheduled_days(30).astype(float)
    z = np.random.default_rng(0).normal(300, 50, (4, len(t)))
    expected = [np.polyfit(t[t <= 14], row[t <= 14], 1)[0] for row in z]
    assert early_slope(t, z) == pytest.approx(expected)
    z[:, t > 14] = 1e6
    assert early_slope(t, z) == pytest.approx(expected)


def test_failed_fits_get_train_medians_only():
    df = pd.DataFrame({f: [1.0, 3.0, 1000.0, np.nan, np.nan] for f in RAW_FEATURES})
    df["fit_failed"] = df["Z0_hat"].isna()
    out = impute_failed(df, np.array([True, True, False, True, False]))
    assert (out.loc[3:, RAW_FEATURES] == 2.0).all().all()   # the 1000 is a test row
    assert list(out["fit_failed"]) == [False, False, False, True, True]


# --- labels ---

def test_labels_on_hand_built_channels(tmp_path):
    truth = tmp_path / "seed_0" / "truth"
    truth.mkdir(parents=True)
    rows = [  # end_day, event_type, reason -> time, event_any, event_slow, cause
        (30, "slow", "", None),
        (31, "abrupt_array", "", (1, True, False, "abrupt_array")),
        (200, "slow", "", (170, True, True, "slow")),
        (100, "abrupt_channel", "", (70, True, False, "abrupt_channel")),
        (365, "abrupt_array", "", (335, True, False, "abrupt_array")),
        (366, "slow", "", (335, False, False, "day_365")),
        (150, "censored", "array_retired", (120, False, False, "array_retired")),
        (90, "censored", "end_of_followup", (60, False, False, "end_of_followup")),
        (900, "censored", "end_of_followup", (335, False, False, "day_365"))]
    pd.DataFrame({
        "array_id": 0, "channel_id": range(len(rows)), "end_day": [r[0] for r in rows],
        "event_type": [r[1] for r in rows], "censored": [r[1] == "censored" for r in rows],
        "censor_reason": [r[2] for r in rows]}).to_parquet(truth / "channels_truth.parquet")
    out = landmark_labels(truth)
    got = list(out[["time", "event_any", "event_slow", "cause"]].itertuples(index=False, name=None))
    assert got == [r[3] for r in rows if r[3]]


def test_labels_never_read_latent_columns():
    assert not [c for c in LABEL_COLUMNS if "latent" in c or c in ("mechanism", "failure_day")]


# --- split ---

def test_split_keeps_whole_arrays_together(labels):
    arrays = labels["array_id"].to_numpy()
    train = train_mask(arrays, 3)
    assert set(arrays[train]).isdisjoint(arrays[~train])
    assert len(set(arrays[train])) / len(set(arrays)) == pytest.approx(0.7, abs=0.1)
    assert (train == train_mask(arrays, 3)).all()
    assert (train != train_mask(arrays, 4)).any()


@pytest.mark.parametrize("n_arrays, n_test", [(170, 51), (200, 60), (166, 50)])
def test_split_sizes_are_exactly_70_30(n_arrays, n_test):
    """1 - 0.70 is slightly above 0.30, which used to add a test array or crash."""
    arrays = np.repeat(np.arange(n_arrays), 3)
    assert len(set(arrays[~train_mask(arrays, 1)])) == n_test


def test_split_check_rejects_a_shared_array():
    with pytest.raises(AssertionError, match="both train and test"):
        check_split(np.array([1, 1, 2, 2]), np.array([0, 2]), np.array([1, 3]))


# --- curves ---

def test_cumulative_incidence_adds_up_to_one_minus_kaplan_meier(labels):
    code = labels["cause"].map({"abrupt_array": 1, "abrupt_channel": 2, "slow": 3}).fillna(0)
    _, cif = cumulative_incidence_competing_risks(code.astype(int).to_numpy(), labels["time"])
    _, surv = kaplan_meier_estimator(labels["event_any"].to_numpy(), labels["time"])
    assert cif[0] == pytest.approx(1 - surv)
    assert cif[1:].sum(axis=0) == pytest.approx(1 - surv)


# --- dataset folders ---

def test_all_channel_impedance_is_the_same_world_and_covers_failed_channels():
    run = generate(CFG, DEV_SEED)
    everyone = all_channel_impedance(CFG, DEV_SEED, run)
    keys = KEYS + ["day"]
    both = run.measurements.merge(everyone, on=keys, suffixes=("", "_all"), validate="one_to_one")
    assert len(both) == len(run.measurements) < len(everyone)
    assert (both["Z_meas_kohm"] == both["Z_meas_kohm_all"]).all()
    last = run.arrays.set_index("array_id")["end_day"]
    assert (everyone["day"] <= last.reindex(everyone["array_id"]).to_numpy()).all()


def test_each_config_has_its_own_seed_folder(tmp_path):
    assert dataset_dir(SENSITIVITY, 2) != dataset_dir(PRIMARY, 2)
    for config in (PRIMARY, SENSITIVITY):
        require_seed_dir(dataset_dir(config, 2))
    with pytest.raises(ValueError, match="unknown config"):
        dataset_dir("something_else", 1)
    for bad in [tmp_path / PRIMARY, tmp_path / "seed_1" / "other", tmp_path / "old_single_run"]:
        with pytest.raises(ValueError, match="seed_<n>"):
            require_seed_dir(bad)


# --- preprocessing ---

def raw_features(n=400, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(np.exp(rng.normal(3, 1, (n, 4))), columns=RAW_FEATURES)
    df["fit_failed"] = False
    df.loc[[0, n - 1], "fit_failed"] = True
    df.loc[[0, n - 1], RAW_FEATURES] = np.nan
    return df, np.arange(n) < n // 2


def test_preprocessing_is_fitted_on_train_rows_only():
    raw, train = raw_features()
    before = prepare(raw, train)
    changed = raw.copy()
    changed.loc[~train & ~raw["fit_failed"], RAW_FEATURES] *= 50
    after = prepare(changed, train)
    pd.testing.assert_frame_equal(before.X[train], after.X[train])
    pd.testing.assert_frame_equal(before.limits, after.limits)
    assert not np.allclose(before.X[~train], after.X[~train])


def test_winsorising_clips_to_train_percentiles():
    raw, train = raw_features()
    out = prepare(raw, train)
    assert list(out.X.columns) == MODEL_FEATURES
    for f in WINSORISED:
        values = raw.loc[train, f].fillna(raw.loc[train, f].median())
        assert out.limits[f].to_numpy() == pytest.approx(np.percentile(values, [0.5, 99.5]))
        assert out.clipped[f].any()
    assert out.X[train].mean().to_numpy() == pytest.approx(0, abs=1e-9)
    assert out.X[train].std(ddof=0).to_numpy() == pytest.approx(1)
    without = prepare(raw, train, winsorise=False)
    assert not without.clipped.any().any()
    assert without.X["A_hat"].max() > out.X["A_hat"].max()


# --- models ---

def test_threshold_risk_is_log_distance_outside_the_band():
    band = percentile_band(np.arange(0, 1001))
    assert band == pytest.approx((25, 975))
    risk = threshold_risk(np.array([12.5, 25, 500, 975, 1950]), band)
    assert risk == pytest.approx([np.log(2), 0, 0, 0, np.log(2)])


def test_three_baselines_are_fitted_on_train_rows_only():
    assert fixed_band() == (50, 3000)
    z = np.random.default_rng(0).lognormal(np.log(700), 0.4, 500)
    z[-3:] = [10, 6000, 700]
    train = np.arange(500) < 300
    risks, limits = baseline_risks(z, train)
    assert list(risks) == BASELINES
    changed = z.copy()
    changed[~train] *= 7
    assert baseline_risks(changed, train)[1] == limits
    assert risks["Band fixed"][-3:] == pytest.approx([np.log(5), np.log(2), 0])
    assert risks["Continuous"] == pytest.approx(np.abs(np.log(z / np.median(z[train]))))
    assert len(np.unique(risks["Continuous"])) == len(z)  # no ties


def test_harrell_c_direction_and_ties():
    event, time = np.ones(4, bool), np.array([1.0, 2, 3, 4])
    assert harrell_c(event, time, -time) == 1.0      # higher risk fails earlier
    assert harrell_c(event, time, time) == 0.0
    assert harrell_c(event, time, np.zeros(4)) == 0.5


def simulated_cox(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(rng.standard_normal((n, 2)), columns=["a", "b"])
    return X, np.ones(n, bool), rng.exponential(np.exp(-X["a"])), np.repeat(np.arange(n // 20), 20)


def test_cox_recovers_a_known_effect_and_clustering_changes_only_the_errors():
    X, event, time, clusters = simulated_cox()
    naive, penalizer = fit_cox(X, event, time)
    robust, _ = fit_cox(X, event, time, clusters)
    assert penalizer == 0.0
    assert naive.params_["a"] == pytest.approx(1, abs=0.1)
    assert naive.params_.to_numpy() == pytest.approx(robust.params_.to_numpy())
    assert not np.allclose(naive.standard_errors_, robust.standard_errors_)
    assert (ph_test(X, event, time)["p"] > 0.001).all()  # hazards are proportional here


def test_negative_control_shuffled_features_give_chance_level(data_dir):
    """Features shuffled among train channels carry no signal, so C averages about 0.5."""
    data = load_dataset(data_dir, DEV_SEED)
    X = prepare(data.features, data.train).X
    event, time = data.outcome("event_slow")
    tr, te = data.train, ~data.train
    rng = np.random.default_rng(0)
    scores = []
    for _ in range(20):
        shuffled = X[tr].iloc[rng.permutation(tr.sum())]
        cox, _ = fit_cox(shuffled, event[tr], time[tr])
        scores.append(harrell_c(event[te], time[te], cox_risk(cox, X[te])))
    assert np.mean(scores) == pytest.approx(0.5, abs=0.05)


def test_only_the_stage_b_script_may_import_the_oracle():
    users = [p.name for folder in ("model", ".") for p in Path(folder).glob("*.py")
             if re.search(r"^\s*(from|import)\s+model\.oracle|^\s*from model import .*oracle",
                          p.read_text(), re.M)]
    assert set(users) <= {"run_stage_b.py", "run_strong_control.py"}


# --- Stage C ---

def test_monitor_needs_two_consecutive_readings_on_the_same_channel():
    z = {0: [900, 100, 900, 900], 1: [900, 900, 100, 900], 2: [100, 900, 900, 900]}
    rows = [(0, c, d, v) for c, vals in z.items() for d, v in zip([37, 44, 51, 58], vals)]
    readings = pd.DataFrame(rows, columns=KEYS + ["day", "Z_meas_kohm"]).sample(frac=1, random_state=0)
    channels = pd.DataFrame({"array_id": 0, "channel_id": [0, 1, 2, 3]})
    days = monitor_flag_days(readings, channels, (50, 500))
    assert days[0] == 58 and days[1] == 44      # first pair of consecutive readings
    assert days[2] == 51
    assert np.isnan(days[3])                    # a channel with no later readings
    only_gaps = readings.assign(Z_meas_kohm=np.where(readings["day"].isin([37, 51]), 900, 100))
    assert np.isnan(monitor_flag_days(only_gaps, channels, (50, 500))).all()


def test_far_cutoff_and_late_flags():
    cutoff = cutoff_for_far(np.arange(100), 0.2)
    assert (np.arange(100) > cutoff).mean() == pytest.approx(0.2)
    out = alarm_summary(flag_day=np.array([30, 100, 101, np.nan, 30, np.nan]),
                        failure_day=np.array([100, 100, 100, 100, 365, 365.0]),
                        failed=np.array([1, 1, 1, 1, 0, 0], bool),
                        survivor=np.array([0, 0, 0, 0, 1, 1], bool))
    assert out["Sensitivity (%)"] == 25 and out["FAR (%)"] == 50
    assert out["Lead time, median (days)"] == 70   # flags on or after failure are misses


def test_frozen_configs_are_unchanged():
    verify_frozen()


def test_grid_dataset_folders_are_readable_and_the_primary_cell_matches_the_primary_weights():
    require_seed_dir(Path("data/seed_1/grid_x1_enc0p3"))
    import run_stage_d as d
    base = Config.load("config_original_mix.json")
    cfg = d.cell_config(base, *d.PRIMARY_CELL)
    assert cfg == base                       # same values exactly, so Stage C is reproduced
    assert d.cell_config(base, 0.0, 0.7).abrupt_hazard_scale == 0
    assert d.cell_config(base, 4.0, 0.0).w_insulation_leak == 0.7
