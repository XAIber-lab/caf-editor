"""Generate the sample mockups used for demos and study tasks:
four single charts (bar, line, pie, scatter) and a 2x2 dashboard.

    python samples/make_samples.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#B279A2"]
CATS = ["North", "South", "East", "West"]
rng = np.random.default_rng(7)


def bar(ax):
    vals = [42, 31, 55, 23]
    ax.bar(CATS, vals, color=PALETTE)
    ax.set_title("Sales by region, 2025")
    ax.set_ylabel("Units (thousands)")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in PALETTE], labels=CATS,
              loc="upper right", fontsize=8)


def line(ax):
    months = np.arange(1, 13)
    for i, name in enumerate(["Product A", "Product B", "Product C"]):
        ax.plot(months, 20 + 5 * i + np.cumsum(rng.normal(1, 2, 12)), marker="o",
                color=PALETTE[i], label=name)
    ax.set_title("Monthly revenue")
    ax.set_xlabel("Month")
    ax.set_ylabel("k EUR")
    ax.legend(fontsize=8)


def pie(ax):
    ax.pie([35, 25, 22, 18], labels=CATS, colors=PALETTE, autopct="%1.0f%%",
           startangle=90, wedgeprops={"edgecolor": "white"})
    ax.set_title("Market share")


def scatter(ax):
    for i, name in enumerate(["Group 1", "Group 2", "Group 3"]):
        x = rng.normal(5 + 2 * i, 1, 25)
        ax.scatter(x, x * 0.8 + rng.normal(0, 1, 25), color=PALETTE[i], label=name, s=25)
    ax.set_title("Price vs. demand")
    ax.set_xlabel("Price")
    ax.set_ylabel("Demand")
    ax.legend(fontsize=8)


def save_single(fn, name):
    fig, ax = plt.subplots(figsize=(6.4, 4.8), dpi=120)
    fn(ax)
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def dashboard():
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), dpi=110)
    for fn, ax in zip((bar, line, pie, scatter), axes.flat):
        fn(ax)
    fig.suptitle("Regional performance dashboard", fontsize=15, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "dashboard.png")
    plt.close(fig)


if __name__ == "__main__":
    for fn in (bar, line, pie, scatter):
        save_single(fn, fn.__name__)
    dashboard()
    print("written:", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))
