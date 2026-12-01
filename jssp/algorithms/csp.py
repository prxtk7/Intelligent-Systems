"""Part 2: JSSP as a Constraint Satisfaction Problem, solved by backtracking
with forward checking and branch & bound.

CSP formulation (lecture VL04, slides 42-48)
---------------------------------------------
Variables   S[j,k] = start time of operation k of job j.
Domains     integer interval [est(j,k), lst(j,k)] inside the horizon [0, H]:
              est = earliest start allowed by already-assigned operations
              lst = H - tail(j,k), tail = remaining work of job j from op k on
                    (otherwise the job cannot finish by H).
Constraints
  precedence ("sequential"):  S[j,k] + p[j,k] <= S[j,k+1]
  resource   ("serialized"):  S[a] + p[a] <= S[b]  OR  S[b] + p[b] <= S[a]
                              for any two operations a, b on the same machine
  horizon / objective:        S[j,k] + p[j,k] <= H  for all operations
Objective   minimise makespan C_max = max(S + p).  Optimisation is done by
            solving a sequence of CSPs: whenever a solution with makespan C is
            found, the horizon becomes H = C - 1 (branch & bound).

Search
------
Depth-first backtracking that assigns one variable per level:
  * variable selection: only operations whose job predecessor is already
    assigned are eligible (otherwise their domain is not yet known).
      branching="gt"  - choose the machine m* whose eligible operation can
                        finish earliest; the candidates are the operations
                        that compete for m* (Giffler-Thompson conflict set).
                        Enumerates active schedules, which always contain an
                        optimal one, so the search stays complete.
      branching="all" - every eligible operation is a candidate (enumerates
                        all semi-active schedules: complete but a much larger
                        tree; useful to show the effect of the formulation).
  * value assignment: the chosen operation gets the SMALLEST value of its
    domain that is consistent with the operations already on its machine
    (left-justified start).  Larger values cannot improve the makespan.
  * candidate (value) ordering - which operation is tried first:
      "min_slack" - smallest remaining domain lst-est (MRV / fail-first),
      "spt"       - shortest processing time,
      "mwkr"      - most work remaining in the job,
      "fifo"      - earliest possible start, then lower job id.
  * propagation after each assignment:
      "none"    - only check the horizon for the assigned operation;
      "forward" - forward checking: recompute est of all eligible
                  operations; if any domain [est, lst] becomes empty, backtrack;
      "full"    - forward checking + machine check: for every machine,
                  (earliest time it can resume) + (remaining work on it) must
                  fit into the horizon.
  * limits: time_limit_s and node_limit.  When a limit stops the search the
    best schedule found so far is reported as FEASIBLE (not proven optimal).

Result status
-------------
  OPTIMAL     - mode "optimize" and the whole tree was searched (or the
                incumbent equals the trivial lower bound): proven optimal.
  FEASIBLE    - a valid schedule was found but optimality was not proven
                (mode "first", or a limit was hit).
  NO_SOLUTION - a limit was hit before any schedule was found.
  INFEASIBLE  - the complete search proved there is no schedule with
                makespan <= the given horizon.
"""
from __future__ import annotations

import sys
import time

import numpy as np

from ..model import Instance
from ..schedule import Schedule
from .base import FEASIBLE, INFEASIBLE, NO_SOLUTION, OPTIMAL, Result
from .dispatching import dispatch

DEFAULTS = {
    "mode": "optimize",         # "optimize" (branch & bound) or "first" (first solution)
    "branching": "gt",          # "gt" or "all"
    "ordering": "min_slack",    # "min_slack", "spt", "mwkr", "fifo"
    "propagation": "full",      # "none", "forward", "full"
    "initial_ub": "none",       # "none" (H = sum of all durations), "fifo", "spt"
    "horizon": None,            # optional explicit horizon H (overrides initial_ub)
    "time_limit_s": 60.0,
    "node_limit": None,
}


class _Stop(Exception):
    """Raised to unwind the recursion when a limit is reached or mode=first."""


