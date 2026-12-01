"""Small helpers shared by the improvement algorithms (LS, SA, GA)."""
from __future__ import annotations

import time

import numpy as np

from ..decoder import Decoder
from ..encoding import random_sequence
from ..model import Instance
from .base import Result
from .dispatching import dispatch


def initial_sequence(inst: Instance, how: str, rng: np.random.Generator) -> list:
    """Start solution: "fifo", "spt" (constructive heuristics from Part 1) or "random"."""
    if how in ("fifo", "spt"):
        return dispatch(inst, how)[1].tolist()
    if how == "random":
        return random_sequence(inst, rng).tolist()
    raise ValueError(f"unknown initial solution '{how}' (use fifo, spt or random)")


def single_job_result(algorithm: str, dec: Decoder, seq: list, t_start: float,
                      cfg: dict) -> Result:
    """Result for an instance with only ONE job.

    Why this exists: with one job the operation sequence is [0, 0, ..., 0],
    the only sequence there is.  No move, mutation or crossover can change it
    (the move generators would search forever for a non-trivial move), so the
    improvement methods simply decode it and stop.
    """
    f = dec.makespan(seq)
    return Result(algorithm=algorithm, schedule=dec.decode(seq),
                  runtime_s=time.perf_counter() - t_start, n_evals=dec.n_evals,
                  history=[{"evals": dec.n_evals, "current": f, "best": f}],
                  info={"stop_reason": "single_job", "initial_makespan": f,
                        "sequence": list(seq), "config": dict(cfg)})
