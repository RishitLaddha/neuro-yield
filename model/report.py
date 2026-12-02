"""Small helpers for tables, markdown sections and figures."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

RESULTS = Path("results/model")
FIGURES = Path("figures/model")


def to_markdown(df: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in df.to_numpy()])


def mean_sd(per_seed: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Long per-seed table (columns: by + seed + value) -> mean and SD (ddof=1) over seeds."""
    out = (per_seed.groupby(by, sort=False)["value"].agg(["mean", "std", "count"])
           .rename(columns={"std": "sd", "count": "n_seeds"}).reset_index())
    return out


def save_tables(name: str, per_seed: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Write results/model/{name}_per_seed.csv and {name}_summary.csv."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    summary = mean_sd(per_seed, by)
    per_seed.to_csv(RESULTS / f"{name}_per_seed.csv", index=False)
    summary.to_csv(RESULTS / f"{name}_summary.csv", index=False)
    return summary


def upsert_section(path, key: str, body: str, title: str) -> None:
    """Replace (or append) the block marked with `key`, so every stage can be rerun."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    start, end = f"<!-- {key}:START -->", f"<!-- {key}:END -->"
    text = path.read_text() if path.exists() else f"# {title}\n"
    block = f"{start}\n{body.strip()}\n{end}"
    if start in text and end in text:
        text = text.split(start, 1)[0] + block + text.split(end, 1)[1]
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    path.write_text(text)


def save_figure(fig, name: str, caption: str) -> None:
    """Write PNG (300 dpi) and PDF, and update the caption in captions.md."""
    import matplotlib.pyplot as plt
    FIGURES.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    upsert_section(FIGURES / "captions.md", name, f"## {name}\n\n{caption}", "Figure captions")
