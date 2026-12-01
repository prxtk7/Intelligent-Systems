"""Loading benchmark instances from the supplied JSON format.

Format (see data/benchmarks/README.txt):

    {"resources": [{"id": 0}, ...],
     "jobs": [{"id": 0, "operations": [{"index": 0, "duration": 1, "resource": 2}, ...]}, ...]}
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .model import Instance

BENCHMARK_DIR = Path(__file__).resolve().parent.parent / "data" / "benchmarks"


def instance_from_dict(data: dict, name: str = "instance") -> Instance:
    """Build an Instance from the parsed JSON dictionary.

    Operations are sorted by their "index" field, so the file order does not
    matter.  Resource ids are mapped to 0..m-1 in the order of the resources
    array (in all supplied files the ids already are 0..m-1).
    Raises ValueError for malformed or non-rectangular data.
    """
    if "resources" not in data or "jobs" not in data:
        raise ValueError("JSON must contain 'resources' and 'jobs'")
    res_ids = [r["id"] for r in data["resources"]]
    if len(set(res_ids)) != len(res_ids):
        raise ValueError("duplicate resource ids")
    res_index = {rid: i for i, rid in enumerate(res_ids)}

    jobs = sorted(data["jobs"], key=lambda j: j["id"])
    if not jobs:
        raise ValueError("instance has no jobs")
    n_ops = len(jobs[0]["operations"])
    if n_ops == 0:
        raise ValueError("every job needs at least one operation")
    proc = np.zeros((len(jobs), n_ops), dtype=int)
    mach = np.zeros((len(jobs), n_ops), dtype=int)
    for j, job in enumerate(jobs):
        ops = sorted(job["operations"], key=lambda o: o["index"])
        if len(ops) != n_ops:
            raise ValueError("all jobs must have the same number of operations "
                             f"(job {job['id']} has {len(ops)}, expected {n_ops})")
        if [o["index"] for o in ops] != list(range(n_ops)):
            raise ValueError(f"job {job['id']}: operation indices must be 0..{n_ops - 1}")
        for k, op in enumerate(ops):
            if op["resource"] not in res_index:
                raise ValueError(f"job {job['id']}: unknown resource {op['resource']}")
            proc[j, k] = int(op["duration"])
            mach[j, k] = res_index[op["resource"]]
    return Instance(name=name, proc=proc, mach=mach, n_machines=len(res_ids))


def short_name(path: str | Path) -> str:
    """'ft06_6_jobs_6_resources.json' -> 'ft06'."""
    return Path(path).stem.split("_")[0]


def load_instance(path_or_name: str | Path) -> Instance:
    """Load an instance from a JSON path, or by short name (e.g. 'ft06').

    A short name is looked up in data/benchmarks/.
    """
    p = Path(path_or_name)
    if not p.exists():
        matches = sorted(BENCHMARK_DIR.glob(f"{path_or_name}_*.json"))
        if not matches:
            raise FileNotFoundError(f"no benchmark file for '{path_or_name}' in {BENCHMARK_DIR}")
        p = matches[0]
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return instance_from_dict(data, name=short_name(p))


def list_benchmarks() -> list[Path]:
    """All benchmark JSON files, sorted by name."""
    return sorted(BENCHMARK_DIR.glob("*.json"))
