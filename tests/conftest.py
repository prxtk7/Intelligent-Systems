"""Shared small test instances that can be checked by hand."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jssp.io import instance_from_dict, load_instance  # noqa: E402


def make_dict(jobs):
    """jobs: list of lists of (machine, duration) -> benchmark-style dict."""
    n_m = 1 + max(m for job in jobs for m, _ in job)
    return {
        "resources": [{"id": m} for m in range(n_m)],
        "jobs": [{"id": j, "operations": [{"index": k, "duration": d, "resource": m}
                                          for k, (m, d) in enumerate(job)]}
                 for j, job in enumerate(jobs)],
    }


@pytest.fixture
def lecture3x3():
    """Example JSP from lecture VL06, slide 54 (machines renumbered 1..3 -> 0..2).

    Job 1: M1 5, M2 4, M3 2
    Job 2: M2 2, M1 3, M3 2
    Job 3: M3 4, M2 4, M1 4
    """
    return instance_from_dict(make_dict([
        [(0, 5), (1, 4), (2, 2)],
        [(1, 2), (0, 3), (2, 2)],
        [(2, 4), (1, 4), (0, 4)],
    ]), name="lecture3x3")


@pytest.fixture
def tiny2x2():
    """Two jobs, two machines.  Optimum makespan 5 (computed by hand):
    J0: M0 3 -> M1 2,   J1: M1 2 -> M0 1.
    Schedule J0 on M0 [0,3), J1 on M1 [0,2), J1 on M0 [3,4), J0 on M1 [3,5) -> 5.
    Lower bound = max(job 5, machine M0 4, M1 4) = 5, so 5 is optimal."""
    return instance_from_dict(make_dict([[(0, 3), (1, 2)], [(1, 2), (0, 1)]]), name="tiny2x2")


@pytest.fixture
def ft06():
    return load_instance("ft06")


@pytest.fixture
def rng():
    return np.random.default_rng(12345)
