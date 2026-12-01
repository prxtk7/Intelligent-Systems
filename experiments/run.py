"""Experiment runner: YAML config -> CSV results.

    python experiments/run.py experiments/configs/main.yaml
    python experiments/run.py experiments/configs/main.yaml --quick   # tiny smoke run
    python experiments/run.py experiments/configs/main.yaml --only SA # re-run one algorithm

Config format (see experiments/configs/*.yaml):

    name: main
    instances: [ft06, ft10, abz7]        # short names, paths, or "all"
    seeds: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]   # used for stochastic algorithms
    algorithms:
      - label: SA                         # name used in CSVs and plots
        solver: sa                        # key in algorithms/registry.py
        params: {max_evals: 50000}        # overrides the solver defaults

Outputs (results/<name>/):
    runs.csv          one row per (instance, algorithm, seed) run
    histories/*.csv   convergence history of every run
    schedules/*.csv   best schedule (start/end of every operation) per instance+algorithm
    meta.json         config, start/end time, Python/numpy versions, machine

Every returned schedule is checked with validate.check_schedule; the
"feasible" column records the result and the run is flagged in the console
if it ever fails.  Deterministic algorithms run once (seed column empty).

--only LABEL ...  re-runs only the listed algorithm labels of a config and
merges them into the existing results: rows, histories and schedules of the
other labels are kept untouched, and meta.json records the partial re-run.
Used after a bug fix that affects one algorithm only, so that e.g. the
time-limited CSP runs (whose result depends on machine speed) are not
silently replaced.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jssp.algorithms.registry import STOCHASTIC, get_solver  # noqa: E402
from jssp.io import list_benchmarks, load_instance, short_name  # noqa: E402
from jssp.objectives import summary  # noqa: E402
from jssp.validate import check_schedule  # noqa: E402

RUN_COLUMNS = ["experiment", "instance", "n_jobs", "n_machines", "n_ops", "algorithm", "solver",
               "seed", "status", "feasible", "makespan", "lower_bound", "gap_to_lb_pct",
               "runtime_s", "n_evals", "mean_utilization", "min_utilization", "max_utilization",
               "total_idle_time", "mean_flow_time", "total_job_waiting", "extra", "params"]


def write_csv(path: Path, rows: list[dict], columns: list[str] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = columns or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def safe_label(label: str) -> str:
    """Label -> file-name friendly string ('adj/strict/spt' -> 'adj_strict_spt')."""
    return "".join(c if c.isalnum() or c in "-_.=" else "_" for c in label)


def resolve_instances(spec) -> list:
    if spec == "all":
        return [str(p) for p in list_benchmarks()]
    return list(spec)


def read_runs(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_experiment(cfg: dict, out_root: Path = ROOT / "results", quick: bool = False,
                   verbose: bool = True, only: list[str] | None = None) -> Path:
    """Run every (instance, algorithm, seed) of a config and write the result files.

    only: optional list of algorithm labels to (re-)run; see module docstring.
    """
    name = cfg["name"] + ("_quick" if quick else "")
    out = out_root / name
    seeds = cfg.get("seeds", list(range(1, 11)))
    if quick:
        seeds = seeds[:2]
    meta = {"config": cfg, "quick": quick, "started": datetime.now().isoformat(timespec="seconds"),
            "python": sys.version.split()[0], "numpy": np.__version__,
            "platform": platform.platform(), "processor": platform.processor()}
    algorithms = cfg["algorithms"]
    kept: list[dict] = []          # rows of other labels (partial re-run only)
    if only:
        unknown = set(only) - {a["label"] for a in algorithms}
        if unknown:
            raise ValueError(f"--only: labels {sorted(unknown)} are not in config '{cfg['name']}'")
        if not (out / "runs.csv").exists():
            raise FileNotFoundError(f"--only needs existing results in {out}")
        algorithms = [a for a in algorithms if a["label"] in only]
        kept = [r for r in read_runs(out / "runs.csv") if r["algorithm"] not in only]
    inst_pos = {short_name(s): i for i, s in enumerate(resolve_instances(cfg["instances"]))}
    algo_pos = {a["label"]: i for i, a in enumerate(cfg["algorithms"])}

    def all_rows():
        """Kept + new rows in config order (instance, algorithm, seed)."""
        return sorted(kept + rows, key=lambda r: (inst_pos.get(r["instance"], 0),
                                                   algo_pos[r["algorithm"]],
                                                   int(r["seed"]) if r["seed"] != "" else 0))

    rows = []
    best_by_key: dict = {}
    n_infeasible = 0
    t_all = time.perf_counter()
    for inst_spec in resolve_instances(cfg["instances"]):
        inst = load_instance(inst_spec)
        for algo in algorithms:
            label, solver_name = algo["label"], algo["solver"]
            params = dict(algo.get("params", {}))
            if quick:   # shrink budgets so the whole pipeline can be smoke-tested in seconds
                if solver_name in STOCHASTIC:
                    params["max_evals"] = 500
                if solver_name == "csp":
                    params["time_limit_s"] = 1.0
            solve = get_solver(solver_name)
            run_seeds = seeds if solver_name in STOCHASTIC else [None]
            for seed in run_seeds:
                rng = np.random.default_rng(seed) if seed is not None else None
                res = solve(inst, params, rng)
                feasible = res.schedule is not None and not check_schedule(res.schedule)
                if res.schedule is not None and not feasible:
                    n_infeasible += 1
                    print(f"!! INFEASIBLE schedule: {inst.name} {label} seed={seed}")
                stats = summary(res.schedule) if res.schedule is not None else {}
                extra = {k: v for k, v in res.info.items()
                         if k not in ("sequence", "config") and not isinstance(v, (list, dict))}
                row = {"experiment": cfg["name"], "instance": inst.name, "n_jobs": inst.n_jobs,
                       "n_machines": inst.n_machines, "n_ops": inst.total_ops, "algorithm": label,
                       "solver": solver_name, "seed": "" if seed is None else seed,
                       "status": res.status, "feasible": feasible,
                       "makespan": "" if res.makespan is None else res.makespan,
                       "lower_bound": inst.lower_bound(), "runtime_s": round(res.runtime_s, 4),
                       "n_evals": res.n_evals, **stats,
                       "extra": json.dumps(extra), "params": json.dumps(params)}
                rows.append(row)
                if res.history:
                    tag = f"{inst.name}__{safe_label(label)}__seed{'-' if seed is None else seed}"
                    write_csv(out / "histories" / f"{tag}.csv", res.history)
                key = (inst.name, label)
                if feasible and (key not in best_by_key or res.makespan < best_by_key[key].makespan):
                    best_by_key[key] = res
                if verbose:
                    print(f"{inst.name:6s} {label:18s} seed={'-' if seed is None else seed:>3} "
                          f"{res.status:11s} C_max={row['makespan']!s:>6} "
                          f"t={res.runtime_s:7.2f}s evals={res.n_evals}", flush=True)
            write_csv(out / "runs.csv", all_rows(), RUN_COLUMNS)  # save progress after each algorithm
    for (iname, label), res in best_by_key.items():
        write_csv(out / "schedules" / f"{iname}__{safe_label(label)}.csv", res.schedule.as_rows())
    finished = datetime.now().isoformat(timespec="seconds")
    if only:   # keep the original meta data, append a record of this partial re-run
        full = json.loads((out / "meta.json").read_text(encoding="utf-8"))
        full.setdefault("partial_reruns", []).append(
            {"labels": list(only), "started": meta["started"], "finished": finished,
             "runtime_s": round(time.perf_counter() - t_all, 1), "n_runs": len(rows),
             "n_infeasible": n_infeasible, "python": meta["python"], "numpy": meta["numpy"],
             "config": cfg})
        full["n_runs"] = len(all_rows())
        full["n_infeasible"] = sum(r["feasible"] not in (True, "True") for r in all_rows()
                                   if r["makespan"] != "")
        meta = full
    else:
        meta["finished"] = finished
        meta["total_runtime_s"] = round(time.perf_counter() - t_all, 1)
        meta["n_runs"] = len(rows)
        meta["n_infeasible"] = n_infeasible
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    if verbose:
        print(f"\n{len(rows)} runs, {n_infeasible} infeasible, "
              f"{meta['total_runtime_s']} s -> {out}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", nargs="+", help="YAML experiment config(s)")
    ap.add_argument("--quick", action="store_true", help="tiny budgets, 2 seeds (pipeline smoke test)")
    ap.add_argument("--only", nargs="+", metavar="LABEL",
                    help="re-run only these algorithm labels and merge into existing results")
    args = ap.parse_args(argv)
    for path in args.config:
        cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        run_experiment(cfg, quick=args.quick, only=args.only)


if __name__ == "__main__":
    main()
