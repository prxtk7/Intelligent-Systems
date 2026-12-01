"""Common solver interface ("plug-and-play").

Every algorithm is a plain function

    solve(instance, cfg: dict, rng: numpy.random.Generator) -> Result

and is registered by name in algorithms/registry.py.  The experiment runner
only knows this interface, so new algorithms can be added without touching
the runner, the validator or the plotting code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..schedule import Schedule

# Status values.  Only the CSP solver can report OPTIMAL (it is the only exact
# method); heuristics and metaheuristics always report FEASIBLE.
FEASIBLE = "FEASIBLE"          # a valid schedule was found, optimality unknown
OPTIMAL = "OPTIMAL"            # valid schedule AND search proved no better one exists
NO_SOLUTION = "NO_SOLUTION"    # search stopped (limit) before any schedule was found
INFEASIBLE = "INFEASIBLE"      # search proved that no schedule satisfies the constraints


@dataclass
class Result:
    """What every solver returns.

    history: list of dicts, one per logged iteration/generation, e.g.
             {"iter": 10, "evals": 11, "current": 61, "best": 58}
             (the GA adds diversity columns).
    """

    algorithm: str
    schedule: Optional[Schedule]
    status: str = FEASIBLE
    runtime_s: float = 0.0
    n_evals: int = 0
    seed: Optional[int] = None
    history: list = field(default_factory=list)
    info: dict = field(default_factory=dict)   # algorithm-specific extras

    @property
    def makespan(self) -> Optional[int]:
        return None if self.schedule is None else self.schedule.makespan
