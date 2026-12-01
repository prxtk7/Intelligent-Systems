"""Decoder: operation sequence -> feasible Schedule.

We walk through the sequence; for job id j we take the next unscheduled
operation k of job j (so job precedence always holds) and give it a start
time on its machine.  Two placement modes are available:

  "semi-active" (append): start = max(job ready, end of LAST op on the machine)
        Each operation is appended behind everything already on its machine.

  "insertion" (gap filling, default): the operation is placed in the EARLIEST
        idle gap of its machine that starts at or after the job's ready time
        and is long enough; if there is no such gap it is appended.
        This is how the lecture decodes sequences (VL06, slides 54-57: the
        sequence (1,1,1,2,2,2,3,3,3) gives makespan 17 and (3,3,3,1,2,1,2,1,2)
        gives 14 only with gap filling).

Both modes are always feasible:
  * job precedence: op k+1 of a job is decoded after op k and starts no
    earlier than op k ends;
  * machine capacity: an op is only placed into a time window in which its
    machine is idle (a gap that is long enough, or after the last op).
Gap filling never gives a later start than appending (it only uses idle time),
so its makespan is always <= the semi-active makespan of the same sequence.

Complexity: semi-active O(N); insertion O(N * n_jobs) in the worst case
(scan of the machine's interval list), N = total number of operations.
One call = one "objective function evaluation" (counted in n_evals).
Written with plain Python lists, which is faster than element-wise numpy
access for this inherently sequential loop.
"""
from __future__ import annotations

import numpy as np

from .model import Instance
from .schedule import Schedule

MODES = ("insertion", "semi-active")


class Decoder:
    """Caches the instance data as Python lists to make decoding fast."""

    def __init__(self, inst: Instance, mode: str = "insertion"):
        if mode not in MODES:
            raise ValueError(f"unknown decoder mode '{mode}', use one of {MODES}")
        self.inst = inst
        self.mode = mode
        self._proc = inst.proc.tolist()
        self._mach = inst.mach.tolist()
        self.n_evals = 0  # counts objective-function evaluations

    def _starts(self, seq) -> tuple[list, list]:
        """Core loop. Returns (list of (j, k, start), job completion times)."""
        proc, mach = self._proc, self._mach
        inst = self.inst
        next_op = [0] * inst.n_jobs
        job_free = [0] * inst.n_jobs
        placed = []
        if self.mode == "semi-active":
            mach_free = inst.machine_available_from.tolist()
            for j in (seq.tolist() if isinstance(seq, np.ndarray) else seq):
                k = next_op[j]
                m = mach[j][k]
                s = job_free[j] if job_free[j] > mach_free[m] else mach_free[m]
                e = s + proc[j][k]
                job_free[j] = mach_free[m] = e
                next_op[j] = k + 1
                placed.append((j, k, s))
        else:
            # busy[m] = sorted list of [start, end] intervals on machine m
            busy = [[] for _ in range(inst.n_machines)]
            avail = inst.machine_available_from.tolist()
            for j in (seq.tolist() if isinstance(seq, np.ndarray) else seq):
                k = next_op[j]
                m = mach[j][k]
                p = proc[j][k]
                t = job_free[j] if job_free[j] > avail[m] else avail[m]
                intervals = busy[m]
                pos = len(intervals)
                for i, (bs, be) in enumerate(intervals):
                    if t + p <= bs:          # fits into the gap before interval i
                        pos = i
                        break
                    if be > t:
                        t = be
                intervals.insert(pos, (t, t + p))
                job_free[j] = t + p
                next_op[j] = k + 1
                placed.append((j, k, t))
        return placed, job_free

    def makespan(self, seq) -> int:
        """Makespan of the decoded schedule (fast path, no Schedule object)."""
        self.n_evals += 1
        return max(self._starts(seq)[1])

    def decode(self, seq) -> Schedule:
        """Full decoding into a Schedule object."""
        placed, _ = self._starts(seq)
        start = np.zeros((self.inst.n_jobs, self.inst.n_ops), dtype=int)
        for j, k, s in placed:
            start[j, k] = s
        return Schedule(self.inst, start)


def decode(inst: Instance, seq, mode: str = "insertion") -> Schedule:
    """Convenience wrapper: decode one sequence."""
    return Decoder(inst, mode).decode(seq)
