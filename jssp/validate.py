"""Hard-constraint checker.  Used in every test and after every algorithm run.

Checks the three hard constraints from the assignment:
  1. all jobs/operations are scheduled (start time defined, >= 0),
  2. no machine processes more than one operation at a time,
  3. the order of operations within each job is respected.

"Exactly once" holds by construction: the schedule stores exactly one start
time per operation (array of shape n_jobs x n_ops), so the shape check below
is the completeness check.  The checker does not use the decoder or any
solver code, so it is an independent test of what the algorithms return.

Touching intervals ([0,3) then [3,5)) are allowed.  Zero-duration
operations are treated conservatively: one that starts strictly inside
another operation on the same machine counts as an overlap (no algorithm
here ever produces this; it only matters for orb07, which has one such
operation).
"""
from __future__ import annotations

import numpy as np

from .schedule import Schedule


def check_schedule(sched: Schedule) -> list[str]:
    """Return a list of human-readable violations (empty list = feasible)."""
    inst = sched.instance
    errors: list[str] = []
    start = np.asarray(sched.start)

    # 1. completeness
    if start.shape != inst.proc.shape:
        return [f"start array has shape {start.shape}, expected {inst.proc.shape}"]
    if np.any(start < 0):
        errors.append("some operations have negative / undefined start times")
    end = start + inst.proc

    # 3. job precedence (vectorised): end of op k <= start of op k+1
    bad = np.argwhere(end[:, :-1] > start[:, 1:])
    for j, k in bad:
        errors.append(f"precedence violated: job {j} op {k} ends {end[j, k]} "
                      f"> op {k + 1} starts {start[j, k + 1]}")

    # 2. machine capacity: sort operations of each machine by start time and
    #    compare each end with the next start.
    for m in range(inst.n_machines):
        js, ks = np.nonzero(inst.mach == m)
        s, e = start[js, ks], end[js, ks]
        order = np.lexsort((e, s))
        s, e, js, ks = s[order], e[order], js[order], ks[order]
        overlap = np.nonzero(e[:-1] > s[1:])[0]
        for i in overlap:
            errors.append(f"machine {m} overlap: job {js[i]} op {ks[i]} [{s[i]},{e[i]}) "
                          f"and job {js[i + 1]} op {ks[i + 1]} [{s[i + 1]},{e[i + 1]})")
    return errors


def is_feasible(sched: Schedule) -> bool:
    return not check_schedule(sched)


def assert_feasible(sched: Schedule) -> None:
    """Raise AssertionError with the first few violations if infeasible."""
    errs = check_schedule(sched)
    if errs:
        raise AssertionError("infeasible schedule:\n  " + "\n  ".join(errs[:10]))
