"""Part 1: constructive heuristics (priority / dispatching rules).

How a rule builds a schedule (Giffler & Thompson style list scheduling):

  repeat until every operation is scheduled:
    1. candidates   = the next unscheduled operation of every job
                      (so job precedence is respected automatically)
    2. for each candidate: earliest start  est = max(job free, machine free)
                           earliest finish ect = est + duration
    3. m*           = machine of the candidate with the smallest ect
    4. conflict set = candidates on m* that could start before that ect
                      (they compete for machine m*)
    5. the PRIORITY RULE picks one operation from the conflict set;
       it is scheduled at its est.

Rules:
  FIFO - First In, First Out: the operation that has been waiting longest at
         the machine, i.e. whose job became ready first (smallest release time
         of the operation = end of its job predecessor).  Ties -> lower job id.
  SPT  - Shortest Processing Time: the operation with the smallest duration.
         Ties -> FIFO order.

Why the conflict-set step?  Without it, a rule such as SPT would pick a short
operation even if it could only start much later, leaving the machine idle;
restricting the choice to operations that really compete for the machine
gives active schedules (a standard result, Giffler & Thompson 1960).

EDD is not implemented: the benchmark files contain no due dates
(see docs/decisions.md).

Every placed operation is appended at the end of its machine, so the order
in which operations are dispatched is also an operation-based sequence that
the decoder turns into exactly the same schedule.  This sequence is returned
so later algorithms (local search, SA, GA) can start from it.

Complexity: O(N * n_jobs) with N = total number of operations.
"""
from __future__ import annotations

import time

import numpy as np

from ..model import Instance
from ..schedule import Schedule
from .base import Result

# Each rule maps a candidate (job, duration, release_time) to a sort key;
# the candidate with the SMALLEST key wins.
RULES = {
    "fifo": lambda j, p, rel: (rel, j),
    "spt": lambda j, p, rel: (p, rel, j),
}


def dispatch(inst: Instance, rule: str) -> tuple[Schedule, np.ndarray]:
    """Build a schedule with the given priority rule.

    Returns (schedule, operation sequence in dispatch order).
    """
    key = RULES[rule]
    proc, mach = inst.proc.tolist(), inst.mach.tolist()
    n_jobs, n_ops = inst.n_jobs, inst.n_ops
    next_op = [0] * n_jobs
    job_free = [0] * n_jobs                 # = release time of the job's next operation
    mach_free = inst.machine_available_from.tolist()
    start = np.zeros((n_jobs, n_ops), dtype=int)
    sequence = []

    for _ in range(inst.total_ops):
        # steps 1-3: earliest finishing candidate defines machine m*
        best_ect, m_star = None, None
        for j in range(n_jobs):
            k = next_op[j]
            if k == n_ops:
                continue
            m = mach[j][k]
            ect = max(job_free[j], mach_free[m]) + proc[j][k]
            if best_ect is None or ect < best_ect:
                best_ect, m_star = ect, m
        # step 4: conflict set on m*
        conflict = []
        for j in range(n_jobs):
            k = next_op[j]
            if k == n_ops or mach[j][k] != m_star:
                continue
            est = max(job_free[j], mach_free[m_star])
            if est < best_ect or (est == best_ect and proc[j][k] == 0):
                conflict.append(j)
        # step 5: priority rule
        j = min(conflict, key=lambda jj: key(jj, proc[jj][next_op[jj]], job_free[jj]))
        k = next_op[j]
        s = max(job_free[j], mach_free[m_star])
        start[j, k] = s
        job_free[j] = mach_free[m_star] = s + proc[j][k]
        next_op[j] = k + 1
        sequence.append(j)

    return Schedule(inst, start), np.array(sequence, dtype=int)


def make_solver(rule: str):
    """Wrap a rule into the common solve(instance, cfg, rng) interface."""

    def solve(inst: Instance, cfg: dict | None = None, rng=None) -> Result:
        t0 = time.perf_counter()
        sched, seq = dispatch(inst, rule)
        return Result(algorithm=rule.upper(), schedule=sched,
                      runtime_s=time.perf_counter() - t0, n_evals=1,
                      info={"sequence": seq})

    solve.__doc__ = f"{rule.upper()} dispatching rule (deterministic)."
    return solve


solve_fifo = make_solver("fifo")
solve_spt = make_solver("spt")
