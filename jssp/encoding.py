"""Operation-based encoding ("permutation with repetition").

A solution is a sequence of job ids in which every job id appears exactly
n_ops times, e.g. for 3 jobs x 3 operations:

    [2, 0, 0, 1, 2, 1, 0, 2, 1]

The i-th occurrence of job j stands for operation (j, i).  This is the
"sequence of operations (steps)" representation from lecture VL06 (slide 52).

Why this encoding?  *Every* such sequence respects job precedence by
construction, so the decoder always produces a feasible schedule.  Local
search moves, SA moves, GA crossover and mutation therefore never need a
repair step - they only have to keep the job-id counts unchanged.
"""
from __future__ import annotations

import numpy as np

from .model import Instance


def sorted_sequence(inst: Instance) -> np.ndarray:
    """[0,0,..,1,1,..] - schedule job by job (order-based strategy)."""
    return np.repeat(np.arange(inst.n_jobs), inst.n_ops)


def random_sequence(inst: Instance, rng: np.random.Generator) -> np.ndarray:
    """Uniformly random valid sequence."""
    seq = sorted_sequence(inst)
    rng.shuffle(seq)
    return seq


def is_valid_sequence(inst: Instance, seq: np.ndarray) -> bool:
    """True iff every job id appears exactly n_ops times."""
    seq = np.asarray(seq)
    if seq.shape != (inst.total_ops,):
        return False
    if seq.min() < 0 or seq.max() >= inst.n_jobs:
        return False
    return bool(np.all(np.bincount(seq, minlength=inst.n_jobs) == inst.n_ops))
