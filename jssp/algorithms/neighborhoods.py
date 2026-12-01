"""Neighbourhood operators on the operation-based sequence.

All moves only change the ORDER of job ids in the sequence, never how often
a job id occurs, so every neighbour is again a valid sequence and decodes to
a feasible schedule (see decoder.py).  No repair is ever needed.

  adjacent_swap  exchange positions i and i+1        (|N| = N-1)
  swap           exchange positions i and j          (|N| = N(N-1)/2)
  insert         remove the gene at i, re-insert at j (|N| ~ N^2)

Moves between two genes of the SAME job are skipped: they give an identical
sequence.  Sequences are handled as Python lists (fast copy + index access).

These operators correspond to the lecture's "exchange operations" and
"shift operations" (VL05, slide 46) and to swap / insert mutation (VL06,
slide 32).
"""
from __future__ import annotations

import numpy as np

KINDS = ("adjacent_swap", "swap", "insert")


def apply_move(seq: list, kind: str, i: int, j: int) -> list:
    """Return a NEW list with the move applied (seq is not modified)."""
    s = list(seq)
    if kind in ("swap", "adjacent_swap"):
        s[i], s[j] = s[j], s[i]
    elif kind == "insert":
        s.insert(j, s.pop(i))
    else:
        raise ValueError(f"unknown neighbourhood '{kind}'")
    return s


def random_move(seq: list, kind: str, rng: np.random.Generator) -> tuple[int, int]:
    """Draw a random (i, j) for the given neighbourhood that really changes seq."""
    n = len(seq)
    for _ in range(1000):
        if kind == "adjacent_swap":
            i = int(rng.integers(n - 1))
            j = i + 1
        else:
            i, j = (int(x) for x in rng.choice(n, size=2, replace=False))
        if kind == "insert":
            # inserting next to itself or among genes of the same job is a no-op
            lo, hi = (i, j) if i < j else (j, i)
            if all(seq[t] == seq[i] for t in range(lo, hi + 1)):
                continue
            return i, j
        if seq[i] != seq[j]:
            return i, j
    # Rejection sampling failed 1000 times: only very few non-trivial moves
    # exist (e.g. two long blocks of the same job).  Fall back to choosing
    # uniformly among ALL non-trivial moves.  (This branch is never reached in
    # the reported experiments, so their random-number streams are unchanged.)
    moves = list(all_moves(seq, kind))
    if not moves:
        raise RuntimeError("no non-trivial move exists (only one job in the sequence?)")
    return moves[int(rng.integers(len(moves)))]


def random_neighbor(seq: list, kind: str, rng: np.random.Generator) -> list:
    i, j = random_move(seq, kind, rng)
    return apply_move(seq, kind, i, j)


def all_moves(seq: list, kind: str):
    """Enumerate every non-trivial move (i, j) of a neighbourhood."""
    n = len(seq)
    if kind == "adjacent_swap":
        for i in range(n - 1):
            if seq[i] != seq[i + 1]:
                yield i, i + 1
    elif kind == "swap":
        for i in range(n - 1):
            for j in range(i + 1, n):
                if seq[i] != seq[j]:
                    yield i, j
    elif kind == "insert":
        # run_lo[i]..run_hi[i] = block of equal job ids around position i;
        # moving gene i to any position inside its own block changes nothing.
        run_lo, run_hi = [0] * n, [n - 1] * n
        for i in range(1, n):
            run_lo[i] = run_lo[i - 1] if seq[i] == seq[i - 1] else i
        for i in range(n - 2, -1, -1):
            run_hi[i] = run_hi[i + 1] if seq[i] == seq[i + 1] else i
        for i in range(n):
            for j in range(n):
                if not run_lo[i] <= j <= run_hi[i]:
                    yield i, j
    else:
        raise ValueError(f"unknown neighbourhood '{kind}'")
