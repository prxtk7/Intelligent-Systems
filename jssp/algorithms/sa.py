"""Part 4: Simulated Annealing (lecture VL05, slides 20-21).

    s := initial solution, T := T0
    repeat until the evaluation budget is used (or T < t_min):
        s' := random neighbour of s           (insert / swap / adjacent swap)
        d  := f(s') - f(s)                    (f = makespan, minimised)
        if d <= 0: accept s'
        else:      accept s' with probability exp(-d / T)     (Metropolis)
        keep the best solution seen so far
        every `steps_per_temp` evaluations: T := alpha * T     (geometric cooling)

Parameters
  t0              start temperature, a positive number or "auto" (see auto_t0):
                  T0 is chosen so that an average worsening move is accepted
                  with probability `t0_accept` (T0 = -mean(d+) / ln(p0)).  This
                  makes T0 scale with the makespan of the instance (ft06 ~ 55 vs.
                  swv ~ 3000) instead of needing manual tuning per instance.
  t0_worse_samples, t0_max_steps
                  "auto" calibration: random-walk steps are made until this many
                  worsening steps were seen, but at most t0_max_steps steps
                  (and at most 10 % of max_evals).
  alpha           cooling factor (0 < alpha < 1).
  steps_per_temp  evaluations at each temperature level.
  t_min           stop when T drops below t_min (0 = only budget).
  reheat_after    optional: if the best value has not improved for this many
                  evaluations, reset T to T0 (None = off).  Kept off by default.
  max_evals       objective-evaluation budget (same budget as LS and GA for a
                  fair comparison).  The calibration walk is part of the budget.

Feasibility: neighbours are valid sequences -> always feasible schedules.
Random numbers come only from the passed numpy Generator (seeded) ->
results are reproducible.
"""
from __future__ import annotations

import math
import time

import numpy as np

from ..decoder import Decoder
from ..model import Instance
from .base import Result
from .common import initial_sequence, single_job_result
from .neighborhoods import KINDS, random_neighbor

DEFAULTS = {
    "initial": "spt",
    "neighborhood": "insert",
    "t0": "auto",
    "t0_accept": 0.5,
    "t0_worse_samples": 20,
    "t0_max_steps": 2000,
    "alpha": 0.95,
    "steps_per_temp": 200,
    "t_min": 0.0,
    "reheat_after": None,
    "max_evals": 20000,
    "decoder": "insertion",
    "log_every": 50,
}


def auto_t0(dec: Decoder, seq: list, f_seq: int, kind: str, rng, p0: float,
            n_worse: int, max_steps: int) -> tuple[float, int, int]:
    """Estimate the start temperature from a short random walk.

    The walk starts at the start solution `seq` (makespan `f_seq`), applies
    random moves of the SA neighbourhood and accepts EVERY move.  Each step
    that makes the makespan worse (delta > 0) is recorded, until `n_worse`
    worsening steps were seen or `max_steps` steps were made.  T0 is then set
    so that an average worsening move is accepted with probability p0:

        exp(-mean_delta / T0) = p0   ->   T0 = -mean_delta / ln(p0)

    Why a walk (decision D16): an earlier version only looked at 100
    neighbours of the start solution.  From the SPT start most neighbours are
    equal or better, so T0 rested on 0-10 samples, and with adjacent swaps on
    ft10 not a single worse neighbour was found - T0 silently fell back to
    1.44 and "SA" was really a hill climber.  The walk leaves such plateaus
    and collects enough worsening steps.

    Every step is one evaluation and counts towards the budget.  The walk is
    only used for calibration; SA itself starts again from `seq`.
    Returns (T0, worsening steps found, steps made).  If no worsening step is
    found at all, mean_delta = 1 is used (reported through the count = 0).
    """
    cur, f_cur = seq, f_seq
    deltas = []
    steps = 0
    while len(deltas) < n_worse and steps < max_steps:
        nxt = random_neighbor(cur, kind, rng)
        f_nxt = dec.makespan(nxt)
        steps += 1
        if f_nxt > f_cur:
            deltas.append(f_nxt - f_cur)
        cur, f_cur = nxt, f_nxt
    mean_d = float(np.mean(deltas)) if deltas else 1.0
    return -mean_d / math.log(p0), len(deltas), steps


