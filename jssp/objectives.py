"""Objective functions and schedule statistics (central evaluation module).

The optimisation objective in this project is the makespan C_max.
Tardiness-based objectives are NOT implemented because the supplied
benchmark files contain no due dates (see docs/decisions.md).
"""
from __future__ import annotations

import numpy as np

from .schedule import Schedule


def makespan(sched: Schedule) -> int:
    return sched.makespan


def machine_busy_time(sched: Schedule) -> np.ndarray:
    """Total processing time per machine (independent of the schedule)."""
    return sched.instance.machine_load()


def machine_utilization(sched: Schedule) -> np.ndarray:
    """Busy time / makespan for every machine (values in [0, 1])."""
    cmax = sched.makespan
    return machine_busy_time(sched) / cmax if cmax > 0 else np.zeros(sched.instance.n_machines)


def total_idle_time(sched: Schedule) -> int:
    """Sum over machines of (makespan - busy time).

    Idle time measured over the whole horizon [0, C_max]; because the busy
    time is fixed, this is equivalent to n_machines * C_max - sum(proc).
    """
    return int(sched.instance.n_machines * sched.makespan - sched.instance.proc.sum())


def mean_flow_time(sched: Schedule) -> float:
    """Average job completion time (all jobs are released at t = 0)."""
    return float(sched.end[:, -1].mean())


def job_waiting_time(sched: Schedule) -> int:
    """Total time jobs spend waiting between their operations (sum over jobs)."""
    return int((sched.end[:, -1] - sched.instance.job_work()).sum())


def summary(sched: Schedule) -> dict:
    """All statistics of a schedule as a flat dict (one CSV row)."""
    inst = sched.instance
    util = machine_utilization(sched)
    lb = inst.lower_bound()
    cmax = sched.makespan
    return {
        "makespan": cmax,
        "lower_bound": lb,
        "gap_to_lb_pct": round(100.0 * (cmax - lb) / lb, 2),
        "mean_utilization": round(float(util.mean()), 4),
        "min_utilization": round(float(util.min()), 4),
        "max_utilization": round(float(util.max()), 4),
        "bottleneck_machine": int(np.argmax(inst.machine_load())),
        "total_idle_time": total_idle_time(sched),
        "mean_flow_time": round(mean_flow_time(sched), 2),
        "total_job_waiting": job_waiting_time(sched),
    }
