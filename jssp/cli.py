"""Command line: solve one instance with one algorithm.

Examples
    python -m jssp.cli ft06 spt
    python -m jssp.cli ft10 sa --seed 3 --set max_evals=50000 alpha=0.98 --gantt out.png
    python -m jssp.cli data/benchmarks/la01_10_jobs_5_resources.json csp --set time_limit_s=10
    python -m jssp.cli --list
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import yaml

from .algorithms.registry import DEFAULTS, SOLVERS, STOCHASTIC, get_solver
from .io import list_benchmarks, load_instance
from .objectives import summary
from .validate import check_schedule
from .viz import convergence, gantt


def parse_set(pairs):
    """['alpha=0.9', 'neighborhood=swap'] -> {'alpha': 0.9, 'neighborhood': 'swap'} (YAML-typed)."""
    out = {}
    for p in pairs or []:
        k, v = p.split("=", 1)
        out[k] = yaml.safe_load(v)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Solve a JSSP benchmark instance.")
    ap.add_argument("instance", nargs="?", help="short name (ft06) or path to JSON")
    ap.add_argument("algorithm", nargs="?", choices=sorted(SOLVERS))
    ap.add_argument("--seed", type=int, default=1, help="random seed (stochastic algorithms)")
    ap.add_argument("--set", nargs="*", metavar="KEY=VALUE", help="override algorithm parameters")
    ap.add_argument("--gantt", help="write a Gantt chart PNG to this path")
    ap.add_argument("--plot-history", help="write a convergence PNG to this path")
    ap.add_argument("--list", action="store_true", help="list benchmarks and algorithm defaults")
    args = ap.parse_args(argv)

    if args.list or not (args.instance and args.algorithm):
        print("benchmarks:", " ".join(p.stem.split("_")[0] for p in list_benchmarks()))
        print("algorithms:", ", ".join(sorted(SOLVERS)))
        for name, d in DEFAULTS.items():
            print(f"  {name} defaults: {d}")
        return 0

    inst = load_instance(args.instance)
    cfg = parse_set(args.set)
    rng = np.random.default_rng(args.seed) if args.algorithm in STOCHASTIC else None
    res = get_solver(args.algorithm)(inst, cfg, rng)

    print(f"instance  {inst.name} ({inst.size_label}, {inst.total_ops} operations, "
          f"lower bound {inst.lower_bound()})")
    print(f"algorithm {res.algorithm}  status {res.status}  runtime {res.runtime_s:.3f}s  "
          f"evaluations/nodes {res.n_evals}")
    if res.schedule is None:
        print("no schedule found")
        return 1
    errors = check_schedule(res.schedule)
    print(f"feasible  {not errors}")
    for e in errors[:5]:
        print("  ", e)
    print(json.dumps(summary(res.schedule), indent=2))
    if args.gantt:
        print("gantt ->", gantt(res.schedule, args.gantt,
                                f"{inst.name} - {res.algorithm} (C_max = {res.makespan})"))
    if args.plot_history and res.history:
        x_key = "evals" if "evals" in res.history[0] else "nodes"
        xs = [h[x_key] for h in res.history]
        ys = [h["best"] for h in res.history]
        print("history ->", convergence({res.algorithm: (xs, ys)}, args.plot_history,
                                        f"{inst.name} - {res.algorithm}", xlabel=x_key,
                                        lower_bound=inst.lower_bound()))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
