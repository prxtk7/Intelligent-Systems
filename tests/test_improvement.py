"""Parts 3-5: neighbourhoods, local search, simulated annealing, genetic algorithm."""
import numpy as np
import pytest

from jssp.algorithms import ga, local_search, sa
from jssp.algorithms.dispatching import dispatch
from jssp.algorithms.ga_operators import diversity, mutate, pox, ppx, roulette, tournament
from jssp.algorithms.neighborhoods import KINDS, all_moves, apply_move, random_neighbor
from jssp.encoding import is_valid_sequence, random_sequence
from jssp.io import load_instance
from jssp.validate import is_feasible


# ---------------------------------------------------------------- neighbourhoods
def test_moves_by_hand():
    s = [0, 1, 2, 0]
    assert apply_move(s, "swap", 0, 2) == [2, 1, 0, 0]
    assert apply_move(s, "adjacent_swap", 1, 2) == [0, 2, 1, 0]
    assert apply_move(s, "insert", 0, 2) == [1, 2, 0, 0]       # remove pos 0, insert at 2
    assert apply_move(s, "insert", 3, 0) == [0, 0, 1, 2]
    assert s == [0, 1, 2, 0]                                    # original untouched


@pytest.mark.parametrize("kind", KINDS)
def test_neighbours_valid_and_different(ft06, rng, kind):
    seq = random_sequence(ft06, rng).tolist()
    for _ in range(300):
        nb = random_neighbor(seq, kind, rng)
        assert nb != seq
        assert is_valid_sequence(ft06, np.array(nb))


def test_adjacent_neighbourhood_size():
    s = [0, 0, 1, 1, 0, 1]
    assert list(all_moves(s, "adjacent_swap")) == [(1, 2), (3, 4), (4, 5)]


# ---------------------------------------------------------------- local search
@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("strategy", ["first", "best"])
def test_local_search_never_worse_than_start(ft06, kind, strategy):
    cfg = {"neighborhood": kind, "strategy": strategy, "max_evals": 3000, "initial": "fifo"}
    r = local_search.solve(ft06, cfg, np.random.default_rng(0))
    assert is_feasible(r.schedule)
    assert r.makespan <= r.info["initial_makespan"] <= dispatch(ft06, "fifo")[0].makespan
    assert r.makespan >= 55
    assert r.n_evals <= 3000
    best = [h["best"] for h in r.history]
    assert best == sorted(best, reverse=True)                   # best-so-far is monotone


def test_local_search_strict_never_accepts_worse(ft06):
    r = local_search.solve(ft06, {"max_evals": 2000}, np.random.default_rng(1))
    cur = [h["current"] for h in r.history]
    assert cur == sorted(cur, reverse=True)


def test_local_search_stops_on_no_improvement(ft06):
    r = local_search.solve(ft06, {"max_evals": 10**6, "max_no_improve": 300},
                           np.random.default_rng(0))
    assert r.info["stop_reason"] == "max_no_improve" and r.n_evals < 10**6


def test_best_improvement_reaches_local_optimum(tiny2x2):
    r = local_search.solve(tiny2x2, {"strategy": "best", "neighborhood": "swap",
                                     "initial": "spt"}, np.random.default_rng(0))
    assert r.makespan == 5 and r.info["stop_reason"] == "local_optimum"


def test_local_search_reproducible(ft06):
    a = local_search.solve(ft06, {"initial": "random"}, np.random.default_rng(7))
    b = local_search.solve(ft06, {"initial": "random"}, np.random.default_rng(7))
    assert a.makespan == b.makespan and a.history == b.history


# ---------------------------------------------------------------- simulated annealing
def test_sa_finds_ft06_optimum_and_is_feasible(ft06):
    r = sa.solve(ft06, {"max_evals": 20000}, np.random.default_rng(0))
    assert is_feasible(r.schedule) and r.makespan == 55
    assert r.n_evals == 20000


def test_sa_reproducible_and_seed_dependent():
    inst = load_instance("la16")
    a = sa.solve(inst, {"max_evals": 3000}, np.random.default_rng(3))
    b = sa.solve(inst, {"max_evals": 3000}, np.random.default_rng(3))
    c = sa.solve(inst, {"max_evals": 3000}, np.random.default_rng(4))
    assert a.history == b.history
    assert a.history != c.history


def test_sa_temperature_decreases_and_best_monotone(ft06):
    r = sa.solve(ft06, {"max_evals": 5000, "alpha": 0.9, "steps_per_temp": 100},
                 np.random.default_rng(0))
    temps = [h["temperature"] for h in r.history]
    assert temps == sorted(temps, reverse=True)
    best = [h["best"] for h in r.history]
    assert best == sorted(best, reverse=True)
    assert all(h["best"] <= h["current"] for h in r.history)


def test_sa_zero_temperature_behaves_like_hill_climbing(ft06):
    # with a tiny fixed temperature worse moves are (practically) never accepted
    r = sa.solve(ft06, {"t0": 1e-9, "max_evals": 2000}, np.random.default_rng(0))
    assert r.info["worse_accepted"] == 0


