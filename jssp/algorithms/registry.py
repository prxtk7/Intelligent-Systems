"""Name -> solver function.  The only place that lists all algorithms.

Adding an algorithm = write solve(instance, cfg, rng) -> Result and add one
line here; the CLI and the experiment runner pick it up automatically.
"""
from __future__ import annotations

from . import csp, ga, local_search, sa
from .dispatching import solve_fifo, solve_spt

SOLVERS = {
    "fifo": solve_fifo,
    "spt": solve_spt,
    "csp": csp.solve,
    "ls": local_search.solve,
    "sa": sa.solve,
    "ga": ga.solve,
}

# Algorithms that use random numbers (need 10 seeded runs in experiments).
STOCHASTIC = {"ls", "sa", "ga"}

# Default parameters of each algorithm (for documentation / --help).
DEFAULTS = {"csp": csp.DEFAULTS, "ls": local_search.DEFAULTS, "sa": sa.DEFAULTS, "ga": ga.DEFAULTS}


def get_solver(name: str):
    try:
        return SOLVERS[name.lower()]
    except KeyError:
        raise ValueError(f"unknown algorithm '{name}', available: {sorted(SOLVERS)}") from None
