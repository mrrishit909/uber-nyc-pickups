"""Step 6: charts.   ./venv/bin/python charts.py -> charts/00_cover.png, 01_growth.png, 02_days.png, 03_heatmap.png, 04_map.png, 05_where.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm

HERE = Path(__file__).parent
R, D = HERE / "results", HERE / "data"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY, GREEN = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96", "#3aa876"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
HW, MO, DY, BO, ZN = (pd.read_csv(R / f"{f}.csv") for f in ("hour_weekday", "monthly", "daily_2014", "boroughs_2015", "zones_2015")); SM = pd.read_csv(R / "summary.csv").set_index("key")["value"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
HEAT = LinearSegmentedColormap.from_list("heat", [BG, "#3a1608", "#8f330f", ORANGE, "#f2a04b", "#fff0d0"])
BOX = (40.49, 40.92, -74.27, -73.68)
MONTH_NAMES = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun", "07": "Jul", "08": "Aug", "09": "Sep"}


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def load_points():
    f = [pd.read_csv(D / f"uber-raw-data-{m}14.csv", usecols=["Lat", "Lon"]) for m in ("apr", "may", "jun", "jul", "aug", "sep")]
    p = pd.concat(f); return p["Lat"].to_numpy(), p["Lon"].to_numpy()


def density(ax, lat, lon, box, step, vmax=None):
    la0, la1, lo0, lo1 = box; H, _, _ = np.histogram2d(lat, lon, bins=[np.arange(la0, la1, step), np.arange(lo0, lo1, step)])
    ax.imshow(np.where(H > 0, H, np.nan), origin="lower", extent=(lo0, lo1, la0, la1), cmap=HEAT, norm=LogNorm(vmin=1, vmax=vmax or H.max()), aspect=1 / np.cos(np.radians((la0 + la1) / 2)), interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def heatmap(ax, label=True):
    M = HW.pivot(index="weekday", columns="hour", values="per_day").loc[WEEKDAYS]
    im = ax.imshow(M.to_numpy(), cmap=HEAT, aspect="auto"); ax.set_yticks(range(7)); ax.set_yticklabels(WEEKDAYS); ax.set_xticks([0, 3, 6, 9, 12, 15, 18, 21]); ax.set_xticklabels(["midnight", "3 am", "6 am", "9 am", "noon", "3 pm", "6 pm", "9 pm"], fontsize=9)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    r, c = np.unravel_index(np.argmax(M.to_numpy()), M.shape); ax.text(c, r, f"{M.to_numpy()[r, c]:,.0f}", ha="center", va="center", fontsize=8.5, color="#0b0b0b", fontweight="bold")
    cb = plt.colorbar(im, ax=ax, pad=0.015, fraction=0.04); cb.outline.set_visible(False); cb.ax.tick_params(colors=DIM, labelsize=8); cb.set_label("pickups in that hour, per day", color=DIM, fontsize=9)


def growth(ax):
    t = MO.copy(); t["x"] = [i if i < 6 else i + 1.2 for i in range(len(t))]; cols = [BLUE if m.startswith("2014") else ORANGE for m in t["month"]]
    ax.bar(t["x"], t["per_day"] / 1000, color=cols, width=0.72)
    for x, v in zip(t["x"], t["per_day"] / 1000):
        ax.text(x, v + 1.5, f"{v:.0f}k", ha="center", fontsize=9, color=INK)
    ax.set_xticks(t["x"]); ax.set_xticklabels([MONTH_NAMES[m[5:]] for m in t["month"]]); ax.set_ylim(0, 105); ax.set_ylabel("pickups a day (thousands)"); ax.grid(axis="x", visible=False)
    ax.text(2.5, 99, "2014", ha="center", fontsize=10, color=BLUE); ax.text(9.1, 99, "2015", ha="center", fontsize=10, color=ORANGE); ax.text(6.1, 60, "no data\nOct to Dec", ha="center", fontsize=8.5, color=DIM)
    ax.set_title("Pickups a day, by month")


def days(ax):
    t = DY.copy(); t["d"] = pd.to_datetime(t["date"]); ax.plot(t["d"], t["pickups"] / 1000, color=BLUE, linewidth=1.3)
    hi, lo = t.loc[t["pickups"].idxmax()], t.loc[t["pickups"].idxmin()]
    ax.scatter([hi["d"], lo["d"]], [hi["pickups"] / 1000, lo["pickups"] / 1000], color=ORANGE, zorder=4, s=34)
    ax.annotate(f"{hi['d']:%-d %B}: {hi['pickups']:,}", (hi["d"], hi["pickups"] / 1000), xytext=(-8, 6), textcoords="offset points", ha="right", fontsize=9, color=INK)
    ax.annotate(f"{lo['d']:%-d %B} (Memorial Day): {lo['pickups']:,}", (lo["d"], lo["pickups"] / 1000), xytext=(12, 2), textcoords="offset points", ha="left", fontsize=9, color=INK)
    ax.set_ylim(0, 48); ax.set_ylabel("pickups a day (thousands)"); ax.set_title("Pickups a day, April to September 2014"); ax.grid(axis="x", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b")); ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator())


def where(axes):
    b = BO.pivot(index="month", columns="Borough", values="share")[["Manhattan", "Brooklyn", "Queens", "Bronx"]]; x = np.arange(len(b)); bottom = np.zeros(len(b))
    for col, c in zip(b.columns, (ORANGE, BLUE, GREEN, GRAY)):
        v = 100 * b[col].to_numpy(); axes[0].bar(x, v, bottom=bottom, color=c, width=0.7, label=col)
        if col != "Bronx":
            for xi, vi, bi in zip(x, v, bottom):
                axes[0].text(xi, bi + vi / 2, f"{vi:.0f}%", ha="center", va="center", fontsize=8.5, color="#0b0b0b" if col != "Brooklyn" else INK)
        bottom += v
    axes[0].set_xticks(x); axes[0].set_xticklabels([MONTH_NAMES[m[5:]] for m in b.index]); axes[0].set_ylim(0, 100); axes[0].set_ylabel("% of the month's pickups"); axes[0].grid(axis="x", visible=False); axes[0].set_title("By borough, 2015", fontsize=12)
    axes[0].legend(frameon=False, labelcolor=INK, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4)
    t = ZN.head(12).iloc[::-1]; y = np.arange(len(t)); axes[1].barh(y, 100 * t["share"], color=[ORANGE if bo == "Manhattan" else BLUE for bo in t["Borough"]], height=0.68)
    for yi, v in zip(y, 100 * t["share"]):
        axes[1].text(v + 0.04, yi, f"{v:.1f}%", va="center", fontsize=8.5, color=INK)
    axes[1].set_yticks(y); axes[1].set_yticklabels(t["Zone"], fontsize=8.5); axes[1].set_xlim(0, 4); axes[1].set_xlabel("% of all 2015 pickups"); axes[1].grid(axis="y", visible=False); axes[1].set_title("The twelve busiest zones (orange: Manhattan)", fontsize=12)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    lat, lon = load_points(); man = float(SM["manhattan_share_2015"])
    fig = plt.figure(figsize=(14, 8)); g = fig.add_gridspec(1, 2, width_ratios=[0.9, 1.25]); a = fig.add_subplot(g[0]); b = fig.add_subplot(g[1])
    density(a, lat, lon, (40.60, 40.92, -74.12, -73.68), 0.0012); a.set_title("Where the 4.5 million pickups of 2014 were (brighter: more)", fontsize=13); heatmap(b); b.set_title("When: pickups per hour, by weekday (April to September 2014)", fontsize=13)
    fig.suptitle(f"When and where does New York take an Uber? Weekday evenings, and Manhattan ({100 * man:.1f}% of 2015 pickups)", x=0.01, ha="left", fontsize=20, color=INK, y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(HERE / "charts" / "00_cover.png", dpi=100); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 3.8)); growth(ax); save(fig, "01_growth.png")
    fig, ax = plt.subplots(figsize=(10, 3.6)); days(ax); save(fig, "02_days.png")
    fig, ax = plt.subplots(figsize=(10, 3.9)); heatmap(ax); ax.set_title("Pickups per hour, by weekday and hour of day (April to September 2014)"); save(fig, "03_heatmap.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6)); density(axes[0], lat, lon, BOX, 0.002); axes[0].set_title("The five boroughs", fontsize=12); density(axes[1], lat, lon, (40.69, 40.83, -74.03, -73.92), 0.0006); axes[1].set_title("Lower and Midtown Manhattan", fontsize=12); save(fig, "04_map.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), gridspec_kw={"width_ratios": [1, 1.1]}); where(axes); save(fig, "05_where.png")


if __name__ == "__main__":
    main()
