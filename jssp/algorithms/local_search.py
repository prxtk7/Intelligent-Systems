"""Part 3: Hill climbing (iterative improvement) on the operation sequence.

    s := initial solution (FIFO / SPT schedule from Part 1, or random)
    repeat until a stopping criterion holds:
        pick neighbour s' of s           (strategy, see below)
        if f(s') < f(s)  (or <= with acceptance "equal"):  s := s'

Strategies (lecture VL05, slides 7-8):
  "first" - first improvement: draw random neighbours one at a time and move
            to the first one that is accepted.
  "best"  - best improvement (steepest descent): evaluate the whole
            neighbourhood (or `sample_size` random neighbours of it) and
            move to the best one if it is accepted; otherwise we are in a
            local optimum and stop.

Acceptance:
  "strict" - only strictly better neighbours (classic hill climbing).
  "equal"  - also equally good neighbours ("sideways" moves), which lets the
             search walk across plateaus - common with makespan, because many
             sequences decode to schedules with the same C_max.

Stopping criteria (any one ends the run):
  max_evals       - budget of objective evaluations (decodings)
  max_no_improve  - evaluations without improving the best makespan
  local optimum   - ("best" strategy) the whole neighbourhood (or the sample)
                    was evaluated and no neighbour is accepted.  If the budget
                    ends in the middle of a neighbourhood, the reason is
                    reported as "max_evals", not as a local optimum.

Feasibility: every neighbour is a valid sequence -> feasible schedule.
Instances with a single job have only one sequence; they are decoded and
returned immediately (stop_reason "single_job").
"""
from __future__ import annotations

import time

import numpy as np

from ..decoder import Decoder
from ..model import Instance
from .base import Result
from .common import initial_sequence, single_job_result
from .neighborhoods import KINDS, all_moves, apply_move, random_move

DEFAULTS = {
    "initial": "spt",            # "fifo", "spt", "random"
    "neighborhood": "insert",    # "adjacent_swap", "swap", "insert"
    "strategy": "first",         # "first" or "best"
    "acceptance": "strict",      # "strict" or "equal"
    "max_evals": 20000,
    "max_no_improve": 2000,
    "sample_size": None,         # "best" strategy: None = full neighbourhood
    "decoder": "insertion",
    "log_every": 50,             # history resolution (evaluations)
}


def solve(inst: Instance, cfg: dict | None = None, rng: np.random.Generator | None = None) -> Result:
    cfg = {**DEFAULTS, **(cfg or {})}
    if cfg["neighborhood"] not in KINDS:
        raise ValueError(f"neighborhood must be one of {KINDS}")
    if cfg["strategy"] not in ("first", "best") or cfg["acceptance"] not in ("strict", "equal"):
        raise ValueError("strategy must be first/best, acceptance strict/equal")
    rng = rng if rng is not None else np.random.default_rng()
    t0 = time.perf_counter()
    dec = Decoder(inst, cfg["decoder"])
    kind = cfg["neighborhood"]

    cur = initial_sequence(inst, cfg["initial"], rng)
    if inst.n_jobs < 2:
        return single_job_result("LS", dec, cur, t0, cfg)
    cur_f = dec.makespan(cur)
    best, best_f = cur, cur_f
    history = [{"evals": dec.n_evals, "iter": 0, "current": cur_f, "best": best_f}]
    accept = (lambda new, old: new < old) if cfg["acceptance"] == "strict" else (lambda new, old: new <= old)
    last_improve = dec.n_evals
    it = 0
    stop_reason = "max_evals"

    def log():
        history.append({"evals": dec.n_evals, "iter": it, "current": cur_f, "best": best_f})

    while dec.n_evals < cfg["max_evals"]:
        it += 1
        if cfg["strategy"] == "first":
            i, j = random_move(cur, kind, rng)
            cand = apply_move(cur, kind, i, j)
            f = dec.makespan(cand)
            if accept(f, cur_f):
                cur, cur_f = cand, f
        else:  # best improvement
            if cfg["sample_size"] is None:
                moves = list(all_moves(cur, kind))
            else:
                moves = [random_move(cur, kind, rng) for _ in range(cfg["sample_size"])]
            budget_left = max(0, cfg["max_evals"] - dec.n_evals)
            truncated = len(moves) > budget_left     # budget ends inside this neighbourhood
            moves = moves[:budget_left]
            best_move, best_move_f = None, None
            for i, j in moves:
                f = dec.makespan(apply_move(cur, kind, i, j))
                if best_move_f is None or f < best_move_f:
                    best_move, best_move_f = (i, j), f
            if best_move is None or not accept(best_move_f, cur_f):
                # only a FULLY evaluated neighbourhood proves a local optimum
                stop_reason = "max_evals" if truncated else "local_optimum"
                log()
                break
            cur, cur_f = apply_move(cur, kind, *best_move), best_move_f
        if cur_f < best_f:
            best, best_f = cur, cur_f
            last_improve = dec.n_evals
            log()
        elif it % max(1, cfg["log_every"] if cfg["strategy"] == "first" else 1) == 0:
            log()
        if dec.n_evals - last_improve >= cfg["max_no_improve"]:
            stop_reason = "max_no_improve"
            break
    if history[-1]["evals"] != dec.n_evals:
        log()

    sched = dec.decode(best)
    return Result(algorithm="LS", schedule=sched, runtime_s=time.perf_counter() - t0,
                  n_evals=dec.n_evals, history=history,
                  info={"stop_reason": stop_reason, "iterations": it,
                        "initial_makespan": history[0]["best"], "sequence": best,
                        "config": dict(cfg)})
