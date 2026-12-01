"""Part 2: CSP solver."""
import itertools

import pytest

from jssp.algorithms.base import FEASIBLE, INFEASIBLE, NO_SOLUTION, OPTIMAL
from jssp.algorithms.csp import solve
from jssp.decoder import Decoder
from jssp.io import load_instance
from jssp.validate import is_feasible


def brute_force_optimum(inst):
    """Enumerate every distinct operation sequence (all semi-active schedules)."""
    dec = Decoder(inst, "semi-active")
    base = [j for j in range(inst.n_jobs) for _ in range(inst.n_ops)]
    return min(dec.makespan(list(p)) for p in set(itertools.permutations(base)))


def test_tiny_optimal(tiny2x2):
    r = solve(tiny2x2)
    assert r.status == OPTIMAL and r.makespan == 5 and is_feasible(r.schedule)


def test_matches_brute_force(lecture3x3):
    opt = brute_force_optimum(lecture3x3)          # 1680 sequences
    for branching in ["gt", "all"]:
        r = solve(lecture3x3, {"branching": branching})
        assert r.status == OPTIMAL
        assert r.makespan == opt
        assert is_feasible(r.schedule)


@pytest.mark.parametrize("ordering", ["min_slack", "spt", "mwkr", "fifo"])
@pytest.mark.parametrize("propagation", ["forward", "full"])
def test_ft06_proven_optimal(ft06, ordering, propagation):
    r = solve(ft06, {"ordering": ordering, "propagation": propagation, "time_limit_s": 60})
    assert r.status == OPTIMAL
    assert r.makespan == 55                          # known optimum (lecture VL02)
    assert is_feasible(r.schedule)


def test_warm_start(ft06):
    r = solve(ft06, {"initial_ub": "fifo"})
    assert r.status == OPTIMAL and r.makespan == 55
    assert r.history[0]["best"] == 65                # FIFO incumbent first


def test_first_solution_mode_is_not_called_optimal(ft06):
    r = solve(ft06, {"mode": "first"})
    assert r.status == FEASIBLE and is_feasible(r.schedule)
    assert r.makespan >= 55


def test_too_small_horizon_is_infeasible(ft06):
    r = solve(ft06, {"horizon": 54})                 # optimum is 55
    assert r.status == INFEASIBLE and r.schedule is None


def test_limit_without_solution_reported(ft06):
    r = solve(load_instance("ft10"), {"node_limit": 10})
    assert r.status == NO_SOLUTION and r.schedule is None


def test_time_limit_gives_feasible_not_optimal():
    inst = load_instance("ft10")
    r = solve(inst, {"time_limit_s": 1.0})
    assert r.status == FEASIBLE
    assert is_feasible(r.schedule) and r.makespan >= inst.lower_bound()
    assert r.info["search_complete"] is False


def test_history_is_improving(ft06):
    r = solve(ft06)
    best = [h["best"] for h in r.history]
    assert best == sorted(best, reverse=True) and best[-1] == r.makespan


def test_bad_config_rejected(ft06):
    with pytest.raises(ValueError):
        solve(ft06, {"ordering": "nonsense"})
