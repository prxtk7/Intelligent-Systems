"""Turn experiment CSVs into summary tables and report figures.

    python experiments/analyze.py                 # all experiments found in results/
    python experiments/analyze.py main ga_study   # selected experiments

For every experiment directory results/<name>/ with a runs.csv this writes
    results/<name>/summary.csv   statistics per (instance, algorithm)
    results/<name>/summary.md    the same as a Markdown table (for the report)
    results/<name>/tests.csv|.md rank tests between stochastic configurations
                                 (only experiments with repeated runs)
    results/figures/<name>/*.png figures

All numbers are computed from the CSV files written by experiments/run.py;
nothing is typed in by hand.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jssp.io import load_instance  # noqa: E402
from jssp.schedule import Schedule  # noqa: E402
from jssp.validate import check_schedule  # noqa: E402
from jssp import viz  # noqa: E402
from run import safe_label  # noqa: E402  (experiments/run.py)

RESULTS = ROOT / "results"
STOCHASTIC_LABELS = ("LS", "SA", "GA")

# Groups of study configurations drawn together in one convergence chart
# (max. 4-5 series per chart so the lines stay distinguishable):
# {group file name: (configuration labels, question the chart answers)}.
STUDY_GROUPS = {
    "ls_study": {
        "neighbourhood_strict": (["adj/strict/spt", "swap/strict/spt", "insert/strict/spt"],
                                 "Local search: which neighbourhood? (strict acceptance)"),
        "neighbourhood_equal": (["adj/equal/spt", "swap/equal/spt", "insert/equal/spt"],
                                "Local search: which neighbourhood? (sideways moves allowed)"),
        "start_solution": (["insert/strict/spt", "insert/strict/fifo", "insert/strict/random"],
                           "Local search: does the start solution matter?")},
    "sa_study": {
        "cooling": (["a0.90", "a0.95", "a0.99"], "SA: how fast should the temperature fall?"),
        "start_temperature": (["a0.95/p0=0.2", "a0.95", "a0.95/p0=0.8"],
                              "SA: how hot should the search start?"),
        "neighbourhood": (["a0.95", "a0.95/swap", "a0.95/adj"], "SA: which neighbourhood?"),
        "start_solution": (["a0.95", "a0.95/random-start"], "SA: does the start solution matter?")},
    "ga_study": {
        "operators": (["baseline", "PPX", "swap-mut"], "GA: which crossover / mutation operator?"),
        "selection": (["baseline", "roulette", "tournament-k5"], "GA: which parent selection?"),
        "population": (["pop20", "baseline", "pop100"], "GA: how large a population?"),
        "diversity_control": (["baseline", "no-elitism", "pm0.05", "pm0.8"],
                              "GA: elitism and mutation rate"),
        "seeding": (["baseline", "no-seeding"], "GA: seed the population with FIFO/SPT?")},
}

# Readable names for the short configuration labels used in the YAML files
# (the short labels stay in the CSVs and file names).
DISPLAY = {
    "csp_study": {"min_slack/full": "min-slack order, full propagation (default)",
                  "spt/full": "SPT order, full propagation",
                  "mwkr/full": "MWKR order, full propagation",
                  "fifo/full": "FIFO order, full propagation",
                  "min_slack/forward": "min-slack order, forward checking only",
                  "min_slack/none": "min-slack order, no propagation",
                  "all-branching": "branch on every job (no conflict set)",
                  "warm-start-spt": "start with SPT makespan as bound",
                  "first-solution": "stop at first solution"},
    "ls_study": {"adj/strict/spt": "adjacent swap, strict, SPT start",
                 "swap/strict/spt": "swap, strict, SPT start",
                 "insert/strict/spt": "insert, strict, SPT start",
                 "adj/equal/spt": "adjacent swap, sideways, SPT start",
                 "swap/equal/spt": "swap, sideways, SPT start",
                 "insert/equal/spt": "insert, sideways, SPT start",
                 "insert/strict/fifo": "insert, strict, FIFO start",
                 "insert/strict/random": "insert, strict, random start",
                 "insert/equal/fifo": "insert, sideways, FIFO start",
                 "adj/best/spt": "adjacent swap, best-improvement, SPT start"},
    "sa_study": {"a0.90": "alpha 0.90 (faster cooling)",
                 "a0.95": "alpha 0.95 (baseline)",
                 "a0.99": "alpha 0.99 (slower cooling)",
                 "a0.95/p0=0.2": "cold start (T0 for p0 = 0.2)",
                 "a0.95/p0=0.8": "hot start (T0 for p0 = 0.8)",
                 "a0.95/swap": "swap neighbourhood",
                 "a0.95/adj": "adjacent-swap neighbourhood",
                 "a0.95/random-start": "random start solution"},
    "ga_study": {"baseline": "baseline",
                 "PPX": "PPX crossover",
                 "swap-mut": "swap mutation",
                 "roulette": "roulette selection",
                 "tournament-k5": "tournament size 5",
                 "pop20": "population 20",
                 "pop100": "population 100",
                 "no-elitism": "no elitism",
                 "pm0.05": "mutation prob. 0.05",
                 "pm0.8": "mutation prob. 0.8",
                 "no-seeding": "no FIFO/SPT seeding"},
}
BASELINE = {"ls_study": "insert/strict/spt", "sa_study": "a0.95", "ga_study": "baseline", "csp_study": "min_slack/full"}
STUDY_SETUP = {
    "ls_study": "orange = setting used in the main benchmark  |  all: first-improvement "
                "(except one), stop after 5000 evaluations without improvement",
    "sa_study": "orange = baseline: alpha 0.95, 500 evaluations per temperature, T0 for p0 = 0.5, "
                "insert moves, SPT start",
    "ga_study": "orange = baseline: pop 50, POX, insert mutation 0.3, tournament k=3, 2 elites, "
                "FIFO+SPT seeded",
}

READ_BOX = "box = middle 50 % of runs, line = median, circle = outlier"


# ------------------------------------------------------------------ helpers
def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def summarize(runs: list[dict]) -> list[dict]:
    """Statistics per (instance, algorithm) in the order they appear."""
    groups = defaultdict(list)
    for r in runs:
        groups[(r["instance"], r["algorithm"])].append(r)
    out = []
    for (inst, algo), rs in groups.items():
        ms = np.array([num(r["makespan"]) for r in rs if num(r["makespan"]) is not None])
        rt = np.array([num(r["runtime_s"]) for r in rs])
        ev = np.array([num(r["n_evals"]) for r in rs])
        lb = num(rs[0]["lower_bound"])
        statuses = defaultdict(int)
        for r in rs:
            statuses[r["status"]] += 1
        has = len(ms) > 0
        out.append({
            "instance": inst, "size": f"{rs[0]['n_jobs']}x{rs[0]['n_machines']}",
            "n_ops": rs[0]["n_ops"], "algorithm": algo, "runs": len(rs),
            "feasible_runs": sum(r["feasible"] == "True" for r in rs),
            "status": ";".join(f"{k}:{v}" for k, v in statuses.items()),
            "best": int(ms.min()) if has else "",
            "worst": int(ms.max()) if has else "",
            "mean": round(float(ms.mean()), 2) if has else "",
            "median": round(float(np.median(ms)), 2) if has else "",
            # a single (deterministic) run has no spread: left empty, not 0
            "std": round(float(ms.std(ddof=1)), 2) if len(ms) > 1 else "",
            "variance": round(float(ms.var(ddof=1)), 2) if len(ms) > 1 else "",
            "lower_bound": int(lb),
            "best_gap_to_lb_pct": round(100 * (ms.min() - lb) / lb, 2) if has else "",
            "mean_gap_to_lb_pct": round(100 * (ms.mean() - lb) / lb, 2) if has else "",
            "mean_runtime_s": round(float(rt.mean()), 4),
            "max_runtime_s": round(float(rt.max()), 4),
            "mean_evals": int(ev.mean()),
        })
    return out


# ------------------------------------------------------------------ statistical tests
def rank_sum_test(a, b) -> tuple[float, float]:
    """Two-sided Mann-Whitney U test (Wilcoxon rank-sum test).

    Why this test: each configuration has only 10 independent runs and the
    makespans are not normally distributed (discrete values, skewed), so a
    rank test is used instead of a t-test.  Runs of different algorithms
    with the same seed are NOT paired (they use the random numbers
    differently), hence the unpaired test.

    Normal approximation with tie correction and continuity correction (the
    standard large-sample form; adequate for 10 vs 10 runs).
    Returns (U of sample a, p-value).
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    n1, n2 = len(a), len(b)
    x = np.concatenate([a, b])
    n = n1 + n2
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(n)
    ranks[order] = np.arange(1, n + 1)
    _, inv, counts = np.unique(x, return_inverse=True, return_counts=True)
    ranks = (np.bincount(inv, weights=ranks) / counts)[inv]          # average ranks for ties
    u1 = ranks[:n1].sum() - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2
    var = n1 * n2 / 12 * ((n + 1) - (counts ** 3 - counts).sum() / (n * (n - 1)))
    if var <= 0:                                                       # all values equal
        return float(u1), 1.0
    z = max(abs(u1 - mu) - 0.5, 0) / math.sqrt(var)
    return float(u1), float(math.erfc(z / math.sqrt(2)))


