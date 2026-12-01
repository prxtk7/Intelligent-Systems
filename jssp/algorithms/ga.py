"""Part 5: Genetic Algorithm (lecture VL06, slides 11-13).

    initialise population P (random sequences + optionally FIFO/SPT seeds)
    evaluate fitness (= makespan of the decoded schedule, minimised)
    repeat until the evaluation budget / generation limit is reached:
        E := the `elite_size` best individuals of P          (elitism)
        children := []
        while |E| + |children| < pop_size:
            pick parents p1, p2                    (tournament or roulette)
            with prob. p_crossover: c1 = X(p1,p2), c2 = X(p2,p1)   (POX / PPX)
            else:                   c1, c2 = copies of p1, p2
            with prob. p_mutation:  mutate each child             (swap / insert)
        P := E + children                           (generational replacement)
        record best / mean / diversity of P

Representation: operation-based sequence (encoding.py).  Every individual -
including every child of crossover and mutation - is a valid sequence, and
the decoder turns it into a feasible schedule.  There is no repair step.

All components are chosen by name in the config, so operators can be
compared in experiments without code changes.
"""
from __future__ import annotations

import time

import numpy as np

from ..decoder import Decoder
from ..encoding import random_sequence
from ..model import Instance
from .base import Result
from .common import single_job_result
from .dispatching import dispatch
from .ga_operators import CROSSOVERS, MUTATIONS, diversity, mutate, roulette, tournament

DEFAULTS = {
    "pop_size": 50,
    "max_evals": 20000,          # budget of fitness evaluations; only whole generations
                                 # are run, so up to (pop_size - elite_size - 1) evals may stay unused
    "max_generations": None,     # optional extra limit
    "selection": "tournament",   # "tournament" or "roulette"
    "tournament_k": 3,
    "crossover": "pox",          # "pox" or "ppx"
    "p_crossover": 0.9,
    "mutation": "insert",        # "swap" or "insert"
    "p_mutation": 0.3,
    "elite_size": 2,             # 0 = no elitism
    "seed_heuristics": True,     # put the FIFO and SPT sequences into the initial population
    "decoder": "insertion",
}


def solve(inst: Instance, cfg: dict | None = None, rng: np.random.Generator | None = None) -> Result:
    cfg = {**DEFAULTS, **(cfg or {})}
    if cfg["crossover"] not in CROSSOVERS or cfg["mutation"] not in MUTATIONS:
        raise ValueError(f"crossover in {list(CROSSOVERS)}, mutation in {MUTATIONS}")
    if cfg["selection"] not in ("tournament", "roulette"):
        raise ValueError("selection must be tournament or roulette")
    if not 0 <= cfg["elite_size"] < cfg["pop_size"]:
        raise ValueError("elite_size must be in [0, pop_size)")
    rng = rng if rng is not None else np.random.default_rng()
    t0 = time.perf_counter()
    dec = Decoder(inst, cfg["decoder"])
    n_pop, n_jobs = cfg["pop_size"], inst.n_jobs
    crossover = CROSSOVERS[cfg["crossover"]]
    if n_jobs < 2:   # one job -> only one possible sequence, nothing to evolve
        return single_job_result("GA", dec, [0] * inst.total_ops, t0, cfg)

    # ---- initial population
    pop = np.array([random_sequence(inst, rng) for _ in range(n_pop)])
    if cfg["seed_heuristics"]:
        for i, rule in enumerate(("fifo", "spt")[: n_pop]):
            pop[i] = dispatch(inst, rule)[1]
    fit = np.array([dec.makespan(ind) for ind in pop])
    best_i = int(np.argmin(fit))
    best, best_f = pop[best_i].copy(), int(fit[best_i])

    history = []

    def log(gen):
        history.append({"generation": gen, "evals": dec.n_evals, "best": best_f,
                        "gen_best": int(fit.min()), "mean": round(float(fit.mean()), 2),
                        "worst": int(fit.max()), **diversity(pop, fit)})

    log(0)
    gen = 0
    while dec.n_evals < cfg["max_evals"]:
        if cfg["max_generations"] is not None and gen >= cfg["max_generations"]:
            break
        elite_idx = np.argsort(fit, kind="stable")[: cfg["elite_size"]]
        n_children = n_pop - len(elite_idx)
        if dec.n_evals + n_children > cfg["max_evals"]:
            break        # only complete generations: population size stays constant
        gen += 1
        n_pairs = (n_children + 1) // 2
        if cfg["selection"] == "tournament":
            parents = tournament(fit, 2 * n_pairs, cfg["tournament_k"], rng)
        else:
            parents = roulette(fit, 2 * n_pairs, rng)
        children = []
        for a, b in parents.reshape(-1, 2):
            p1, p2 = pop[a], pop[b]
            if rng.random() < cfg["p_crossover"]:
                c1, c2 = crossover(p1, p2, n_jobs, rng), crossover(p2, p1, n_jobs, rng)
            else:
                c1, c2 = p1.copy(), p2.copy()
            for c in (c1, c2):
                if rng.random() < cfg["p_mutation"]:
                    c = mutate(c, cfg["mutation"], rng)
                children.append(c)
        children = np.array(children[:n_children])
        child_fit = np.array([dec.makespan(c) for c in children])
        pop = np.vstack([pop[elite_idx], children])
        fit = np.concatenate([fit[elite_idx], child_fit])
        i = int(np.argmin(fit))
        if fit[i] < best_f:
            best, best_f = pop[i].copy(), int(fit[i])
        log(gen)

    return Result(algorithm="GA", schedule=dec.decode(best), runtime_s=time.perf_counter() - t0,
                  n_evals=dec.n_evals, history=history,
                  info={"generations": gen, "initial_best": history[0]["best"],
                        "sequence": best.tolist(), "config": dict(cfg)})