def test_sa_bad_alpha_rejected(ft06):
    with pytest.raises(ValueError):
        sa.solve(ft06, {"alpha": 1.5})


# ---------------------------------------------------------------- GA operators
@pytest.mark.parametrize("op", [pox, ppx])
def test_crossover_children_valid(ft06, rng, op):
    for _ in range(200):
        p1, p2 = random_sequence(ft06, rng), random_sequence(ft06, rng)
        child = op(p1, p2, ft06.n_jobs, rng)
        assert is_valid_sequence(ft06, child)


def test_crossover_identical_parents_give_same_child(ft06, rng):
    p = random_sequence(ft06, rng)
    assert np.array_equal(pox(p, p, ft06.n_jobs, rng), p)
    assert np.array_equal(ppx(p, p, ft06.n_jobs, rng), p)


def test_pox_keeps_j1_positions_by_hand():
    p1 = np.array([0, 1, 2, 0, 1, 2])
    p2 = np.array([2, 2, 1, 1, 0, 0])

    class FixedRng:                      # forces J1 = {0}
        def permutation(self, n):
            return np.array([0, 1, 2])

        def integers(self, lo, hi=None):
            return 1

    child = pox(p1, p2, 3, FixedRng())
    # job 0 stays at positions 0 and 3; the rest is filled with 2,2,1,1 (order of p2)
    assert child.tolist() == [0, 2, 2, 0, 1, 1]


def test_ppx_by_hand():
    p1 = np.array([0, 0, 1, 1])
    p2 = np.array([1, 0, 1, 0])

    class FixedRng:
        def integers(self, n, size=None):
            return np.array([1, 0, 0, 1])   # take from p2, p1, p1, p2

    # p2 -> 1 (p1 left: 0 0 1), p1 -> 0 (p2 left: 1 0), p1 -> 0 (p2 left: 1), p2 -> 1
    assert ppx(p1, p2, 2, FixedRng()).tolist() == [1, 0, 0, 1]


@pytest.mark.parametrize("kind", ["swap", "insert"])
def test_mutation_valid(ft06, rng, kind):
    for _ in range(100):
        ind = random_sequence(ft06, rng)
        m = mutate(ind, kind, rng)
        assert is_valid_sequence(ft06, m) and not np.array_equal(m, ind)


def test_selection_prefers_better():
    rng = np.random.default_rng(0)
    fit = np.array([100, 50, 200, 150])
    t = tournament(fit, 4000, 3, rng)
    r = roulette(fit, 4000, rng)
    for sel in (t, r):
        counts = np.bincount(sel, minlength=4)
        assert counts[1] == counts.max() and counts[2] == counts.min()
    assert np.all(tournament(fit, 10, 4, rng) >= 0)


def test_diversity_measures():
    pop = np.array([[0, 1], [0, 1], [1, 0]])
    d = diversity(pop, np.array([5, 5, 7]))
    assert d["unique_individuals"] == 2 and d["unique_fitness"] == 2
    assert abs(d["mean_hamming"] - 1 / 3) < 1e-3


# ---------------------------------------------------------------- GA
@pytest.mark.parametrize("cx", ["pox", "ppx"])
@pytest.mark.parametrize("sel", ["tournament", "roulette"])
def test_ga_feasible_and_budget(ft06, cx, sel):
    r = ga.solve(ft06, {"crossover": cx, "selection": sel, "max_evals": 3000, "pop_size": 30},
                 np.random.default_rng(0))
    assert is_feasible(r.schedule)
    assert 55 <= r.makespan <= dispatch(ft06, "fifo")[0].makespan   # elitism + FIFO seed
    assert r.n_evals <= 3000
    best = [h["best"] for h in r.history]
    assert best == sorted(best, reverse=True)
    assert all(h["unique_individuals"] <= 30 for h in r.history)


def test_ga_population_size_constant(ft06):
    r = ga.solve(ft06, {"max_evals": 2000, "pop_size": 40}, np.random.default_rng(1))
    # every generation re-evaluates pop_size - elite_size children
    evals = [h["evals"] for h in r.history]
    assert all(b - a == 38 for a, b in zip(evals, evals[1:]))


def test_ga_finds_ft06_optimum(ft06):
    r = ga.solve(ft06, {"max_evals": 20000}, np.random.default_rng(0))
    assert r.makespan == 55 and is_feasible(r.schedule)


def test_ga_reproducible(ft06):
    a = ga.solve(ft06, {"max_evals": 2000}, np.random.default_rng(5))
    b = ga.solve(ft06, {"max_evals": 2000}, np.random.default_rng(5))
    assert a.history == b.history


def test_ga_bad_config(ft06):
    with pytest.raises(ValueError):
        ga.solve(ft06, {"crossover": "nope"})
    with pytest.raises(ValueError):
        ga.solve(ft06, {"elite_size": 50, "pop_size": 50})
