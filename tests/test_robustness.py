"""Robustness and independent-check tests added in the final audit (2026-11-30).

These tests target gaps of the earlier suite:
  * the validator is compared with a slow, obviously-correct pairwise check;
  * the CSP (every search setting) is compared with brute force on random
    small instances, so pruning cannot silently cut off the optimum;
  * edge cases (one job, one machine, empty job) and the SA start-temperature
    calibration are covered.
"""
import itertools

import numpy as np
import pytest

from jssp.algorithms import csp, local_search, sa
from jssp.algorithms.base import OPTIMAL
from jssp.algorithms.neighborhoods import KINDS, all_moves, apply_move, random_move
from jssp.algorithms.registry import SOLVERS, STOCHASTIC
from jssp.decoder import Decoder, decode
from jssp.encoding import random_sequence
from jssp.io import instance_from_dict, load_instance
from jssp.schedule import Schedule
from jssp.validate import check_schedule, is_feasible
from conftest import make_dict


def random_instance(rng, n_jobs, n_machines, max_p=9):
    """Every job visits every machine once in random order, durations 1..max_p."""
    jobs = [[(int(m), int(rng.integers(1, max_p + 1))) for m in rng.permutation(n_machines)]
            for _ in range(n_jobs)]
    return instance_from_dict(make_dict(jobs))


def brute_force_optimum(inst):
    """Optimum over all distinct operation sequences (= all semi-active schedules)."""
    dec = Decoder(inst, "semi-active")
    base = [j for j in range(inst.n_jobs) for _ in range(inst.n_ops)]
    return min(dec.makespan(list(p)) for p in set(itertools.permutations(base)))


# ---------------------------------------------------------------- validator
def reference_violations(inst, start) -> bool:
    """Slow O(N^2) definition of feasibility, written independently of validate.py."""
    end = start + inst.proc
    if (start < 0).any():
        return True
    for j in range(inst.n_jobs):
        for k in range(inst.n_ops - 1):
            if end[j, k] > start[j, k + 1]:
                return True
    ops = [(j, k) for j in range(inst.n_jobs) for k in range(inst.n_ops)]
    for a, b in itertools.combinations(ops, 2):
        if inst.mach[a] == inst.mach[b] and max(start[a], start[b]) < min(end[a], end[b]):
            return True
    return False


def test_validator_agrees_with_pairwise_definition():
    rng = np.random.default_rng(2026)
    n_checked = n_infeasible = 0
    for _ in range(40):
        inst = random_instance(rng, 3, 3)
        good = decode(inst, random_sequence(inst, rng)).start
        for _ in range(25):
            start = good + rng.integers(-3, 4, size=good.shape) * (rng.random(good.shape) < 0.3)
            ref_bad = reference_violations(inst, start)
            assert (not is_feasible(Schedule(inst, start))) == ref_bad
            n_checked += 1
            n_infeasible += ref_bad
    assert n_infeasible > 100 and n_checked - n_infeasible > 50   # both cases really occur


def test_validator_rejects_wrong_shape(tiny2x2):
    assert check_schedule(Schedule(tiny2x2, np.zeros((1, 2), dtype=int)))


# ---------------------------------------------------------------- CSP vs brute force
@pytest.mark.parametrize("trial", range(6))
def test_csp_every_setting_matches_brute_force(trial):
    rng = np.random.default_rng(100 + trial)
    inst = random_instance(rng, *[(3, 3), (2, 4), (4, 2)][trial % 3], max_p=8)
    opt = brute_force_optimum(inst)
    for branching, prop, order, ub in itertools.product(
            ["gt", "all"], ["none", "forward", "full"],
            ["min_slack", "spt", "mwkr", "fifo"], ["none", "spt"]):
        r = csp.solve(inst, {"branching": branching, "propagation": prop,
                             "ordering": order, "initial_ub": ub})
        assert r.status == OPTIMAL and r.makespan == opt, (branching, prop, order, ub)
        assert is_feasible(r.schedule)