def solve(inst: Instance, cfg: dict | None = None, rng: np.random.Generator | None = None) -> Result:
    cfg = {**DEFAULTS, **(cfg or {})}
    if cfg["neighborhood"] not in KINDS:
        raise ValueError(f"neighborhood must be one of {KINDS}")
    if not 0 < cfg["alpha"] < 1:
        raise ValueError("alpha must be in (0, 1)")
    if not 0 < cfg["t0_accept"] < 1:
        raise ValueError("t0_accept must be in (0, 1)")
    if cfg["t0"] != "auto" and not float(cfg["t0"]) > 0:
        raise ValueError("t0 must be 'auto' or a positive number")
    rng = rng if rng is not None else np.random.default_rng()
    t0_clock = time.perf_counter()
    dec = Decoder(inst, cfg["decoder"])
    kind = cfg["neighborhood"]

    cur = initial_sequence(inst, cfg["initial"], rng)
    if inst.n_jobs < 2:
        return single_job_result("SA", dec, cur, t0_clock, cfg)
    cur_f = dec.makespan(cur)
    t0_found = t0_steps = None
    if cfg["t0"] == "auto":
        max_steps = min(cfg["t0_max_steps"], cfg["max_evals"] // 10)
        T0, t0_found, t0_steps = auto_t0(dec, cur, cur_f, kind, rng, cfg["t0_accept"],
                                         cfg["t0_worse_samples"], max_steps)
    else:
        T0 = float(cfg["t0"])
    T = T0
    best, best_f = cur, cur_f
    history = [{"evals": dec.n_evals, "current": cur_f, "best": best_f, "temperature": round(T, 4)}]
    accepted = worse_accepted = 0
    last_improve = dec.n_evals
    steps_at_T = 0
    stop_reason = "max_evals"

    while dec.n_evals < cfg["max_evals"]:
        cand = random_neighbor(cur, kind, rng)
        f = dec.makespan(cand)
        d = f - cur_f
        # T > 0 guard: after extremely many cooling steps T can underflow to 0.0
        if d <= 0 or (T > 0 and rng.random() < math.exp(-d / T)):
            if d > 0:
                worse_accepted += 1
            accepted += 1
            cur, cur_f = cand, f
            if f < best_f:
                best, best_f = cand, f
                last_improve = dec.n_evals
        steps_at_T += 1
        if steps_at_T >= cfg["steps_per_temp"]:
            T *= cfg["alpha"]
            steps_at_T = 0
        if cfg["reheat_after"] and dec.n_evals - last_improve >= cfg["reheat_after"]:
            T, last_improve = T0, dec.n_evals
        if dec.n_evals % cfg["log_every"] == 0:
            history.append({"evals": dec.n_evals, "current": cur_f, "best": best_f,
                            "temperature": round(T, 4)})
        if T < cfg["t_min"]:
            stop_reason = "t_min"
            break
    if history[-1]["evals"] != dec.n_evals:
        history.append({"evals": dec.n_evals, "current": cur_f, "best": best_f,
                        "temperature": round(T, 4)})

    return Result(algorithm="SA", schedule=dec.decode(best), runtime_s=time.perf_counter() - t0_clock,
                  n_evals=dec.n_evals, history=history,
                  info={"stop_reason": stop_reason, "T0": round(T0, 4), "T_final": round(T, 6),
                        "t0_worse_found": t0_found, "t0_walk_steps": t0_steps,
                        "accepted": accepted, "worse_accepted": worse_accepted,
                        "initial_makespan": history[0]["current"], "sequence": best,
                        "config": dict(cfg)})
