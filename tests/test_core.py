"""Part 1 foundation: loading, model, decoder, validator, objectives, dispatching."""
import json

import numpy as np
import pytest

from jssp.algorithms.dispatching import dispatch
from jssp.decoder import Decoder, decode
from jssp.encoding import is_valid_sequence, random_sequence, sorted_sequence
from jssp.io import instance_from_dict, list_benchmarks, load_instance
from jssp.objectives import machine_utilization, summary, total_idle_time
from jssp.schedule import Schedule
from jssp.validate import check_schedule, is_feasible
from conftest import make_dict


# ---------------------------------------------------------------- loading
def test_load_ft06_matches_lecture_table(ft06):
    # Lecture VL02/VL04 table: job 0 = (2,1) (0,3) (1,6) (3,7) (5,3) (4,6)
    assert ft06.n_jobs == 6 and ft06.n_machines == 6 and ft06.n_ops == 6
    assert ft06.mach[0].tolist() == [2, 0, 1, 3, 5, 4]
    assert ft06.proc[0].tolist() == [1, 3, 6, 7, 3, 6]
    assert ft06.mach[5].tolist() == [1, 3, 5, 0, 4, 2]
    assert ft06.proc[5].tolist() == [3, 3, 9, 10, 4, 1]


def test_operations_sorted_by_index_not_file_order():
    d = make_dict([[(0, 3), (1, 2)]])
    d["jobs"][0]["operations"].reverse()
    inst = instance_from_dict(d)
    assert inst.mach[0].tolist() == [0, 1] and inst.proc[0].tolist() == [3, 2]


def test_malformed_input_rejected():
    with pytest.raises(ValueError):
        instance_from_dict({"jobs": []})
    d = make_dict([[(0, 3), (1, 2)], [(1, 2)]])          # jagged
    with pytest.raises(ValueError):
        instance_from_dict(d)
    d = make_dict([[(0, 3)]])
    d["jobs"][0]["operations"][0]["resource"] = 7           # unknown machine
    with pytest.raises(ValueError):
        instance_from_dict(d)


def test_all_benchmarks_load():
    files = list_benchmarks()
    assert len(files) == 81
    for p in files:
        inst = load_instance(p)
        raw = json.loads(p.read_text())
        assert inst.n_jobs == len(raw["jobs"])
        assert inst.n_machines == len(raw["resources"])
        assert inst.proc.sum() == sum(o["duration"] for j in raw["jobs"] for o in j["operations"])


def test_load_by_short_name():
    assert load_instance("la01").size_label == "10x5"


# ---------------------------------------------------------------- model
def test_model_derived_quantities(tiny2x2):
    assert tiny2x2.job_work().tolist() == [5, 3]
    assert tiny2x2.machine_load().tolist() == [4, 4]
    assert tiny2x2.lower_bound() == 5
    assert sorted(tiny2x2.operations_on_machine(0)) == [(0, 0), (1, 1)]


# ---------------------------------------------------------------- validator
def test_validator_accepts_hand_made_optimal(tiny2x2):
    s = Schedule(tiny2x2, np.array([[0, 3], [0, 3]]))
    assert check_schedule(s) == []
    assert s.makespan == 5


def test_validator_detects_precedence_violation(tiny2x2):
    s = Schedule(tiny2x2, np.array([[0, 2], [0, 3]]))     # J0 op1 starts before op0 ends
    errs = check_schedule(s)
    assert any("precedence" in e for e in errs)


def test_validator_detects_machine_overlap(tiny2x2):
    s = Schedule(tiny2x2, np.array([[0, 3], [0, 2]]))     # J1 op1 on M0 at 2 overlaps J0 [0,3)
    errs = check_schedule(s)
    assert any("overlap" in e for e in errs)


def test_validator_detects_negative_start(tiny2x2):
    s = Schedule(tiny2x2, np.array([[-1, 3], [0, 3]]))
    assert not is_feasible(s)


def test_touching_intervals_are_not_overlap(tiny2x2):
    s = Schedule(tiny2x2, np.array([[0, 3], [0, 3]]))     # M0: [0,3) then [3,4)
    assert is_feasible(s)


# ---------------------------------------------------------------- objectives
def test_objectives_by_hand(tiny2x2):
    s = Schedule(tiny2x2, np.array([[0, 3], [0, 3]]))
    assert s.makespan == 5
    np.testing.assert_allclose(machine_utilization(s), [4 / 5, 4 / 5])
    assert total_idle_time(s) == 2 * 5 - 8
    row = summary(s)
    assert row["gap_to_lb_pct"] == 0.0 and row["mean_flow_time"] == 4.5


# ---------------------------------------------------------------- encoding / decoder
def test_lecture_decoding_examples(lecture3x3):
    # VL06 slides 54-57 (jobs 1..3 -> ids 0..2)
    assert decode(lecture3x3, [0, 0, 0, 1, 1, 1, 2, 2, 2]).makespan == 17
    assert decode(lecture3x3, [2, 2, 2, 0, 1, 0, 1, 0, 1]).makespan == 14
    # slide 56: (1,2,1,2,1,3,3,3,2) leads to the same solution as slide 55
    a = decode(lecture3x3, [0, 0, 0, 1, 1, 1, 2, 2, 2])
    b = decode(lecture3x3, [0, 1, 0, 1, 0, 2, 2, 2, 1])
    assert np.array_equal(a.start, b.start)


