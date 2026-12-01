"""Benchmark result generation: experiment runner, CSV output, statistics, registry, CLI."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments"))

from analyze import mean_curve, summarize  # noqa: E402
from run import RUN_COLUMNS, run_experiment, safe_label  # noqa: E402

from jssp.algorithms.base import OPTIMAL  # noqa: E402
from jssp.algorithms.registry import SOLVERS, STOCHASTIC, get_solver  # noqa: E402
from jssp.cli import main as cli_main  # noqa: E402
from jssp.io import load_instance  # noqa: E402
from jssp.validate import is_feasible  # noqa: E402

CFG = {
    "name": "pytest_exp",
    "instances": ["ft06"],
    "seeds": [1, 2, 3],
    "algorithms": [
        {"label": "FIFO", "solver": "fifo"},
        {"label": "CSP", "solver": "csp", "params": {"time_limit_s": 10}},
        {"label": "SA/fast", "solver": "sa", "params": {"max_evals": 300}},
        {"label": "GA", "solver": "ga", "params": {"max_evals": 300, "pop_size": 20}},
    ],
}


@pytest.fixture(scope="module")
def exp_dir(tmp_path_factory):
    return run_experiment(CFG, out_root=tmp_path_factory.mktemp("res"), verbose=False)


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_runs_csv_rows_and_columns(exp_dir):
    rows = read(exp_dir / "runs.csv")
    assert list(rows[0].keys()) == RUN_COLUMNS
    # deterministic: 1 run each; stochastic: one per seed
    assert len(rows) == 1 + 1 + 3 + 3
    assert all(r["feasible"] == "True" for r in rows)
    sa_seeds = [r["seed"] for r in rows if r["algorithm"] == "SA/fast"]
    assert sa_seeds == ["1", "2", "3"]
    assert [r["seed"] for r in rows if r["algorithm"] == "FIFO"] == [""]
    assert next(r for r in rows if r["algorithm"] == "CSP")["status"] == OPTIMAL
    assert all(int(r["makespan"]) >= int(r["lower_bound"]) for r in rows)
    assert json.loads(next(r for r in rows if r["algorithm"] == "SA/fast")["params"])["max_evals"] == 300


def test_histories_schedules_meta_written(exp_dir):
    assert (exp_dir / "histories" / "ft06__SA_fast__seed1.csv").exists()
    assert (exp_dir / "histories" / "ft06__GA__seed3.csv").exists()
    sched = read(exp_dir / "schedules" / "ft06__CSP.csv")
    assert len(sched) == 36
    meta = json.loads((exp_dir / "meta.json").read_text())
    assert meta["n_runs"] == 8 and meta["n_infeasible"] == 0
    assert meta["config"]["seeds"] == [1, 2, 3]


def test_results_reproducible(tmp_path, exp_dir):
    cfg = {**CFG, "algorithms": [CFG["algorithms"][2]]}
    again = run_experiment(cfg, out_root=tmp_path, verbose=False)
    a = [r["makespan"] for r in read(exp_dir / "runs.csv") if r["algorithm"] == "SA/fast"]
    b = [r["makespan"] for r in read(again / "runs.csv")]
    assert a == b


def test_summary_statistics_by_hand():
    runs = [{"instance": "x", "algorithm": "A", "makespan": m, "runtime_s": "1", "n_evals": "10",
             "lower_bound": "50", "status": "FEASIBLE", "feasible": "True", "n_jobs": "2",
             "n_machines": "2", "n_ops": "4"} for m in ["60", "62", "64"]]
    s = summarize(runs)[0]
    assert (s["best"], s["worst"], s["mean"], s["median"]) == (60, 64, 62.0, 62.0)
    assert s["variance"] == 4.0 and s["std"] == 2.0          # sample variance (ddof=1)
    assert s["best_gap_to_lb_pct"] == 20.0 and s["runs"] == 3


def test_mean_curve_step_function():
    h1 = [{"evals": "0", "best": "10"}, {"evals": "5", "best": "8"}]
    h2 = [{"evals": "0", "best": "12"}, {"evals": "10", "best": "6"}]
    grid, mean, lo, hi = mean_curve([h1, h2], n_points=3)          # grid 0, 5, 10
    assert grid.tolist() == [0, 5, 10]
    assert mean.tolist() == [11, 10, 7] and lo.tolist() == [10, 8, 6] and hi.tolist() == [12, 12, 8]


def test_safe_label():
    assert safe_label("adj/strict/spt") == "adj_strict_spt"
    assert safe_label("a0.95/p0=0.2") == "a0.95_p0=0.2"


def test_registry_every_solver_feasible(ft06):
    for name, solve in SOLVERS.items():
        cfg = {"max_evals": 500} if name in STOCHASTIC else {}
        res = solve(ft06, cfg, np.random.default_rng(0) if name in STOCHASTIC else None)
        assert res.schedule is not None and is_feasible(res.schedule), name
    with pytest.raises(ValueError):
        get_solver("does-not-exist")


def test_every_solver_on_large_instance_feasible():
    inst = load_instance("swv11")          # largest size class: 50 jobs x 10 machines
    for name, solve in SOLVERS.items():
        cfg = {"max_evals": 200} if name in STOCHASTIC else {"time_limit_s": 2} if name == "csp" else {}
        res = solve(inst, cfg, np.random.default_rng(0) if name in STOCHASTIC else None)
        assert res.schedule is not None and is_feasible(res.schedule), name
        assert res.makespan >= inst.lower_bound()


def test_cli_runs(tmp_path, capsys):
    out = tmp_path / "g.png"
    assert cli_main(["ft06", "sa", "--seed", "2", "--set", "max_evals=300", "--gantt", str(out)]) == 0
    assert out.exists()
    assert "feasible  True" in capsys.readouterr().out


# ---------------------------------------------------------------- statistics / partial re-run
from analyze import comparison_tests, holm, prob_better, rank_sum_test  # noqa: E402


def test_rank_sum_test_by_hand():
    # [1,2,3] vs [4,5,6]: U = 0, mean 4.5, sd sqrt(9*7/12) = 2.291,
    # z = (4.5 - 0.5) / 2.291 = 1.746  ->  two-sided p = 0.0809
    u, p = rank_sum_test([1, 2, 3], [4, 5, 6])
    assert u == 0 and abs(p - 0.0809) < 1e-3
    assert rank_sum_test([4, 5, 6], [1, 2, 3])[1] == p            # symmetric
    assert rank_sum_test([5, 5, 5], [5, 5, 5]) == (4.5, 1.0)      # all tied -> no evidence
    assert rank_sum_test(range(10), range(10, 20))[1] < 0.001     # fully separated, 10 vs 10


def test_prob_better_and_holm():
    assert prob_better([1, 2], [3, 4]) == 1.0 and prob_better([3, 3], [3, 3]) == 0.5
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_comparison_tests_only_for_repeated_runs(exp_dir):
    tests = comparison_tests("main", read(exp_dir / "runs.csv"))
    # FIFO and CSP have one run each -> only SA/fast vs GA is tested
    assert [(t["A"], t["B"]) for t in tests] == [("SA/fast", "GA")]


def test_partial_rerun_keeps_other_rows(tmp_path):
    cfg = {**CFG, "seeds": [1, 2]}
    out = run_experiment(cfg, out_root=tmp_path, verbose=False)
    before = read(out / "runs.csv")
    run_experiment(cfg, out_root=tmp_path, verbose=False, only=["SA/fast"])
    after = read(out / "runs.csv")
    assert [r["algorithm"] for r in after] == [r["algorithm"] for r in before]   # same order
    keep = lambda rows: [r for r in rows if r["algorithm"] != "SA/fast"]  # noqa: E731
    assert keep(after) == keep(before)                                # untouched
    meta = json.loads((out / "meta.json").read_text())
    assert meta["partial_reruns"][0]["labels"] == ["SA/fast"] and meta["n_runs"] == len(after)
    with pytest.raises(ValueError):
        run_experiment(cfg, out_root=tmp_path, verbose=False, only=["nope"])
