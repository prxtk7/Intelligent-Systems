"""Plots for the report: Gantt charts, convergence curves, comparisons.

All figures are written to files (no GUI).  Matplotlib's non-interactive
"Agg" backend is used so the code also runs on machines without a display.

Conventions used by every chart (so readers can compare figures):
* title on the first line, a grey subtitle saying how to read the chart
  (e.g. "lower is better") on the second line;
* one y-axis only (never two scales in one chart);
* an algorithm always has the same colour (ALGO_COLORS);
* lines are labelled at their right end; labels are pushed apart so they
  never overlap.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .schedule import Schedule  # noqa: E402

# Fixed categorical palette (colour-blind checked order).  Series always get
# colours in this order; colour follows the entity (e.g. "SA" is always the
# same colour in every figure because callers pass a fixed algorithm order).
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600",
           "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

ALGO_COLORS = {"FIFO": PALETTE[0], "SPT": PALETTE[1], "CSP": PALETTE[2],
               "LS": PALETTE[3], "SA": PALETTE[4], "GA": PALETTE[6]}


# ------------------------------------------------------------------ helpers
def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(TEXT_2)
    ax.tick_params(colors=TEXT_2, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def _titles(ax, title: str, subtitle: str | None = None):
    """Title (black) plus an optional grey reading hint underneath."""
    lines = subtitle.count("\n") + 1 if subtitle else 0
    ax.set_title(title, fontsize=10, color=TEXT, loc="left", pad=6 + 12 * lines)
    if subtitle:
        ax.text(0, 1.015, subtitle, transform=ax.transAxes, fontsize=8,
                color=TEXT_2, va="bottom", ha="left")


def _fmt(v: float) -> str:
    """Readable number: integers as integers, means with one decimal,
    small values (temperatures) with three significant digits."""
    v = float(v)
    if v.is_integer():
        return f"{int(v)}"
    if abs(v) >= 10:
        return f"{v:.1f}"
    return f"{v:.3g}"


def _end_labels(ax, items, min_frac: float = 0.05):
    """Write labels at the right end of lines without overlaps.

    items: list of (x_end, y_end, text, color).  Labels are sorted by y and
    pushed up until neighbouring labels are at least `min_frac` of the
    y-range apart (the line ends themselves are not moved)."""
    if not items:
        return
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * min_frac
    items = sorted(items, key=lambda t: t[1])
    ys = [float(it[1]) for it in items]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    for (x, _, text, color), y in zip(items, ys):
        ax.annotate(text, (x, y), xytext=(5, 0), textcoords="offset points",
                    fontsize=8, color=TEXT, va="center", annotation_clip=False)


def _save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _job_colors(n_jobs: int):
    """Colours for jobs.  Up to 8 jobs: the fixed palette; more jobs: a
    qualitative colormap.  Identity never relies on colour alone - every bar
    is labelled with its job id (up to 150 operations)."""
    if n_jobs <= len(PALETTE):
        return PALETTE[:n_jobs]
    cmap = plt.get_cmap("tab20")
    return [cmap(i % 20) for i in range(n_jobs)]


# ------------------------------------------------------------------ charts
def gantt(sched: Schedule, path, title: str | None = None, subtitle: str | None = None):
    """Machine-oriented Gantt chart: one row per machine, one bar per operation
    labelled with its job id; the dashed line marks the makespan."""
    inst = sched.instance
    colors = _job_colors(inst.n_jobs)
    fig_h = max(2.5, 0.35 * inst.n_machines + 1.2)
    fig, ax = plt.subplots(figsize=(11, fig_h))
    start, end = sched.start, sched.end
    label_bars = inst.total_ops <= 150
    for j in range(inst.n_jobs):
        for k in range(inst.n_ops):
            m, s, d = inst.mach[j, k], start[j, k], inst.proc[j, k]
            ax.barh(m, d, left=s, height=0.8, color=colors[j],
                    edgecolor="white", linewidth=0.8)
            if label_bars and d >= 0.025 * sched.makespan:
                ax.text(s + d / 2, m, str(j), ha="center", va="center",
                        fontsize=6.5, color=TEXT)
    ax.axvline(sched.makespan, color=TEXT_2, linewidth=1, linestyle="--")
    ax.text(sched.makespan, -0.9, f" C_max = {sched.makespan}", fontsize=8,
            color=TEXT, va="center")
    ax.set_yticks(range(inst.n_machines))
    ax.set_yticklabels([f"M{m}" for m in range(inst.n_machines)])
    ax.invert_yaxis()
    ax.set_xlabel("time (units of the benchmark file)", color=TEXT_2, fontsize=9)
    ax.set_ylabel("machine", color=TEXT_2, fontsize=9)
    _style(ax)
    ax.grid(axis="y", visible=False)
    _titles(ax, title or f"{inst.name} ({inst.size_label})", subtitle)
    if inst.n_jobs <= 20:
        handles = [plt.Rectangle((0, 0), 1, 1, color=colors[j]) for j in range(inst.n_jobs)]
        ax.legend(handles, [f"J{j}" for j in range(inst.n_jobs)], ncol=min(inst.n_jobs, 10),
                  fontsize=7, frameon=False, loc="upper left",
                  bbox_to_anchor=(0, -0.12 - 0.02 * inst.n_machines / 10))
    return _save(fig, path)


def convergence(curves: dict, path, title: str, xlabel: str = "objective evaluations",
                ylabel: str = "makespan", lower_bound: float | None = None,
                bands: dict | None = None, subtitle: str | None = None,
                logx: bool = False, step: bool = False, ylim: tuple | None = None,
                end_text: dict | None = None, legend_loc="best"):
    """Line chart of a quantity vs. iterations / evaluations / time.

    curves: {label: (x, y)}; bands: optional {label: (x, ymin, ymax)} drawn as
    a light band (e.g. min/max over 10 runs).  step=True draws step lines
    (for best-so-far values that change only at discrete events).
    end_text: optional {label: text} replacing the default end label
    "<label> <last value>".  legend_loc: matplotlib legend location.
    """
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ends = []
    for i, (label, (x, y)) in enumerate(curves.items()):
        color = ALGO_COLORS.get(label, PALETTE[i % len(PALETTE)])
        if bands and label in bands:
            bx, lo, hi = bands[label]
            ax.fill_between(bx, lo, hi, color=color, alpha=0.15, linewidth=0,
                            step="post" if step else None)
        ax.plot(x, y, color=color, linewidth=2, label=label,
                drawstyle="steps-post" if step else "default")
        text = (end_text or {}).get(label, f"{label} {_fmt(y[-1])}")
        ends.append((x[-1], y[-1], text, color))
    if logx:
        ax.set_xscale("log")
    if ylim is not None:
        ax.set_ylim(*ylim)
    if lower_bound is not None:
        ax.axhline(lower_bound, color=TEXT_2, linewidth=1, linestyle=":")
        ax.text(ax.get_xlim()[0], lower_bound, " lower bound", fontsize=7,
                color=TEXT_2, va="bottom")
    _end_labels(ax, ends)
    ax.set_xlabel(xlabel, color=TEXT_2, fontsize=9)
    ax.set_ylabel(ylabel, color=TEXT_2, fontsize=9)
    _titles(ax, title, subtitle)
    if len(curves) >= 2:
        ax.legend(frameon=False, fontsize=8, loc=legend_loc)
    _style(ax)
    return _save(fig, path)


def bar_comparison(labels, values, path, title: str, ylabel: str = "makespan",
                   errors=None, reference: float | None = None, reference_label: str = "",
                   subtitle: str | None = None, colors: list | None = None):
    """Simple bar chart, e.g. mean makespan per algorithm on one instance.
    Bars start at 0; the exact value is written above each bar."""
    fig, ax = plt.subplots(figsize=(max(6.5, 0.75 * len(labels) + 2), 3.8))
    # colour follows the algorithm; the first line of a label is its name
    if colors is None:
        colors = [ALGO_COLORS.get(str(lab).split("\n")[0], PALETTE[0]) for lab in labels]
    x = np.arange(len(labels))
    ax.bar(x, values, color=colors, width=0.6, edgecolor="white", linewidth=2,
           yerr=errors, error_kw={"ecolor": TEXT_2, "elinewidth": 1, "capsize": 3})
    top = np.asarray(values, dtype=float)
    if errors is not None:
        top = top + np.asarray(errors[1] if np.ndim(errors) == 2 else errors, dtype=float)
    for xi, v, t in zip(x, values, top):
        ax.annotate(_fmt(v), (xi, t), xytext=(0, 2), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8, color=TEXT)
    if reference is not None:
        ax.axhline(reference, color=TEXT_2, linewidth=1, linestyle=":", label=reference_label)
        ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel(ylabel, color=TEXT_2, fontsize=9)
    _titles(ax, title, subtitle)
    _style(ax)
    ax.grid(axis="x", visible=False)
    return _save(fig, path)


def boxplot(data: dict, path, title: str, ylabel: str = "makespan",
            single_color: str | None = None, reference: float | None = None,
            reference_label: str = "", subtitle: str | None = None,
            horizontal: bool = False, highlight: str | None = None):
    """Distribution of final makespans over independent runs per algorithm.

    Box = middle 50 % of the runs, line in the box = median, whiskers = the
    remaining runs except outliers (circles, > 1.5 box lengths away).
    single_color: one colour for all boxes (when the labels already identify
    the series, e.g. parameter configurations).  horizontal: configurations on
    the y-axis (long labels stay readable).  highlight: label drawn in a
    stronger colour (e.g. the baseline configuration)."""
    labels = list(data)
    if horizontal:
        fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(labels) + 1.6))
    else:
        fig, ax = plt.subplots(figsize=(max(6.5, 0.75 * len(labels) + 2), 3.8))
    bp = ax.boxplot([data[k] for k in labels], patch_artist=True, widths=0.5,
                    vert=not horizontal)
    ticks = range(1, len(labels) + 1)
    if horizontal:
        ax.set_yticks(ticks)
        ax.set_yticklabels(labels, fontsize=8)
        ax.invert_yaxis()                      # first configuration on top
    else:
        ax.set_xticks(ticks)
        ax.set_xticklabels(labels, rotation=30 if len(labels) > 6 else 0,
                           ha="right" if len(labels) > 6 else "center", fontsize=8)
    for i, (patch, lab) in enumerate(zip(bp["boxes"], labels)):
        color = single_color or ALGO_COLORS.get(lab, PALETTE[i % len(PALETTE)])
        if highlight is not None and lab == highlight:
            color = PALETTE[1]
        patch.set_facecolor(color)
        patch.set_alpha(0.6)
    if reference is not None:
        if horizontal:
            ax.axvline(reference, color=TEXT_2, linewidth=1, linestyle=":")
        else:
            ax.axhline(reference, color=TEXT_2, linewidth=1, linestyle=":")
            ax.text(0.5, reference, f" {reference_label}", fontsize=7, color=TEXT_2, va="bottom")
    for med in bp["medians"]:
        med.set_color(TEXT)
    if horizontal:
        ax.set_xlabel(ylabel, color=TEXT_2, fontsize=9)
        ax.grid(axis="y", visible=False)
    else:
        ax.set_ylabel(ylabel, color=TEXT_2, fontsize=9)
    _titles(ax, title, subtitle)
    _style(ax)
    if horizontal:
        ax.grid(axis="y", visible=False)
    return _save(fig, path)


def dot_plot(labels, values, path, title: str, xlabel: str, groups=None,
             group_order=None, subtitle: str | None = None, logx: bool = False,
             reference: float | None = None, reference_label: str = "",
             clip: float | None = None):
    """Horizontal dot plot: one row per configuration, one dot per value.

    Used instead of bars when values do not start near 0 or span several
    orders of magnitude (logx=True).  groups: one category per row (e.g. the
    solver status) shown by colour + legend.  clip: values above it are drawn
    at the right edge as '>' with their number written next to them, so one
    extreme value does not squash all others."""
    n = len(labels)
    fig, ax = plt.subplots(figsize=(7.5, 0.4 * n + 1.6))
    y = np.arange(n)
    groups = groups or [None] * n
    order = group_order or list(dict.fromkeys(groups))
    vals = np.asarray(values, dtype=float)
    shown = np.minimum(vals, clip) if clip is not None else vals
    for gi, g in enumerate(order):
        idx = [i for i in range(n) if groups[i] == g]
        if not idx:
            continue
        inside = [i for i in idx if clip is None or vals[i] <= clip]
        outside = [i for i in idx if clip is not None and vals[i] > clip]
        color = PALETTE[gi]
        ax.scatter(shown[inside], y[inside], s=46, color=color, edgecolor="white",
                   linewidth=1, zorder=3, label=g)
        if outside:
            ax.scatter(shown[outside], y[outside], s=60, marker=">", color=color, zorder=3,
                       label=None if inside else g)
    for i in range(n):
        off = " (off scale)" if clip is not None and vals[i] > clip else ""
        ax.annotate(f"{_fmt(vals[i])}{off}", (shown[i], y[i]), xytext=(7, 0),
                    textcoords="offset points", fontsize=8, color=TEXT, va="center")
    if reference is not None:
        ax.axvline(reference, color=TEXT_2, linewidth=1, linestyle=":", label=reference_label)
    if logx:
        ax.set_xscale("log")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.invert_yaxis()
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo, hi * (3 if logx else 1.0) + (0 if logx else 0.12 * (hi - lo)))
    ax.set_xlabel(xlabel, color=TEXT_2, fontsize=9)
    _titles(ax, title, subtitle)
    _style(ax)
    ax.grid(axis="y", visible=False)
    if any(g is not None for g in groups) or reference is not None:
        ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    return _save(fig, path)


def scatter_xy(xs, ys, labels, path, title, xlabel, ylabel, series=None, logy=False,
               subtitle: str | None = None, dodge: float = 0.0):
    """Scatter plot (e.g. runtime vs. number of operations).  series: list with
    one group name per point (max 3 groups recommended).  dodge: shift the
    groups left/right by this many x-units so points of different groups at
    the same x (same instance size) do not hide each other."""
    fig, ax = plt.subplots(figsize=(6.5, 4))
    groups = list(dict.fromkeys(series)) if series is not None else [None]
    for i, g in enumerate(groups):
        idx = [n for n in range(len(xs)) if series is None or series[n] == g]
        shift = (i - (len(groups) - 1) / 2) * dodge
        ax.scatter([xs[n] + shift for n in idx], [ys[n] for n in idx], s=28,
                   color=ALGO_COLORS.get(g, PALETTE[i]), edgecolor="white",
                   linewidth=1, label=g, alpha=0.9)
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel, color=TEXT_2, fontsize=9)
    ax.set_ylabel(ylabel, color=TEXT_2, fontsize=9)
    _titles(ax, title, subtitle)
    if len(groups) >= 2:
        ax.legend(frameon=False, fontsize=8)
    _style(ax)
    return _save(fig, path)