def test_csp_horizon_one_below_optimum_is_infeasible():
    rng = np.random.default_rng(7)
    inst = random_instance(rng, 3, 3)
    opt = brute_force_optimum(inst)
    assert csp.solve(inst, {"horizon": opt - 1}).status == "INFEASIBLE"
    r = csp.solve(inst, {"horizon": opt})
    assert r.status == OPTIMAL and r.makespan == opt


# ---------------------------------------------------------------- edge cases
@pytest.mark.parametrize("jobs, expected", [
    ([[(0, 3), (1, 2)]], 5),                          # one job: makespan = its total work
    ([[(0, 5)]], 5),                                  # one job, one operation
    ([[(0, 3)], [(0, 2)], [(0, 4)]], 9),              # one machine: makespan = total work
])
def test_every_solver_handles_degenerate_instances(jobs, expected):
    inst = instance_from_dict(make_dict(jobs))
    for name, solve in SOLVERS.items():
        cfg = {"max_evals": 200} if name in STOCHASTIC else {}
        r = solve(inst, cfg, np.random.default_rng(0) if name in STOCHASTIC else None)
        assert is_feasible(r.schedule) and r.makespan == expected, name
        if name in STOCHASTIC and inst.n_jobs == 1:
            assert r.info["stop_reason"] == "single_job"


def test_job_without_operations_rejected():
    with pytest.raises(ValueError):
        instance_from_dict({"resources": [{"id": 0}], "jobs": [{"id": 0, "operations": []}]})


# ---------------------------------------------------------------- neighbourhoods
@pytest.mark.parametrize("kind", KINDS)
def test_all_moves_are_non_trivial(ft06, rng, kind):
    for seq in ([0, 0, 0, 1, 1, 0], random_sequence(ft06, rng).tolist()):
        for i, j in all_moves(seq, kind):
            assert apply_move(seq, kind, i, j) != seq


def test_random_move_falls_back_when_moves_are_rare():
    # two long blocks: only ONE adjacent swap changes the sequence, so rejection
    # sampling usually fails 1000 times; the fallback must still find it
    seq = [0] * 3000 + [1] * 3000
    for s in range(3):
        assert random_move(seq, "adjacent_swap", np.random.default_rng(s)) == (2999, 3000)


# ---------------------------------------------------------------- local search
def test_best_improvement_cut_by_budget_is_not_called_local_optimum(ft06):
    # the first full insert neighbourhood of ft06 has > 1000 moves; budget 50 ends inside it
    r = local_search.solve(ft06, {"strategy": "best", "neighborhood": "insert",
                                  "max_evals": 50}, np.random.default_rng(0))
    assert r.n_evals == 50 and r.info["stop_reason"] == "max_evals"


# ---------------------------------------------------------------- SA start temperature
def test_sa_auto_t0_finds_worse_moves_on_plateau():
    # ft10, SPT start, adjacent swaps: every adjacent neighbour of the start has the
    # same makespan (plateau).  The old calibration found 0 worse moves and fell
    # back to T0 = 1.44; the random walk must find real worsening steps.
    inst = load_instance("ft10")
    r = sa.solve(inst, {"neighborhood": "adjacent_swap", "max_evals": 50000},
                 np.random.default_rng(1))
    assert r.info["t0_worse_found"] >= 10                # old version: 0
    assert r.info["T0"] > 5
    assert r.n_evals == 50000                          # walk is part of the budget
    assert r.history[0]["evals"] == 1 + r.info["t0_walk_steps"]


def test_sa_auto_t0_walk_capped_by_budget(ft06):
    r = sa.solve(ft06, {"neighborhood": "adjacent_swap", "max_evals": 300},
                 np.random.default_rng(0))
    assert r.info["t0_walk_steps"] <= 30 and r.n_evals == 300


def test_sa_fixed_t0_skips_calibration(ft06):
    r = sa.solve(ft06, {"t0": 10, "max_evals": 500}, np.random.default_rng(0))
    assert r.info["T0"] == 10 and r.info["t0_walk_steps"] is None


@pytest.mark.parametrize("bad", [{"t0_accept": 1.0}, {"t0_accept": 0}, {"t0": 0}, {"t0": -5}])
def test_sa_bad_temperature_settings_rejected(ft06, bad):
    with pytest.raises(ValueError):
        sa.solve(ft06, bad, np.random.default_rng(0))
