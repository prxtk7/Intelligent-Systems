"""Shared schedule representation used by *every* algorithm.

A schedule is simply the start time of every operation:

    start[j, k]  start time of operation k of job j
    end[j, k]  = start[j, k] + proc[j, k]

Everything else (machine sequences, makespan, idle times, Gantt chart) is
derived from these two arrays.  Because all algorithms return this same
object, validation, objective calculation and plotting are written once.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .model import Instance


@dataclass
class Schedule:
    instance: Instance
    start: np.ndarray  # int array (n_jobs, n_ops)

    @property
    def end(self) -> np.ndarray:
        return self.start + self.instance.proc

    @property
    def makespan(self) -> int:
        """C_max = completion time of the last operation."""
        return int(self.end.max())

    def machine_sequences(self) -> list[list[tuple[int, int]]]:
        """For every machine: the (job, op) pairs in processing order.

        Ties (only possible with zero-duration operations) are broken by end time.
        """
        inst = self.instance
        seqs: list[list[tuple[int, int]]] = [[] for _ in range(inst.n_machines)]
        for j in range(inst.n_jobs):
            for k in range(inst.n_ops):
                seqs[inst.mach[j, k]].append((j, k))
        s, e = self.start, self.end
        for m in range(inst.n_machines):
            seqs[m].sort(key=lambda jk: (s[jk], e[jk]))
        return seqs

    def to_operation_sequence(self) -> np.ndarray:
        """Convert to the operation-based encoding (job ids ordered by start time).

        Decoding this sequence with decoder.decode() yields a schedule that is
        at least as good (semi-active: every operation left-shifted).
        """
        inst = self.instance
        jobs = np.repeat(np.arange(inst.n_jobs), inst.n_ops)
        order = np.lexsort((np.tile(np.arange(inst.n_ops), inst.n_jobs),
                            self.start.ravel()))
        return jobs[order]

    def as_rows(self) -> list[dict]:
        """Flat list of operations (handy for CSV export)."""
        inst = self.instance
        return [
            {"job": j, "op": k, "machine": int(inst.mach[j, k]),
             "start": int(self.start[j, k]), "end": int(self.end[j, k]),
             "duration": int(inst.proc[j, k])}
            for j in range(inst.n_jobs) for k in range(inst.n_ops)
        ]
