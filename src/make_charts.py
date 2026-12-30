"""Generate the two charts used in the README and notebook."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def main() -> None:
    daily = pd.read_csv(OUT / "daily_results.csv", parse_dates=["date"])
    daily["rate"] = daily["sum"] / daily["count"]
    fig, ax = plt.subplots(figsize=(9, 4))
    for group, part in daily.groupby("group"):
        ax.plot(part["date"], part["rate"] * 100, marker="o", ms=3, label=group)
    ax.set_ylabel("Conversion rate (%)")
    ax.set_title("Daily conversion rate by group")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "daily_conversion.png", dpi=150)
    plt.close(fig)

    peek = pd.read_csv(OUT / "peeking_series.csv", parse_dates=["date"])
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(peek["date"], peek["cumulative_p"], marker="o", ms=3)
    ax.axhline(0.05, color="red", ls="--", label="alpha = 0.05")
    ax.set_ylabel("Cumulative p-value")
    ax.set_title("Peeking check: cumulative p-value if the test were re-run daily")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "peeking_pvalues.png", dpi=150)
    plt.close(fig)
    print("charts written")


if __name__ == "__main__":
    main()
