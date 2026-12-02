"""The configs were frozen before Stage C. Their SHA-256 hashes are in SUMMARY.md and in
results/model/config_hashes.json, and later stages check them before running."""
import hashlib
import json
from pathlib import Path

HASHES = Path("results/model/config_hashes.json")


def current_hashes() -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(".").glob("config_*.json"))}


def verify_frozen() -> None:
    frozen, now = json.loads(HASHES.read_text()), current_hashes()
    if frozen != now:
        changed = sorted(k for k in set(frozen) | set(now) if frozen.get(k) != now.get(k))
        raise AssertionError(f"frozen configs changed: {changed}")