def test_semi_active_by_hand(lecture3x3):
    s = decode(lecture3x3, [0, 0, 0, 1, 1, 1, 2, 2, 2], mode="semi-active")
    # J0: 0-5, 5-9, 9-11 ; J1: M1 9-11, M0 11-14, M2 14-16 ; J2: M2 16-20, M1 20-24, M0 24-28
    assert s.start.tolist() == [[0, 5, 9], [9, 11, 14], [16, 20, 24]]
    assert s.makespan == 28


@pytest.mark.parametrize("mode", ["insertion", "semi-active"])
def test_random_sequences_always_feasible(ft06, rng, mode):
    dec = Decoder(ft06, mode)
    for _ in range(200):
        seq = random_sequence(ft06, rng)
        assert is_valid_sequence(ft06, seq)
        s = dec.decode(seq)
        assert is_feasible(s)
        assert s.makespan == dec.makespan(seq) >= ft06.lower_bound()


def test_insertion_never_worse_than_semi_active(ft06, rng):
    ins, semi = Decoder(ft06, "insertion"), Decoder(ft06, "semi-active")
    for _ in range(200):
        seq = random_sequence(ft06, rng)
        assert ins.makespan(seq) <= semi.makespan(seq)


def test_zero_duration_operation_is_handled():
    inst = load_instance("orb07")          # job 9 has a 0-duration operation
    assert (inst.proc == 0).sum() == 1
    for mode in ["insertion", "semi-active"]:
        assert is_feasible(decode(inst, sorted_sequence(inst), mode))


def test_schedule_to_sequence_roundtrip(ft06, rng):
    s = decode(ft06, random_sequence(ft06, rng))
    s2 = decode(ft06, s.to_operation_sequence())
    assert s2.makespan <= s.makespan


def test_invalid_sequence_detected(ft06):
    seq = sorted_sequence(ft06)
    seq[0] = 1
    assert not is_valid_sequence(ft06, seq)


def test_eval_counter(ft06, rng):
    d = Decoder(ft06)
    d.makespan(random_sequence(ft06, rng))
    d.makespan(random_sequence(ft06, rng))
    assert d.n_evals == 2


# ---------------------------------------------------------------- dispatching
def test_fifo_spt_by_hand(tiny2x2):
    # step 1: J0 (M0, ect 3), J1 (M1, ect 2) -> m*=M1, conflict {J1} -> J1 on M1 [0,2)
    # step 2: J0 (M0, est 0, ect 3), J1 op1 (M0, est 2, ect 3) -> m*=M0, conflict {J0, J1}
    #   FIFO: J0 released at 0, J1 at 2 -> J0 [0,3), J1 [3,4), J0 M1 [3,5)  -> C_max 5
    #   SPT : J1 needs 1 < 3         -> J1 [2,3), J0 [3,6), J0 M1 [6,8)  -> C_max 8
    s, _ = dispatch(tiny2x2, "fifo")
    assert s.start.tolist() == [[0, 3], [0, 3]] and s.makespan == 5
    s, _ = dispatch(tiny2x2, "spt")
    assert s.start.tolist() == [[3, 6], [0, 2]] and s.makespan == 8


def test_spt_picks_shortest_in_conflict():
    # two jobs competing for M0 at t=0: J0 needs 5, J1 needs 2
    inst = instance_from_dict(make_dict([[(0, 5)], [(0, 2)]]))
    s, seq = dispatch(inst, "spt")
    assert seq.tolist() == [1, 0] and s.start.tolist() == [[2], [0]]
    s, seq = dispatch(inst, "fifo")          # same release time -> lower job id first
    assert seq.tolist() == [0, 1] and s.start.tolist() == [[0], [5]]


def test_fifo_prefers_earlier_arrival():
    # J1 arrives at M1 at t=1, J0 arrives at t=4 -> FIFO serves J1 first
    inst = instance_from_dict(make_dict([[(0, 4), (1, 3)], [(2, 1), (1, 5)]]))
    s, _ = dispatch(inst, "fifo")
    assert s.start[1, 1] == 1 and s.start[0, 1] == 6


@pytest.mark.parametrize("rule", ["fifo", "spt"])
def test_dispatch_all_benchmarks_feasible(rule):
    for p in list_benchmarks():
        inst = load_instance(p)
        s, seq = dispatch(inst, rule)
        assert is_feasible(s), p.name
        assert s.makespan >= inst.lower_bound()
        # dispatch order decoded by appending reproduces the same schedule
        assert np.array_equal(decode(inst, seq, "semi-active").start, s.start)
        assert decode(inst, seq, "insertion").makespan <= s.makespan


def test_dispatch_ft06_values(ft06):
    # regression values (computed by this implementation, verified feasible)
    assert dispatch(ft06, "fifo")[0].makespan == 65
    assert dispatch(ft06, "spt")[0].makespan == 94
