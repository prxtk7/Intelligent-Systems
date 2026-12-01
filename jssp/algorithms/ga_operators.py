"""Genetic operators for the operation-based encoding.

Individuals are numpy int arrays (permutations with repetition, see
encoding.py).  Every operator below keeps the number of occurrences of each
job id unchanged, so every child is a valid sequence and decodes to a
feasible schedule - no repair step exists or is needed.

Selection
  tournament(fitness, k)  - pick k random individuals, the best one wins.
                            Larger k = higher selection pressure.
  roulette(fitness)       - fitness-proportional.  Makespan is minimised, so
                            the weight is (worst - f + 1) ("windowing"); with
                            raw 1/f all weights would be nearly equal because
                            makespans of one population differ by only a few %.

Crossover (both are standard for this encoding)
  POX - Precedence Preserving Order-based crossover (Lee et al. 1998):
        split the jobs randomly into two sets J1, J2.  The child keeps the
        genes of J1 at the SAME positions as in parent 1; the free positions
        are filled with the genes of J2 in the ORDER they appear in parent 2.
  PPX - Precedence Preservative crossover (Bierwirth et al. 1996):
        a random 0/1 vector decides for every child position which parent
        donates; the child takes the left-most gene of that parent that has
        not been used yet and the same gene (same job, same occurrence) is
        deleted from the other parent.

Mutation (lecture VL06, slide 32)
  swap   - exchange two random positions.
  insert - move one random gene to another random position.
"""
from __future__ import annotations

import numpy as np

from .neighborhoods import random_neighbor


# ---------------------------------------------------------------- selection
def tournament(fitness: np.ndarray, n: int, k: int, rng: np.random.Generator) -> np.ndarray:
    """Indices of n selected parents (vectorised: n tournaments at once)."""
    contestants = rng.integers(len(fitness), size=(n, k))
    winners = np.argmin(fitness[contestants], axis=1)
    return contestants[np.arange(n), winners]


def roulette(fitness: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    weights = fitness.max() - fitness + 1.0
    return rng.choice(len(fitness), size=n, p=weights / weights.sum())


# ---------------------------------------------------------------- crossover
def pox(p1: np.ndarray, p2: np.ndarray, n_jobs: int, rng: np.random.Generator) -> np.ndarray:
    jobs = rng.permutation(n_jobs)
    j1 = jobs[: int(rng.integers(1, n_jobs))]          # non-empty proper subset
    keep = np.isin(p1, j1)
    child = p1.copy()
    child[~keep] = p2[~np.isin(p2, j1)]
    return child


def _occurrence(seq: np.ndarray, n_jobs: int) -> np.ndarray:
    """occ[i] = how many times seq[i] occurred before position i."""
    occ = np.empty(len(seq), dtype=int)
    count = [0] * n_jobs
    for i, j in enumerate(seq.tolist()):
        occ[i] = count[j]
        count[j] += 1
    return occ


def ppx(p1: np.ndarray, p2: np.ndarray, n_jobs: int, rng: np.random.Generator) -> np.ndarray:
    parents = (p1.tolist(), p2.tolist())
    occs = (_occurrence(p1, n_jobs).tolist(), _occurrence(p2, n_jobs).tolist())
    choice = rng.integers(2, size=len(p1)).tolist()
    taken = [0] * n_jobs      # genes of job j already in the child
    ptr = [0, 0]
    child = []
    for c in choice:
        par, occ = parents[c], occs[c]
        i = ptr[c]
        while occ[i] < taken[par[i]]:   # this gene was already used via the other parent
            i += 1
        j = par[i]
        child.append(j)
        taken[j] += 1
        ptr[c] = i + 1
    return np.array(child, dtype=p1.dtype)


CROSSOVERS = {"pox": pox, "ppx": ppx}


# ---------------------------------------------------------------- mutation
def mutate(ind: np.ndarray, kind: str, rng: np.random.Generator) -> np.ndarray:
    """kind: "swap" or "insert" (reuses the local-search neighbourhood moves)."""
    return np.array(random_neighbor(ind.tolist(), kind, rng), dtype=ind.dtype)


MUTATIONS = ("swap", "insert")


# ---------------------------------------------------------------- diversity
def diversity(pop: np.ndarray, fitness: np.ndarray) -> dict:
    """Population diversity measures (vectorised).

    fitness_std / fitness_var : spread of makespans
    unique_individuals        : number of distinct genotypes (sequences)
    unique_fitness            : number of distinct makespan values
    mean_hamming              : mean fraction of positions in which an
                                individual differs from the current best one
    """
    best = pop[np.argmin(fitness)]
    return {
        "fitness_std": round(float(fitness.std()), 3),
        "fitness_var": round(float(fitness.var()), 3),
        "unique_individuals": int(len(np.unique(pop, axis=0))),
        "unique_fitness": int(len(np.unique(fitness))),
        "mean_hamming": round(float((pop != best).mean()), 4),
    }
