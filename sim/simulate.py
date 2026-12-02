"""Utah-array simulator with several competing failure mechanisms.

    result = generate(config, seed)

Observable: result.measurements (impedance only).
Truth:      result.channels, result.arrays, result.trajectories.

Run as a script to write the parquet files:
    python -m sim.simulate --config config_calibrated.json --seed 1 --out data
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from sim.config import Config

MECHANISMS = np.array(["encapsulation", "insulation_leak", "neural_loss"])
ENCAP, LEAK, NEURAL = 0, 1, 2
NEVER = np.iinfo(np.int64).max  # "this event never happens"


@dataclass
class SimResult:
    measurements: pd.DataFrame   # OBSERVABLE: array_id, channel_id, day, Z_meas_kohm
    channels: pd.DataFrame       # truth
    arrays: pd.DataFrame         # truth
    trajectories: pd.DataFrame   # truth: amplitude, noise and SNR at the same readings


def measurement_days(cfg: Config) -> np.ndarray:
    early = np.arange(0, cfg.early_window_days + 1, cfg.early_step_days)
    late = np.arange(cfg.early_window_days + cfg.late_step_days,
                     cfg.horizon_days + 1, cfg.late_step_days)
    return np.concatenate([early, late])


def _lognormal(rng, median, sd, size):
    return median * np.exp(sd * rng.standard_normal(size))


def _to_event_day(time):
    """Continuous event time -> whole day (at least day 1). inf -> NEVER."""
    day = np.full(time.shape, NEVER, dtype=np.int64)
    finite = np.isfinite(time)
    day[finite] = np.maximum(1, np.ceil(time[finite])).astype(np.int64)
    return day


def _abrupt_array_days(cfg, rng):
    """Draw abrupt failure days by inverting the cumulative hazard on a daily grid."""
    t = np.arange(cfg.horizon_days + 1, dtype=float)
    early = cfg.abrupt_early_rate * cfg.abrupt_early_tau_days * (
        1 - np.exp(-t / cfg.abrupt_early_tau_days))
    cum_hazard = cfg.abrupt_hazard_scale * (early + cfg.abrupt_late_rate * t)
    target = rng.exponential(size=cfg.n_arrays)
    return _to_event_day(np.interp(target, cum_hazard, t, right=np.inf))


def _ou_process(rng, days, n, sd, tau):
    """Stationary Ornstein-Uhlenbeck paths, sampled exactly at uneven days."""
    out = np.empty((n, len(days)), dtype=np.float32)
    out[:, 0] = sd * rng.standard_normal(n)
    for k in range(1, len(days)):
        rho = np.exp(-(days[k] - days[k - 1]) / tau)
        out[:, k] = rho * out[:, k - 1] + sd * np.sqrt(1 - rho**2) * rng.standard_normal(n)
    return out


def _slow_failure_days(snr, days, cfg):
    """Day of the n-th consecutive reading with SNR below threshold."""
    run = np.zeros(snr.shape[0], dtype=int)
    fail = np.full(snr.shape[0], NEVER, dtype=np.int64)
    for k, day in enumerate(days):
        run = np.where(snr[:, k] < cfg.snr_threshold, run + 1, 0)
        fail[(run >= cfg.n_consecutive) & (fail == NEVER)] = day
    return fail


def generate(cfg: Config, seed: int) -> SimResult:
    # The draw order below is fixed, so a seed always gives the same world. Follow-up
    # uses one draw per array, so turning censoring off changes no other random number.
    rng = np.random.default_rng(seed)
    days = measurement_days(cfg)
    n_arr, n_ch = cfg.n_arrays, cfg.n_channels
    n = n_arr * n_ch
    arr = np.repeat(np.arange(n_arr), n_ch)      # array index of each channel
    chan = np.tile(np.arange(n_ch), n_arr)

    # ---------------- 1. latent parameters ----------------
    frailty = _lognormal(rng, 1.0, cfg.array_frailty_sd, n_arr)
    z0_array = _lognormal(rng, 1.0, cfg.z0_array_sd, n_arr)
    abrupt_array_day = _abrupt_array_days(cfg, rng)
    followup_day = np.floor(cfg.followup_min_days + rng.random(n_arr)
                            * (cfg.followup_max_days - cfg.followup_min_days)).astype(np.int64)

    weights = [cfg.w_encapsulation, cfg.w_insulation_leak, cfg.w_neural_loss]
    mech = rng.choice(3, size=n, p=weights)

    # Z0, A and tau do not depend on the mechanism, so early impedance cannot reveal it.
    z0 = z0_array[arr] * _lognormal(rng, cfg.z0_median_kohm, cfg.z0_channel_sd, n)
    a = _lognormal(rng, cfg.a_median_kohm, cfg.a_sd, n)
    tau = _lognormal(rng, cfg.tau_median_days, cfg.tau_sd, n)
    t_leak = _lognormal(rng, cfg.leak_onset_median_days, cfg.leak_onset_sd, n)
    leak_z_rate = _lognormal(rng, cfg.leak_z_rate, cfg.leak_z_rate_sd, n)

    amp0 = _lognormal(rng, cfg.amp_mean_uv * np.exp(-cfg.amp_sd**2 / 2), cfg.amp_sd, n)
    noise0 = _lognormal(rng, cfg.noise_median_uv, cfg.noise_sd, n)
    rate_factor = _lognormal(rng, 1.0, cfg.rate_sd, n)
    broken_wire_day = _to_event_day(
        rng.exponential(size=n) / (cfg.channel_abrupt_rate * frailty[arr])
        if cfg.channel_abrupt_rate > 0 else np.full(n, np.inf))

    # Mechanism-specific amplitude decay rate. Only encapsulation depends on A.
    base = np.choose(mech, [
        cfg.encap_rate * (a / cfg.a_median_kohm) ** cfg.encap_gamma,
        np.full(n, cfg.leak_rate),
        np.full(n, cfg.neural_rate)])
    mech_rate = cfg.amp_decay_scale * frailty[arr] * rate_factor * base

    # ---------------- 2. trajectories (channels x days) ----------------
    t = days[None, :].astype(np.float32)

    def col(x):
        return x[:, None].astype(np.float32)

    is_leak = mech == LEAK
    since_leak = np.where(col(is_leak) > 0, np.maximum(t - col(t_leak), 0), 0).astype(np.float32)
    # Leak channels start decaying at t_leak; the other two decay from day 0.
    active_days = np.where(col(is_leak) > 0, since_leak, t)
    amp = col(amp0) * np.exp(-cfg.amp_base_rate * t - col(mech_rate) * active_days)
    amp *= np.exp(cfg.amp_session_sd * rng.standard_normal(amp.shape, dtype=np.float32))
    noise = col(noise0) * np.exp(-cfg.noise_rate * t - cfg.leak_noise_rate * since_leak)
    snr = amp / noise
    del active_days

    z = col(z0) + col(a) * (1 - np.exp(-t / col(tau)))
    floor = cfg.leak_z_floor_frac
    z *= floor + (1 - floor) * np.exp(-col(leak_z_rate) * since_leak)  # equals 1 before a leak
    z *= np.exp(_ou_process(rng, days, n, cfg.z_wander_sd, cfg.z_wander_tau_days))
    del since_leak
    z *= np.exp(cfg.z_meas_noise_sd * rng.standard_normal(z.shape, dtype=np.float32))
    n_out = rng.binomial(z.size, cfg.z_outlier_prob)
    out_idx = rng.choice(z.size, size=n_out, replace=False)
    log_factor = rng.uniform(np.log(cfg.z_outlier_min_factor),
                             np.log(cfg.z_outlier_max_factor), n_out)
    z.ravel()[out_idx] *= np.exp(log_factor * rng.choice([-1, 1], n_out)).astype(np.float32)

    # ---------------- 3. resolve competing events ----------------
    slow_day = _slow_failure_days(snr, days, cfg)
    # A broken wire prevents that day's reading, so it wins a same-day tie.
    own_fail_day = np.minimum(broken_wire_day, slow_day)

    # Yield failure: the day of the failure that takes the array below the threshold.
    n_fail_needed = next(k for k in range(n_ch + 1)
                         if (n_ch - k) / n_ch < cfg.array_fail_viable_frac)
    yield_day = np.sort(own_fail_day.reshape(n_arr, n_ch), axis=1)[:, n_fail_needed - 1]

    # Same-day ties between array events: abrupt, then yield, then censoring.
    array_end = np.minimum(np.minimum(abrupt_array_day, yield_day), followup_day)
    array_event = np.where(abrupt_array_day == array_end, "abrupt_array",
                           np.where(yield_day == array_end, "slow_yield", "censored"))
    killed = array_event == "abrupt_array"

    end_c, killed_c = array_end[arr], killed[arr]
    # On the day of an abrupt array failure, every channel still alive is abrupt_array.
    own = np.where(killed_c, own_fail_day < end_c, own_fail_day <= end_c)
    event = np.select(
        [own & (broken_wire_day == own_fail_day), own, killed_c],
        ["abrupt_channel", "slow", "abrupt_array"], default="censored")
    end_day = np.where(own, own_fail_day, end_c)
    censored = event == "censored"
    censor_reason = np.where(~censored, "",
                             np.where(array_event[arr] == "slow_yield",
                                      "array_retired", "end_of_followup"))

    # ---------------- 4. tables ----------------
    # Abrupt failure on day d: last reading is before d. Slow failure on day d: the
    # reading on d is the one that confirms failure, so it is kept. Nothing after d.
    abrupt = np.isin(event, ["abrupt_array", "abrupt_channel"])
    keep = np.where(abrupt[:, None], days[None, :] < end_day[:, None],
                    days[None, :] <= end_day[:, None])
    row, k = np.nonzero(keep)
    keys = {"array_id": arr[row].astype(np.int16),
            "channel_id": chan[row].astype(np.int16),
            "day": days[k].astype(np.int16)}
    measurements = pd.DataFrame({**keys, "Z_meas_kohm": z[keep]})
    trajectories = pd.DataFrame({**keys, "amplitude_uv": amp[keep],
                                 "noise_uv": noise[keep], "snr": snr[keep]})

    def only(mask, x):
        return np.where(mask, x, np.nan)

    channels = pd.DataFrame({
        "array_id": arr, "channel_id": chan, "mechanism": MECHANISMS[mech],
        "failure_day": only(~censored, end_day), "event_type": event,
        "censored": censored, "censor_reason": censor_reason, "end_day": end_day,
        "Z0_kohm": z0, "A_kohm": a, "tau_days": tau,
        "t_leak_days": only(is_leak, t_leak),
        "leak_z_rate_per_day": only(is_leak, leak_z_rate),
        "amp0_uv": amp0, "noise0_uv": noise0,
        "amp_decay_rate_per_day": mech_rate, "array_frailty": frailty[arr]})
    array_cens = array_event == "censored"
    arrays = pd.DataFrame({
        "array_id": np.arange(n_arr),
        "failure_day": only(~array_cens, array_end), "event_type": array_event,
        "censored": array_cens, "end_day": array_end,
        "planned_followup_day": followup_day, "frailty": frailty,
        "z0_array_factor": z0_array,
        "latent_abrupt_day": only(abrupt_array_day != NEVER, abrupt_array_day),
        "latent_yield_day": only(yield_day != NEVER, yield_day)})
    return SimResult(measurements, channels, arrays, trajectories)


def save(result: SimResult, out_dir) -> None:
    """Write observables and truth to separate folders."""
    out = Path(out_dir)
    (out / "observables").mkdir(parents=True, exist_ok=True)
    (out / "truth").mkdir(parents=True, exist_ok=True)
    result.measurements.to_parquet(out / "observables" / "measurements.parquet", index=False)
    result.channels.to_parquet(out / "truth" / "channels_truth.parquet", index=False)
    result.arrays.to_parquet(out / "truth" / "arrays_truth.parquet", index=False)
    result.trajectories.to_parquet(out / "truth" / "trajectories_truth.parquet", index=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config_calibrated.json")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    result = generate(Config.load(args.config), args.seed)
    save(result, args.out)
    print(f"seed {args.seed}: {len(result.arrays)} arrays, {len(result.channels)} channels, "
          f"{len(result.measurements):,} readings -> {args.out}/")


if __name__ == "__main__":
    main()
