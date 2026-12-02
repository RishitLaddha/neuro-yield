"""Simulator configuration.

Each parameter is a plain dataclass field. Its unit, source and meaning are stored
in the field metadata, and all four are written to JSON together. A saved config
therefore always says where every number came from.

Source labels
-------------
BRIEF        study-design choice fixed in the project brief (not a literature value)
BARRESE      value reported for Barrese et al. 2013
SPONHEIM     value reported for Sponheim et al. 2021
PLACEHOLDER  no citation. Chosen to be plausible.
TUNED        no citation. A PLACEHOLDER that was adjusted to fit the targets, by hand or by
             the 4-knob search in calibrate.py.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

BRIEF = "Project brief (design choice)"
BARRESE = "Barrese et al. 2013"
SPONHEIM = "Sponheim et al. 2021"
PLACEHOLDER = "PLACEHOLDER, needs citation"
TUNED = "PLACEHOLDER, needs citation (tuned to calibration targets)"


def P(default, unit, source, note):
    """Dataclass field that also records unit, source and meaning."""
    meta = {"unit": unit, "source": source, "note": note}
    if isinstance(default, (list, tuple, range)):
        return field(default_factory=lambda: list(default), metadata=meta)
    return field(default=default, metadata=meta)


@dataclass(frozen=True)
class Config:
    # --- study design ---
    n_arrays: int = P(200, "arrays", BRIEF, "Number of simulated arrays")
    n_channels: int = P(96, "channels", BRIEF, "Recording channels per Utah array")
    horizon_days: int = P(2200, "days", BRIEF, "Last simulated day")
    early_window_days: int = P(30, "days", BRIEF, "End of the dense early schedule (and of the later model's input window)")
    early_step_days: int = P(3, "days", BRIEF, "Measurement interval up to early_window_days")
    late_step_days: int = P(7, "days", BRIEF, "Measurement interval afterwards")
    eval_seeds: list = P([1, 2, 3, 4, 5], "-", BRIEF, "Seeds used for the reported calibration table")
    tuning_seeds: list = P(range(101, 121), "-", BRIEF, "Seeds used only while tuning, kept separate from eval_seeds")

    # --- follow-up (censoring) ---
    followup_min_days: int = P(30, "days", PLACEHOLDER, "Shortest planned follow-up. Planned follow-up ~ Uniform(min, max), i.e. staggered implant dates")
    followup_max_days: int = P(2104, "days", BARRESE, "Longest recording duration reported. Only the maximum is sourced; the uniform shape is a PLACEHOLDER")

    # --- failure definitions ---
    snr_threshold: float = P(1.5, "ratio", SPONHEIM, "A channel is good when SNR >= this value")
    n_consecutive: int = P(2, "measurements", BRIEF, "Consecutive sub-threshold measurements that make a slow failure")
    array_fail_viable_frac: float = P(0.05, "fraction", BRIEF, "Array fails when its viable fraction drops below this (approximates Barrese's definition)")
    yield_good_frac: float = P(0.40, "fraction", SPONHEIM, "An array counts as good when at least this fraction of channels is above threshold")

    # --- abrupt array failure: h(t) = scale * (early * exp(-t/tau) + late) ---
    abrupt_hazard_scale: float = P(1.0, "x", TUNED, "Multiplies the whole abrupt array hazard")
    abrupt_early_rate: float = P(0.0055, "1/day", TUNED, "Extra abrupt hazard at day 0 (surgical/early-connector phase)")
    abrupt_early_tau_days: float = P(120.0, "days", TUNED, "Decay time of the early abrupt hazard")
    abrupt_late_rate: float = P(0.0002, "1/day", TUNED, "Constant later abrupt hazard")

    # --- shared frailty and random wire breaks ---
    array_frailty_sd: float = P(0.9, "log-sd", TUNED, "Array-level lognormal frailty (median 1). Multiplies mechanism decay rates and the wire-break hazard; independent of impedance and of abrupt array failure")
    channel_abrupt_rate: float = P(5e-5, "1/day", PLACEHOLDER, "Per-channel broken-wire hazard, before frailty")

    # --- mechanism mixture ---
    w_encapsulation: float = P(0.30, "fraction", TUNED, "Share of channels with the encapsulation mechanism")
    w_insulation_leak: float = P(0.40, "fraction", TUNED, "Share of channels with the insulation-leak mechanism")
    w_neural_loss: float = P(0.30, "fraction", TUNED, "Share of channels with the neural-loss mechanism")

    # --- impedance (1 kHz magnitude); same distributions for every mechanism ---
    z0_median_kohm: float = P(200.0, "kOhm", PLACEHOLDER, "Median impedance at implant")
    z0_array_sd: float = P(0.20, "log-sd", PLACEHOLDER, "Array-to-array spread of Z0")
    z0_channel_sd: float = P(0.35, "log-sd", PLACEHOLDER, "Channel-to-channel spread of Z0")
    a_median_kohm: float = P(300.0, "kOhm", PLACEHOLDER, "Median size A of the early impedance rise")
    a_sd: float = P(0.50, "log-sd", PLACEHOLDER, "Spread of A")
    tau_median_days: float = P(12.0, "days", PLACEHOLDER, "Median time constant tau of the early rise")
    tau_sd: float = P(0.40, "log-sd", PLACEHOLDER, "Spread of tau")
    z_wander_sd: float = P(0.05, "log-sd", PLACEHOLDER, "Slow biological wander of impedance (stationary OU process on log Z; a bounded stand-in for sigma*W(t))")
    z_wander_tau_days: float = P(30.0, "days", PLACEHOLDER, "Correlation time of the wander")
    z_meas_noise_sd: float = P(0.10, "log-sd", BRIEF, "Multiplicative measurement noise (~10%)")
    z_outlier_prob: float = P(0.01, "probability", BRIEF, "Chance that a reading is an outlier")
    z_outlier_min_factor: float = P(2.0, "x", PLACEHOLDER, "Smallest outlier factor (applied up or down at random)")
    z_outlier_max_factor: float = P(5.0, "x", PLACEHOLDER, "Largest outlier factor")

    # --- insulation leak ---
    leak_onset_median_days: float = P(240.0, "days", TUNED, "Median leak onset t_leak")
    leak_onset_sd: float = P(0.80, "log-sd", PLACEHOLDER, "Spread of t_leak (most onsets fall after day 30)")
    leak_z_rate: float = P(0.0015, "1/day", PLACEHOLDER, "Median rate of impedance decline after t_leak")
    leak_z_rate_sd: float = P(0.40, "log-sd", PLACEHOLDER, "Spread of the impedance decline rate")
    leak_z_floor_frac: float = P(0.30, "fraction", PLACEHOLDER, "Impedance falls towards this fraction of its pre-leak value")
    leak_noise_rate: float = P(0.0003, "1/day", PLACEHOLDER, "Extra noise decline after t_leak")

    # --- spike amplitude ---
    amp_mean_uv: float = P(104.0, "uV", BARRESE, "Mean starting amplitude. Reported near day 30, used here at day 0; the gap is checked as C1")
    amp_sd: float = P(0.50, "log-sd", PLACEHOLDER, "Channel-to-channel spread of amplitude")
    amp_session_sd: float = P(0.12, "log-sd", PLACEHOLDER, "Session-to-session variation of measured amplitude")
    amp_base_rate: float = P(0.00015, "1/day", TUNED, "Background amplitude decline on every channel. Hand-set equal to noise_rate so SNR stays flat until a mechanism acts; its size was chosen by hand against C2")
    amp_decay_scale: float = P(1.2, "x", TUNED, "Multiplies all three mechanism-specific decay rates")
    encap_rate: float = P(0.0020, "1/day", PLACEHOLDER, "Encapsulation amplitude decay when A equals its median")
    encap_gamma: float = P(1.0, "exponent", PLACEHOLDER, "Strength of the A link: rate = encap_rate * (A / A_median)^gamma")
    leak_rate: float = P(0.0040, "1/day", PLACEHOLDER, "Amplitude decay after t_leak (signal shunting)")
    neural_rate: float = P(0.0020, "1/day", PLACEHOLDER, "Neural-loss amplitude decay, unrelated to impedance")
    rate_sd: float = P(0.50, "log-sd", PLACEHOLDER, "Channel-to-channel spread of mechanism decay rates")

    # --- noise floor (NOT generated from the thermal-noise equation) ---
    noise_median_uv: float = P(20.0, "uV", PLACEHOLDER, "Median noise floor at day 0")
    noise_sd: float = P(0.25, "log-sd", PLACEHOLDER, "Channel-to-channel spread of noise")
    noise_rate: float = P(0.00015, "1/day", TUNED, "Slow noise decline, hand-set equal to amp_base_rate. Only the direction (noise falls) is from Barrese")

    def __post_init__(self):
        total = self.w_encapsulation + self.w_insulation_leak + self.w_neural_loss
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"mechanism weights must sum to 1, got {total}")
        if min(self.w_encapsulation, self.w_insulation_leak, self.w_neural_loss) < 0:
            raise ValueError("mechanism weights must be non-negative")

    def with_(self, **changes) -> "Config":
        return replace(self, **changes)

    def without_censoring(self) -> "Config":
        """Same random world, but every array is followed to the horizon."""
        return replace(self, followup_min_days=self.horizon_days,
                       followup_max_days=self.horizon_days)

    def to_dict(self) -> dict:
        return {f.name: {"value": getattr(self, f.name), **f.metadata} for f in fields(self)}

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2) + "\n")

    @classmethod
    def load(cls, path) -> "Config":
        raw = json.loads(Path(path).read_text())
        known = {f.name for f in fields(cls)}
        if set(raw) != known:
            raise ValueError(f"config keys differ from Config: {sorted(set(raw) ^ known)}")
        return cls(**{name: entry["value"] for name, entry in raw.items()})


def placeholders() -> list[str]:
    """Names of all parameters that still need a citation."""
    return [f.name for f in fields(Config) if f.metadata["source"].startswith("PLACEHOLDER")]
