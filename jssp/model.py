"""Problem representation for the Job Shop Scheduling Problem (JSSP).

An instance is stored as two small numpy arrays:

    proc[j, k]  processing time (duration) of the k-th operation of job j
    mach[j, k]  machine (resource) that the k-th operation of job j needs

Operation (j, k) must finish before (j, k+1) can start (job precedence), and a
machine can process only one operation at a time.

Why arrays instead of a class per operation?  All supplied benchmarks are
rectangular (every job has the same number of operations), arrays are compact,
easy to index and let us use numpy for bounds and statistics.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class Instance:
    """A JSSP instance.

    Attributes:
        name:       instance name (e.g. "ft06").
        proc:       int array (n_jobs, n_ops) of processing times.
        mach:       int array (n_jobs, n_ops) of machine ids (0 .. n_machines-1).
        n_machines: number of machines (resources), taken from the resources array.
    """

    name: str
    proc: np.ndarray
    mach: np.ndarray
    n_machines: int
    # Machine "availability" from the task description: every machine is
    # available from time 0 with capacity 1 (the benchmark format has no other
    # availability information).  Kept explicit so it is visible in the model.
    machine_available_from: np.ndarray = field(default=None)  # type: ignore[assignment]

    def __post_init__(self):
        if self.proc.shape != self.mach.shape:
            raise ValueError("proc and mach must have the same shape")
        if np.any(self.proc < 0):
            raise ValueError("processing times must be >= 0")
        if np.any((self.mach < 0) | (self.mach >= self.n_machines)):
            raise ValueError("machine id out of range")
        if self.machine_available_from is None:
            object.__setattr__(
                self, "machine_available_from", np.zeros(self.n_machines, dtype=int)
            )

    # ---- basic sizes --------------------------------------------------------
    @property
    def n_jobs(self) -> int:
        return self.proc.shape[0]

    @property
    def n_ops(self) -> int:
        """Operations per job."""
        return self.proc.shape[1]

    @property
    def total_ops(self) -> int:
        return self.proc.size

    @property
    def size_label(self) -> str:
        return f"{self.n_jobs}x{self.n_machines}"

    # ---- simple derived quantities (vectorised) -----------------------------
    def job_work(self) -> np.ndarray:
        """Total processing time of every job, shape (n_jobs,)."""
        return self.proc.sum(axis=1)

    def machine_load(self) -> np.ndarray:
        """Total processing time required on every machine, shape (n_machines,)."""
        return np.bincount(self.mach.ravel(), weights=self.proc.ravel(),
                           minlength=self.n_machines).astype(int)

    def lower_bound(self) -> int:
        """Trivial makespan lower bound: max(longest job, most loaded machine).

        No feasible schedule can be shorter than this, so it is used as a
        sanity check in tests and to report a "gap to lower bound".
        """
        return int(max(self.job_work().max(), self.machine_load().max()))

    def operations_on_machine(self, m: int) -> list[tuple[int, int]]:
        """List of (job, op_index) that must run on machine m."""
        js, ks = np.nonzero(self.mach == m)
        return list(zip(js.tolist(), ks.tolist()))