class CSPSolver:
    def __init__(self, inst: Instance, cfg: dict):
        self.inst = inst
        self.cfg = {**DEFAULTS, **(cfg or {})}
        for key, allowed in [("mode", ("optimize", "first")), ("branching", ("gt", "all")),
                             ("ordering", ("min_slack", "spt", "mwkr", "fifo")),
                             ("propagation", ("none", "forward", "full")),
                             ("initial_ub", ("none", "fifo", "spt"))]:
            if self.cfg[key] not in allowed:
                raise ValueError(f"csp: {key} must be one of {allowed}")
        self.proc = inst.proc.tolist()
        self.mach = inst.mach.tolist()
        self.n_jobs, self.n_ops, self.n_m = inst.n_jobs, inst.n_ops, inst.n_machines
        # tail[j][k] = work of job j from op k to the end (incl. op k)
        self.tail = np.cumsum(inst.proc[:, ::-1], axis=1)[:, ::-1].tolist()

    # ------------------------------------------------------------------ search
    def solve(self) -> Result:
        cfg, inst = self.cfg, self.inst
        t0 = time.perf_counter()
        self.t_start = t0
        self.nodes = 0
        self.backtracks = 0
        self.history = []
        self.best_start = None
        self.best_cmax = None

        # initial horizon H (upper bound on the makespan we accept)
        if cfg["horizon"] is not None:
            H = int(cfg["horizon"])
        elif cfg["initial_ub"] != "none":
            sched, _ = dispatch(inst, cfg["initial_ub"])
            self._new_incumbent(sched.start.copy(), sched.makespan)
            H = sched.makespan - 1
        else:
            H = int(inst.proc.sum())     # serial schedule always fits
        self.H = H

        # incremental state
        self.next_op = [0] * self.n_jobs
        self.job_free = [0] * self.n_jobs
        self.mach_free = inst.machine_available_from.tolist()
        self.mach_left = inst.machine_load().tolist()  # unscheduled work per machine
        self.start = [[-1] * self.n_ops for _ in range(self.n_jobs)]

        old_limit = sys.getrecursionlimit()
        sys.setrecursionlimit(max(old_limit, 4 * inst.total_ops + 100))
        complete = False
        lb = inst.lower_bound()
        try:
            if self.best_cmax is not None and self.best_cmax <= lb:
                complete = True          # warm start already meets the lower bound
            else:
                self._search(inst.total_ops)
                complete = True
        except _Optimal:
            complete = True              # incumbent reached the lower bound
        except _Stop:
            complete = False             # limit reached or mode == "first"
        finally:
            sys.setrecursionlimit(old_limit)

        if self.best_start is None:
            status = INFEASIBLE if complete else NO_SOLUTION
            sched = None
        else:
            sched = Schedule(inst, np.array(self.best_start, dtype=int))
            proven = complete and cfg["mode"] == "optimize"
            status = OPTIMAL if (proven or self.best_cmax <= lb) else FEASIBLE
        runtime = time.perf_counter() - t0
        return Result(algorithm="CSP", schedule=sched, status=status, runtime_s=runtime,
                      n_evals=self.nodes, history=self.history,
                      info={"nodes": self.nodes, "backtracks": self.backtracks,
                            "search_complete": complete, "final_horizon": self.H,
                            "config": dict(cfg)})

    def _new_incumbent(self, start, cmax):
        self.best_start = [list(r) for r in start] if not isinstance(start, list) else start
        self.best_cmax = int(cmax)
        self.history.append({"nodes": getattr(self, "nodes", 0),
                             "time_s": round(time.perf_counter() - self.t_start, 4),
                             "best": int(cmax)})

    def _check_limits(self):
        cfg = self.cfg
        if cfg["node_limit"] is not None and self.nodes >= cfg["node_limit"]:
            raise _Stop
        if self.nodes % 256 == 0 and time.perf_counter() - self.t_start > cfg["time_limit_s"]:
            raise _Stop

    def _consistent(self) -> bool:
        """Propagation: check that every remaining domain is non-empty."""
        prop = self.cfg["propagation"]
        if prop == "none":
            return True
        H, proc, mach, tail = self.H, self.proc, self.mach, self.tail
        n_ops = self.n_ops
        min_head = [None] * self.n_m if prop == "full" else None
        for j in range(self.n_jobs):
            k = self.next_op[j]
            if k == n_ops:
                continue
            m = mach[j][k]
            est = self.job_free[j] if self.job_free[j] > self.mach_free[m] else self.mach_free[m]
            if est + tail[j][k] > H:          # domain [est, lst] empty
                return False
            if prop == "full":
                h = est
                for kk in range(k, n_ops):
                    mm = mach[j][kk]
                    if min_head[mm] is None or h < min_head[mm]:
                        min_head[mm] = h
                    h += proc[j][kk]
        if prop == "full":
            for m in range(self.n_m):
                if min_head[m] is not None:
                    t = min_head[m] if min_head[m] > self.mach_free[m] else self.mach_free[m]
                    if t + self.mach_left[m] > H:
                        return False
        return True

    def _candidates(self):
        """Eligible operations to branch on, already in value-ordering order."""
        proc, mach, n_ops = self.proc, self.mach, self.n_ops
        elig = []
        for j in range(self.n_jobs):
            k = self.next_op[j]
            if k < n_ops:
                m = mach[j][k]
                est = max(self.job_free[j], self.mach_free[m])
                elig.append((j, k, m, est, est + proc[j][k]))
        if self.cfg["branching"] == "gt":
            _, _, m_star, _, ect_star = min(elig, key=lambda c: (c[4], c[0]))
            elig = [c for c in elig if c[2] == m_star and
                    (c[3] < ect_star or (c[3] == ect_star and proc[c[0]][c[1]] == 0))]
        order = self.cfg["ordering"]
        H, tail = self.H, self.tail
        if order == "min_slack":
            key = lambda c: ((H - tail[c[0]][c[1]]) - c[3], c[3], c[0])  # lst - est
        elif order == "spt":
            key = lambda c: (proc[c[0]][c[1]], c[3], c[0])
        elif order == "mwkr":
            key = lambda c: (-tail[c[0]][c[1]], c[3], c[0])
        else:  # fifo
            key = lambda c: (c[3], c[0])
        elig.sort(key=key)
        return elig

    def _search(self, remaining: int):
        self.nodes += 1
        self._check_limits()
        if remaining == 0:
            cmax = max(self.job_free)
            if self.best_cmax is None or cmax < self.best_cmax:
                self._new_incumbent([list(r) for r in self.start], cmax)
            if self.cfg["mode"] == "first" or cmax <= self.inst.lower_bound():
                raise _Stop if self.cfg["mode"] == "first" else _Optimal
            self.H = cmax - 1               # branch & bound: demand a better schedule
            return
        if not self._consistent():
            self.backtracks += 1
            return
        for j, k, m, est, ect in self._candidates():
            if ect > self.H - self.tail[j][k] + self.proc[j][k]:   # est > lst -> skip value
                continue
            # assign S[j,k] = est
            old_jf, old_mf = self.job_free[j], self.mach_free[m]
            self.start[j][k] = est
            self.job_free[j] = self.mach_free[m] = ect
            self.next_op[j] = k + 1
            self.mach_left[m] -= self.proc[j][k]
            self._search(remaining - 1)
            # undo
            self.mach_left[m] += self.proc[j][k]
            self.next_op[j] = k
            self.job_free[j], self.mach_free[m] = old_jf, old_mf
            self.start[j][k] = -1
            # after B&B tightened H, later siblings are re-checked by the guard above
        self.backtracks += 1


class _Optimal(_Stop):
    """Incumbent reached the lower bound - search can stop, optimality proven."""


def solve(inst: Instance, cfg: dict | None = None, rng=None) -> Result:
    """Entry point for the common solver interface (deterministic; rng unused)."""
    return CSPSolver(inst, cfg or {}).solve()