def prob_better(a, b) -> float:
    """Vargha-Delaney A: probability that a random run of A has a SMALLER
    (better) makespan than a random run of B (ties count 1/2).  0.5 = no
    difference; an effect size that is easier to explain than U."""
    a, b = np.asarray(a, float)[:, None], np.asarray(b, float)[None, :]
    return float((a < b).mean() + 0.5 * (a == b).mean())


def holm(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values (controls the error rate when several
    comparisons are made on the same data)."""
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj.tolist()


def comparison_tests(name: str, runs: list[dict]) -> list[dict]:
    """Rank tests between configurations that have repeated (seeded) runs.

    main: every pair of LS / SA / GA per instance.
    *_study: every configuration against the study baseline.
    One test family per (experiment, instance); Holm correction inside it.
    """
    base = name.replace("_quick", "")
    out = []
    for inst in dict.fromkeys(r["instance"] for r in runs):
        data = defaultdict(list)
        for r in runs:
            if r["instance"] == inst and r["seed"] != "" and r["makespan"] != "":
                data[r["algorithm"]].append(int(r["makespan"]))
        data = {k: v for k, v in data.items() if len(v) >= 2}
        if base == "main":
            pairs = [(a, b) for i, a in enumerate(data) for b in list(data)[i + 1:]]
        elif base in BASELINE and BASELINE[base] in data:
            pairs = [(a, BASELINE[base]) for a in data if a != BASELINE[base]]
        else:
            continue
        family = []
        for a, b in pairs:
            u, p = rank_sum_test(data[a], data[b])
            family.append({"instance": inst, "A": a, "B": b, "runs_A": len(data[a]),
                           "runs_B": len(data[b]), "median_A": float(np.median(data[a])),
                           "median_B": float(np.median(data[b])),
                           "P(A better than B)": round(prob_better(data[a], data[b]), 3),
                           "U": u, "p": round(p, 4)})
        for row, p_adj in zip(family, holm([f["p"] for f in family])):
            row["p_holm"] = round(p_adj, 4)
            row["significant (p_holm < 0.05)"] = "yes" if p_adj < 0.05 else "no"
        out += family
    return out


def to_markdown(rows: list[dict], cols: list[str]) -> str:
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def load_histories(exp_dir: Path, instance: str, label: str) -> list[list[dict]]:
    hs = []
    for p in sorted((exp_dir / "histories").glob(f"{instance}__{safe_label(label)}__seed*.csv"),
                    key=lambda q: int(q.stem.rsplit("seed", 1)[1]) if q.stem[-1].isdigit() else 0):
        hs.append(read_csv(p))
    return hs


def mean_curve(histories, x_key="evals", y_key="best", n_points=200):
    """Average a set of step-wise best-so-far curves on a common x grid.

    The value at x is the last logged value with x_log <= x (best-so-far is a
    step function).  A run that stopped early keeps its final value.
    Returns (grid, mean, min, max).
    """
    xmax = max(float(h[-1][x_key]) for h in histories)
    grid = np.linspace(0, xmax, n_points)
    vals = []
    for h in histories:
        xs = np.array([float(r[x_key]) for r in h])
        ys = np.array([float(r[y_key]) for r in h])
        idx = np.clip(np.searchsorted(xs, grid, side="right") - 1, 0, len(xs) - 1)
        vals.append(ys[idx])
    vals = np.array(vals)
    return grid, vals.mean(axis=0), vals.min(axis=0), vals.max(axis=0)


def load_schedule(exp_dir: Path, instance: str, label: str):
    p = exp_dir / "schedules" / f"{instance}__{safe_label(label)}.csv"
    if not p.exists():
        return None
    inst = load_instance(instance)
    start = np.zeros_like(inst.proc)
    for r in read_csv(p):
        start[int(r["job"]), int(r["op"])] = int(r["start"])
    sched = Schedule(inst, start)
    assert not check_schedule(sched), f"stored schedule {p} is infeasible"
    return sched


# ------------------------------------------------------------------ per experiment
def analyze_heuristics_all(exp_dir, runs, figdir):
    by = defaultdict(dict)
    for r in runs:
        by[r["instance"]][r["algorithm"]] = r
    xs, ys, gs, rts = [], [], [], []
    wins = defaultdict(int)
    for inst, d in by.items():
        for algo, r in d.items():
            xs.append(int(r["n_ops"]))
            ys.append(float(r["gap_to_lb_pct"]))
            rts.append(float(r["runtime_s"]) * 1000)
            gs.append(algo)
        if "FIFO" in d and "SPT" in d:
            a, b = int(d["FIFO"]["makespan"]), int(d["SPT"]["makespan"])
            wins["FIFO better" if a < b else "SPT better" if b < a else "tie"] += 1
    n_inst = len(by)
    viz.scatter_xy(xs, ys, None, figdir / "gap_vs_size.png",
                   f"FIFO vs SPT on all {n_inst} instances: distance to the lower bound",
                   "instance size (number of operations = jobs x machines)",
                   "gap to lower bound (%)", series=gs, dodge=6,
                   subtitle="lower is better  |  one dot per instance and rule  |  "
                            "0 % = makespan equals the bound (provably optimal)")
    viz.scatter_xy(xs, rts, None, figdir / "runtime_vs_size.png",
                   "Runtime of FIFO and SPT vs. instance size",
                   "instance size (number of operations)", "runtime (milliseconds)",
                   series=gs, dodge=6,
                   subtitle="one run per instance, pure Python on one laptop  |  "
                            "values below ~1 ms are timer noise")
    util = [float(r["mean_utilization"]) for r in runs]
    viz.scatter_xy(xs, util, None, figdir / "utilization_vs_size.png",
                   "Machine utilisation of FIFO and SPT schedules",
                   "instance size (number of operations)",
                   "mean machine utilisation (busy time / makespan)", series=gs, dodge=6,
                   subtitle="higher is better  |  1.0 = machines never idle before the makespan")
    (exp_dir / "fifo_vs_spt.json").write_text(json.dumps(dict(wins), indent=2))


def _params(run: dict) -> dict:
    try:
        return json.loads(run.get("params") or "{}")
    except json.JSONDecodeError:
        return {}


def analyze_main(exp_dir, runs, summary, figdir):
    instances = list(dict.fromkeys(r["instance"] for r in runs))
    algos = list(dict.fromkeys(r["algorithm"] for r in runs))
    srow = {(s["instance"], s["algorithm"]): s for s in summary}
    csp_curves, csp_end = {}, {}
    for inst in instances:
        lb = int(srow[(inst, algos[0])]["lower_bound"])
        size = srow[(inst, algos[0])]["size"]
        n = max(int(srow[(inst, a)]["runs"]) for a in algos)   # runs of the stochastic algorithms
        # bar: mean (deterministic: the single value) with min-max whiskers
        means = [float(srow[(inst, a)]["mean"]) for a in algos]
        lo = [means[i] - float(srow[(inst, a)]["best"]) for i, a in enumerate(algos)]
        hi = [float(srow[(inst, a)]["worst"]) - means[i] for i, a in enumerate(algos)]
        ticks = []
        for a in algos:
            s = srow[(inst, a)]
            if a == "CSP":
                ticks.append("CSP\nproven optimal" if s["status"].startswith("OPTIMAL")
                             else "CSP\ntime limit")
            else:
                ticks.append(f"{a}\n{s['runs']} run{'s' if int(s['runs']) > 1 else ''}")
        viz.bar_comparison(ticks, means, figdir / f"{inst}_comparison.png",
                           f"{inst} ({size}): makespan of every algorithm",
                           errors=[lo, hi], reference=lb, reference_label="lower bound",
                           colors=[viz.ALGO_COLORS.get(a, viz.PALETTE[0]) for a in algos],
                           subtitle=f"lower is better  |  LS/SA/GA: bar = mean of {n} runs, "
                                    "whiskers = best and worst run")
        data = {a: [int(r["makespan"]) for r in runs if r["instance"] == inst and r["algorithm"] == a]
                for a in STOCHASTIC_LABELS if a in algos}
        viz.boxplot(data, figdir / f"{inst}_boxplot.png",
                    f"{inst} ({size}): spread of the final makespan over {n} runs",
                    subtitle=f"lower is better  |  {READ_BOX}")
        # convergence of the improvement methods (mean best-so-far, min-max band)
        curves, bands = {}, {}
        for a in STOCHASTIC_LABELS:
            hs = load_histories(exp_dir, inst, a)
            if hs:
                g, m, mn, mx = mean_curve(hs)
                curves[a], bands[a] = (g, m), (g, mn, mx)
        viz.convergence(curves, figdir / f"{inst}_convergence.png",
                        f"{inst} ({size}): best makespan found so far",
                        xlabel="objective evaluations (schedules decoded)",
                        lower_bound=lb, bands=bands,
                        subtitle=f"lower is better  |  line = mean of {n} runs, band = best to "
                                 "worst run  |  LS line ends when its longest run stopped")
        # GA diversity (separate charts with one unit each - never a dual axis)
        hs = load_histories(exp_dir, inst, "GA")
        if hs:
            pop = max(int(r["unique_individuals"]) for h in hs for r in h[:1])
            div_curves = {}
            for key, label, scale in [("unique_individuals", "distinct sequences", 100 / pop),
                                      ("unique_fitness", "distinct makespans", 100 / pop),
                                      ("mean_hamming", "positions differing from best", 100)]:
                g, m, _, _ = mean_curve(hs, x_key="generation", y_key=key)
                div_curves[label] = (g, m * scale)
            viz.convergence(div_curves, figdir / f"{inst}_ga_diversity.png",
                            f"{inst}: how diverse is the GA population?",
                            xlabel="generation", ylabel="% (of population size / of positions)",
                            ylim=(0, 105), legend_loc=(0.45, 0.62),
                            end_text={k: f"{v[1][-1]:.0f} %" for k, v in div_curves.items()},
                            subtitle=f"higher = more diverse  |  mean of {n} runs, "
                                     f"population size {pop}")
            g, m, mn, mx = mean_curve(hs, x_key="generation", y_key="fitness_std")
            viz.convergence({"GA": (g, m)}, figdir / f"{inst}_ga_fitness_std.png",
                            f"{inst}: spread of makespans inside the GA population",
                            xlabel="generation", ylabel="std. dev. of makespan in population",
                            bands={"GA": (g, mn, mx)}, ylim=(0, None),
                            subtitle=f"higher = more varied population  |  line = mean of {n} "
                                     "runs, band = lowest to highest run")
            g, m, _, _ = mean_curve(hs, x_key="generation", y_key="mean")
            g2, b, _, _ = mean_curve(hs, x_key="generation", y_key="gen_best")
            viz.convergence({"population mean": (g, m), "best in generation": (g2, b)},
                            figdir / f"{inst}_ga_fitness.png",
                            f"{inst}: GA average vs. best individual per generation",
                            xlabel="generation", lower_bound=lb,
                            subtitle=f"lower is better  |  mean of {n} runs  |  gap between "
                                     "lines = how far the average individual lags behind")
        # one SA trace: current vs best (shows accepted worse moves)
        hs = load_histories(exp_dir, inst, "SA")
        if hs:
            h = hs[0]
            x = [float(r["evals"]) for r in h]
            viz.convergence({"current solution": (x, [float(r["current"]) for r in h]),
                             "best so far": (x, [float(r["best"]) for r in h])},
                            figdir / f"{inst}_sa_trace_seed1.png",
                            f"{inst}: inside one SA run (seed 1)", lower_bound=lb,
                            subtitle="lower is better  |  upward jumps of the current "
                                     "solution = accepted worse moves")
            sa_run = next(r for r in runs if r["instance"] == inst and r["algorithm"] == "SA")
            p = {**sa_defaults(), **_params(sa_run)}
            viz.convergence({"temperature": (x, [float(r["temperature"]) for r in h])},
                            figdir / f"{inst}_sa_temperature_seed1.png",
                            f"{inst}: SA temperature during one run (seed 1)",
                            ylabel="temperature T", ylim=(0, None),
                            subtitle=f"T is multiplied by alpha = {p['alpha']} every "
                                     f"{p['steps_per_temp']} evaluations  |  high T = worse moves "
                                     "accepted often")
        hs = load_histories(exp_dir, inst, "CSP")
        if hs and hs[0]:
            t = [float(r["time_s"]) for r in hs[0]]
            gap = [100 * (float(r["best"]) - lb) / lb for r in hs[0]]
            s = srow[(inst, "CSP")]
            end = float(s["max_runtime_s"])
            csp_curves[inst] = (t + [max(end, t[-1])], gap + [gap[-1]])
            how = ("proven optimal" if s["status"].startswith("OPTIMAL")
                   else f"stopped at {end:.0f} s limit")
            csp_end[inst] = f"{inst}: {s['best']} ({how})"
        # Gantt charts of the best schedule of each algorithm
        for a in algos:
            sch = load_schedule(exp_dir, inst, a)
            if sch is not None:
                s = srow[(inst, a)]
                if a in STOCHASTIC_LABELS:
                    note = f"best of {s['runs']} runs"
                elif a == "CSP":
                    note = ("CSP proved this schedule optimal" if s["status"].startswith("OPTIMAL")
                            else "best schedule CSP found before the time limit (not proven optimal)")
                else:
                    note = "deterministic rule, single run"
                viz.gantt(sch, figdir / "gantt" / f"{inst}_{a}.png",
                          f"{inst}: {a} schedule, makespan C_max = {sch.makespan}",
                          subtitle=f"{note}  |  one row per machine, number in bar = job")
    if csp_curves:
        viz.convergence(csp_curves, figdir / "csp_incumbent_over_time.png",
                        "CSP branch & bound: best schedule found vs. time",
                        xlabel="time (s, logarithmic)", ylabel="gap to lower bound (%)",
                        logx=True, step=True, end_text=csp_end, ylim=(0, None),
                        subtitle="lower is better  |  each step down = better schedule found  "
                                 "|  line ends when the search stopped")


def sa_defaults() -> dict:
    from jssp.algorithms.sa import DEFAULTS
    return dict(DEFAULTS)


def _csp_status(run: dict) -> str:
    if _params(run).get("mode") == "first":
        return "stopped at first solution (by design)"
    if run["status"] == "OPTIMAL":
        return "proven optimal"
    return "time limit reached (not proven)"


CSP_GROUPS = ["proven optimal", "time limit reached (not proven)",
              "stopped at first solution (by design)"]


def analyze_study(name, exp_dir, runs, summary, figdir):
    instances = list(dict.fromkeys(r["instance"] for r in runs))
    algos = list(dict.fromkeys(r["algorithm"] for r in runs))
    show = DISPLAY.get(name, {})
    disp = lambda a: show.get(a, a)   # noqa: E731
    for inst in instances:
        lb = int(next(s["lower_bound"] for s in summary if s["instance"] == inst))
        size = next(s["size"] for s in summary if s["instance"] == inst)
        data = {a: [int(r["makespan"]) for r in runs
                    if r["instance"] == inst and r["algorithm"] == a and r["makespan"]]
                for a in algos}
        data = {k: v for k, v in data.items() if v}
        n = max(len(v) for v in data.values())
        if name == "csp_study":
            rows = {r["algorithm"]: r for r in runs if r["instance"] == inst}
            labs = [a for a in algos if a in rows]
            groups = [_csp_status(rows[a]) for a in labs]
            vals = [int(rows[a]["makespan"]) for a in labs]
            limit = max(float(rows[a]["runtime_s"]) for a in labs)
            med = float(np.median(vals))
            clip = 1.5 * med if max(vals) > 1.5 * med else None
            viz.dot_plot([disp(a) for a in labs], vals, figdir / f"{inst}_makespan.png",
                         f"{inst} ({size}): CSP search settings, makespan reached",
                         "makespan (lower is better)", groups=groups, group_order=CSP_GROUPS,
                         reference=lb, reference_label="lower bound", clip=clip,
                         subtitle="one run per setting, time limit 30 s  |  colour = how "
                                  "the search ended")
            nodes = [int(rows[a]["n_evals"]) for a in labs]
            viz.dot_plot([disp(a) for a in labs], nodes, figdir / f"{inst}_nodes.png",
                         f"{inst} ({size}): CSP search effort",
                         "search nodes explored (logarithmic axis)", groups=groups,
                         group_order=CSP_GROUPS, logx=True,
                         subtitle="fewer nodes for a proof = more efficient search  |  "
                                  f"time-limited runs show how many nodes fit into ~{limit:.0f} s")
            continue
        setup = STUDY_SETUP.get(name, "")
        viz.boxplot({disp(a): v for a, v in data.items()}, figdir / f"{inst}_boxplot.png",
                    f"{inst} ({size}): final makespan per configuration ({n} runs each)",
                    ylabel="makespan (lower is better)",
                    single_color=viz.PALETTE[0], horizontal=True,
                    highlight=disp(BASELINE[name]) if name in BASELINE else None,
                    subtitle=f"{READ_BOX}\n{setup}")
        for gname, (labels, question) in STUDY_GROUPS.get(name, {}).items():
            curves, bands = {}, {}
            for a in labels:
                hs = load_histories(exp_dir, inst, a)
                if hs:
                    g, m, mn, mx = mean_curve(hs)
                    curves[disp(a)], bands[disp(a)] = (g, m), (g, mn, mx)
            if curves:
                viz.convergence(curves, figdir / f"{inst}_convergence_{gname}.png",
                                f"{inst}: {question}",
                                xlabel="objective evaluations (schedules decoded)",
                                subtitle=f"lower is better  |  mean best-so-far of {n} runs  |  "
                                         "a line ends when its longest run stopped")
            if name == "ga_study":
                curves = {}
                for a in labels:
                    hs = load_histories(exp_dir, inst, a)
                    if hs:
                        g, m, _, _ = mean_curve(hs, x_key="evals", y_key="mean_hamming")
                        curves[disp(a)] = (g, 100 * m)
                if curves:
                    viz.convergence(curves, figdir / f"{inst}_diversity_{gname}.png",
                                    f"{inst}: {question} - population diversity",
                                    xlabel="objective evaluations (schedules decoded)",
                                    ylabel="positions differing from best (%)", ylim=(0, 100),
                                    subtitle=f"higher = more diverse population  |  mean of {n} "
                                             "runs  |  0 % = all individuals equal the best")


def analyze(name: str):
    exp_dir = RESULTS / name
    runs = read_csv(exp_dir / "runs.csv")
    if not runs:
        return
    figdir = RESULTS / "figures" / name
    summary = summarize(runs)
    write_csv(exp_dir / "summary.csv", summary)
    cols = ["instance", "size", "algorithm", "runs", "feasible_runs", "status", "best", "worst",
            "mean", "std", "variance", "lower_bound", "best_gap_to_lb_pct", "mean_runtime_s",
            "mean_evals"]
    (exp_dir / "summary.md").write_text(to_markdown(summary, cols), encoding="utf-8")
    tests = comparison_tests(name, runs)
    if tests:
        write_csv(exp_dir / "tests.csv", tests)
        (exp_dir / "tests.md").write_text(
            "Two-sided Mann-Whitney U tests on final makespans (normal approximation), "
            "Holm-corrected per instance.  P(A better than B) = Vargha-Delaney A "
            "(0.5 = no difference).  Generated by experiments/analyze.py.\n\n"
            + to_markdown(tests, list(tests[0])), encoding="utf-8")
    if name.startswith("heuristics_all"):
        analyze_heuristics_all(exp_dir, runs, figdir)
    elif name.startswith("main"):
        analyze_main(exp_dir, runs, summary, figdir)
    else:
        analyze_study(name.replace("_quick", ""), exp_dir, runs, summary, figdir)
    print(f"{name}: {len(runs)} runs, {len(summary)} groups -> {exp_dir / 'summary.csv'}, {figdir}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("experiments", nargs="*", help="experiment names (default: all in results/)")
    args = ap.parse_args(argv)
    names = args.experiments or sorted(p.parent.name for p in RESULTS.glob("*/runs.csv"))
    for n in names:
        analyze(n)


if __name__ == "__main__":
    main()
