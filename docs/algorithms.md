# How the implementation works

A guide to the code for team members. Each section first explains the idea
in plain words and then gives the technical details. File names are relative
to the project root. The reasons behind each choice are in
`docs/decisions.md` (D1, D2, …). The experiments and results are in
`docs/experiments.md`.

---

## 1. The problem and the data (`jssp/model.py`, `jssp/io.py`)

**In plain words.** A job shop has jobs and machines. Every job is a fixed
list of steps (operations), and each step needs one particular machine for a
given time. A job's steps must run in their given order, and a machine can
do only one step at a time. We look for start times for all steps such that
the last job finishes as early as possible. That finishing time is the
**makespan** (C_max).

**Details.**
* `io.load_instance("ft06")` (short name or path) reads the JSON format of
  `data/benchmarks/` and returns an `Instance`.
* `Instance.proc[j, k]` is the duration of operation k of job j.
  `Instance.mach[j, k]` is the machine of that operation. Both are numpy
  integer arrays of shape (n_jobs, n_ops).
* All 81 supplied instances are rectangular: every job has exactly one
  operation per machine. Jagged files, unknown machines, duplicate ids and
  jobs without operations are rejected with a `ValueError`.
* Machines are available from time 0 with capacity 1, because the format
  contains no other availability data. This is stored explicitly in
  `Instance.machine_available_from` (D3).
* `Instance.lower_bound()` = max(longest job, most loaded machine).
  - No schedule can be shorter than this bound.
  - The bound is usually below the optimum: for ft06 the bound is 47 and the optimum is 55.
  - The bound is used for sanity checks and for "gap to LB" in the tables.

## 2. One schedule representation for every method (`jssp/schedule.py`)

**In plain words.** Whatever method produced it, a schedule is stored the
same way: one start time per operation. End times, machine orders, makespan
and charts are all derived from that. The checking, scoring and plotting
code is therefore written once and used for every method (D4).

**Details.** `Schedule.start[j, k]`; `end = start + proc`;
`makespan = max(end)`. `machine_sequences()` gives the processing order on
each machine, and `as_rows()` gives one row per operation (CSV export).

## 3. The validator (`jssp/validate.py`)

**In plain words.** The validator is an independent referee. It does not
build schedules. It only checks the three hard rules of the assignment on
the final start times:
1. Every operation is scheduled.
2. No machine runs two operations at the same time.
3. Every job keeps its operation order.

The experiment runner calls it after every single run and stores the
verdict in the column `feasible`. All 578 stored runs pass.

**Details.**
* **Completeness.** The schedule stores exactly one start time per
  operation, so the shape check (n_jobs × n_ops) is the "scheduled exactly
  once" check. Negative start times are rejected.
* **Precedence.** `end[j, k] <= start[j, k+1]` for all j and k, checked as a numpy expression.
* **Machine capacity.** Per machine, the operations are sorted by start
  time, and each operation must end before the next one starts.
  - Touching intervals ([0,3) then [3,5)) are allowed.
  - A zero-duration operation that starts strictly inside another operation
    counts as a conflict. No method here produces that case.
* **Independence.** The validator imports nothing from the decoder or the
  solvers. `tests/test_robustness.py` compares it with a slow pairwise
  definition of feasibility on 1 000 random, partly broken schedules.

## 4. Operation sequence and decoder (`jssp/encoding.py`, `jssp/decoder.py`)

**In plain words.** Local search, simulated annealing and the genetic
algorithm do not change start times directly. They change a **list of job
numbers** in which every job appears once per operation, for example
`[2, 0, 0, 1, 2, 1, …]`. The k-th time job j appears means "operation k of
job j". The **decoder** turns such a list into a schedule by going through
it from left to right and giving each operation the earliest start time that
is possible on its machine. Because it always takes a job's operations in
order and only uses idle machine time, **every** list gives a feasible
schedule. Moves, crossover and mutation therefore never need a repair step
(D5).

**Details.**
* Default mode `insertion` (gap filling).
  - The operation's ready time r is the end of its job predecessor.
  - The machine's busy intervals are scanned from left to right, and the
    operation goes into the first idle gap [t, t+p] with t >= r that is long
    enough.
  - Otherwise the operation is appended after the last interval.
  - Cost: O(N · n_jobs) per decoding.
* Mode `semi-active` always appends. Cost: O(N).
* Gap filling is never worse than appending for the same list (this is tested).
* Lecture check (unit test): the VL06 example gives makespan 17 and 14 for
  the sequences on slides 55 and 57, which is only reproduced with gap filling (D6).
* One decoding = one **objective evaluation**. It is counted in
  `Decoder.n_evals`, and this count is the budget unit of LS, SA and GA (D9).

## 5. Part 1 – FIFO and SPT (`jssp/algorithms/dispatching.py`)

**In plain words.** A priority rule builds a schedule one operation at a
time. Whenever several jobs compete for a machine, the rule picks one.
* **FIFO** (first in, first out) takes the job that has been waiting at the
  machine longest.
* **SPT** (shortest processing time) takes the shortest operation.

Both rules are deterministic and very fast.

**Details** (Giffler–Thompson style, D7). Repeat until all operations are placed:
1. Candidates = the next unscheduled operation of every job.
2. For each candidate: earliest start `est = max(job ready, machine ready)`,
   earliest end `ect = est + p`.
3. m* = machine of the candidate with the smallest ect.
4. Conflict set = candidates on m* with `est < ect*` (they compete for m*).
5. The rule picks one candidate from the conflict set, and it starts at its est.
   - FIFO: smallest release time (the end of its job predecessor), ties by job id.
   - SPT: smallest duration, ties by FIFO.

The conflict set keeps the schedule *active*: no machine waits for a short
operation while another one could already run. Cost O(N · n_jobs).

The dispatch order is also returned as an operation sequence. Decoding it
reproduces the same schedule (tested on all 81 instances), so it can be the
start solution of LS/SA/GA. EDD is not implemented because the data has no
due dates (D1).

## 6. Part 2 – CSP with backtracking and branch & bound (`jssp/algorithms/csp.py`)

**In plain words.** The CSP view treats every operation's start time as an
unknown (a *variable*) and every rule as a *constraint*. The search:
1. Takes one operation at a time and gives it the earliest start time that
   keeps all rules.
2. After each choice, checks whether the remaining operations can still
   finish before a deadline H.
3. Goes back and tries another choice (*backtracking*) when they cannot.
4. When a complete schedule is found, lowers the deadline to "one unit
   better than that" and continues (*branch & bound*).

If the whole search ends, the best schedule is **proven optimal**. If a time
limit stops it, the best schedule so far is only reported as *feasible*.

**Details** (D8).
* **Variables and domains.** S[j,k] has the domain [est, lst].
  - est comes from the already assigned predecessors and the machine.
  - lst = H − (remaining work of job j from operation k).
* **Constraints.**
  - Precedence: `S[j,k] + p[j,k] <= S[j,k+1]`.
  - Machine disjunction: two operations on the same machine do not overlap.
  - Horizon: `S + p <= H`.
* **Branching** (`branching`) decides which operations are tried at a node.
  - `gt`: the Giffler–Thompson conflict set. It enumerates active
    schedules, and these always contain an optimum.
  - `all`: the next operation of every job. Also complete, but the tree is
    much larger.
* **Value.** The chosen operation gets the smallest consistent start time.
  Larger start times cannot improve the makespan.
* **Ordering** (`ordering`) of the alternatives:
  - `min_slack`: smallest lst − est (fail-first).
  - `spt`: shortest operation first.
  - `mwkr`: most work remaining in the job first.
  - `fifo`: earliest start first.
* **Propagation** (`propagation`):
  - `none`: only the chosen value is checked.
  - `forward`: forward checking. If any eligible operation's domain becomes
    empty, the search backtracks.
  - `full`: forward checking plus a machine check. For every machine,
    (earliest time it can resume) + (its remaining work) must be <= H.
* **Modes, bounds and limits.**
  - `mode: optimize` runs branch & bound: after each solution, H := C_max − 1.
  - `mode: first` stops at the first solution.
  - `initial_ub` starts with the FIFO or SPT makespan as the incumbent.
  - `horizon` sets H explicitly.
  - The limits are `time_limit_s` and `node_limit`.
* **Status.**
  - `OPTIMAL`: the complete tree was searched in optimise mode, or the
    incumbent equals the lower bound.
  - `FEASIBLE`: a schedule was found, but optimality is not proven.
  - `NO_SOLUTION`: a limit was hit before any schedule was found.
  - `INFEASIBLE`: the complete search proved that nothing fits the given horizon.
* **Correctness evidence.** Tests compare every combination of branching,
  propagation, ordering and warm start with brute-force enumeration on
  random 3×3, 2×4 and 4×2 instances. All agree on the optimum. During the
  audit, 1 200 such combinations were also checked.

## 7. Part 3 – Hill climbing (`jssp/algorithms/local_search.py`, `neighborhoods.py`)

**In plain words.** Start from a schedule, for example the SPT result. Make
one small change to the job list, decode it, and keep the change if the
makespan gets better. Repeat. The search stops when no change has helped for
a long time. The result is a *local optimum*: no single small change
improves it, although better schedules may exist further away.

**Details.**
* **Neighbourhoods** on the sequence:
  - `adjacent_swap`: exchange positions i and i+1.
  - `swap`: exchange any i and j.
  - `insert`: remove the gene at i and re-insert it at j.
  - Moves that cannot change the sequence (two genes of the same job, or an
    insert inside a block of the same job) are never generated.
  - If random sampling fails 1 000 times, `random_move` falls back to
    choosing among all non-trivial moves.
* **Strategy.**
  - `first`: draw random neighbours one at a time and move to the first
    accepted one.
  - `best`: evaluate the whole neighbourhood (or `sample_size` random
    moves) and take the best one.
* **Acceptance.**
  - `strict`: only better neighbours.
  - `equal`: also equally good ones ("sideways" moves across plateaus, which
    are common with the makespan).
* **Stopping.**
  - `max_evals`: the evaluation budget.
  - `max_no_improve`: evaluations without improving the best makespan.
  - `local_optimum` (strategy `best` only): the fully evaluated
    neighbourhood contains no accepted move. If the budget ends in the
    middle of a neighbourhood, the reason is reported as `max_evals`.
* **Start solution** (`initial`): `fifo`, `spt` or `random`.
* **Edge case.** An instance with a single job has only one sequence. LS, SA
  and GA return it immediately (`stop_reason = "single_job"`).
* **History.** evals, iteration, current and best makespan (every
  `log_every` evaluations and at every improvement).

## 8. Part 4 – Simulated annealing (`jssp/algorithms/sa.py`)

**In plain words.** Like hill climbing, but a worse neighbour is sometimes
accepted. The chance depends on how much worse it is and on a
"temperature" T. At the start T is high and many worse moves are accepted,
so the search can leave local optima. T is lowered step by step, and at the
end SA behaves like hill climbing. The best schedule seen is always kept.

**Details.**
* Acceptance (Metropolis): accept if Δ = f(new) − f(current) <= 0;
  otherwise accept with probability exp(−Δ / T).
* Cooling is geometric: T := alpha · T every `steps_per_temp` evaluations.
  Optional settings: `t_min` (stop when T falls below it) and `reheat_after`
  (reset T to T0 after that many evaluations without improvement).
* **Start temperature** `t0: auto` (D10, corrected in D16):
  - A random walk starts at the start solution and accepts every move.
  - It records the worsening steps (Δ > 0) until `t0_worse_samples` (20)
    were seen, or `t0_max_steps` (2 000, at most 10 % of the budget) steps
    were made.
  - Then T0 = −mean(Δ+) / ln(`t0_accept`). An average worsening move is
    therefore accepted with probability `t0_accept` (default 0.5) at the start.
  - The walk's evaluations count towards the budget. SA itself restarts from
    the start solution.
  - `info` reports T0, `t0_worse_found` and `t0_walk_steps`. A count of 0
    would mean that the fallback Δ = 1 was used.
* A numeric `t0` skips the calibration. `alpha` must be in (0, 1),
  `t0_accept` in (0, 1), and a numeric `t0` must be > 0.
* History: evals, current, best, temperature. Info: T0, final T, and the
  number of accepted moves and of accepted worse moves.

## 9. Part 5 – Genetic algorithm (`jssp/algorithms/ga.py`, `ga_operators.py`)

**In plain words.** The GA keeps a population of job lists.
1. It repeatedly picks good lists as parents.
2. It mixes two parents into children (crossover) and sometimes changes a
   child a little (mutation).
3. It replaces the population with the children, keeping the very best
   lists unchanged (elitism).

Good parts of different schedules can thus be combined.

**Details** (D11).
* **Individuals and fitness.** An individual is an operation sequence (a
  numpy row), and the population is a 2-D array. Fitness is the makespan of
  the decoded schedule (minimised).
* **Initialisation.** Random sequences. With `seed_heuristics`, the FIFO and
  SPT sequences replace two of them.
* **Selection.**
  - `tournament`: k random individuals, the best one wins (vectorised).
  - `roulette`: weights worst − f + 1. Raw 1/f would give almost equal weights.
* **Crossover** (probability `p_crossover`, two children per pair):
  - **POX** keeps the genes of a random job subset J1 at their parent-1
    positions and fills the rest in parent-2 order.
  - **PPX** builds the child from left to right. Each gene comes from a
    randomly chosen parent (its left-most unused gene), and the same gene is
    removed from the other parent.
  - Both keep every job's count, so every child is a valid sequence.
* **Mutation** (probability `p_mutation` per child): `swap` or `insert`
  (the neighbourhood moves of §7).
* **Replacement.** Generational. The `elite_size` best individuals survive unchanged.
* **Stopping.** The evaluation budget (only complete generations are run,
  so up to pop_size − elite − 1 evaluations stay unused) or `max_generations`.
* **History per generation.** Best so far, generation best, mean, worst,
  fitness std/variance, distinct individuals, distinct makespans, and the
  mean Hamming distance to the best individual.

## 10. Plug-and-play and experiments (`jssp/algorithms/registry.py`, `experiments/`)

* **Common interface.** Every solver is a function
  `solve(instance, cfg, rng) -> Result` (`base.py`). `Result` holds:
  - the schedule and its status;
  - runtime and number of evaluations (search nodes for the CSP);
  - the seed and a history list;
  - algorithm-specific `info`.
* **Registry.** `registry.SOLVERS` maps names to solvers. The CLI
  (`python -m jssp.cli`) and the experiment runner only use this mapping.
* **Experiments.**
  - `experiments/run.py` reads a YAML config and writes `runs.csv`, histories, best schedules and `meta.json`.
  - `experiments/analyze.py` turns these into summary tables, rank tests and figures.
  - Methodology, results and limitations: `docs/experiments.md`.
  - How to read every figure: `docs/figures_guide.md`.

## 11. What the tests check (`tests/`, run with `pytest -q`)

| File | What is verified |
|---|---|
| `test_core.py` | JSON loading (all 81 files), lower bound, validator on hand-made schedules, objectives by hand, decoder on the lecture example, random sequences always feasible, FIFO/SPT by hand and feasible on all 81 instances |
| `test_csp.py` | CSP optimum equals brute force on the lecture 3×3 example; ft06 = 55 proven under all orderings; INFEASIBLE / NO_SOLUTION / FEASIBLE statuses; warm start |
| `test_improvement.py` | moves by hand; neighbours valid; LS never worse than its start; SA/GA find 55 on ft06, respect the budget and are reproducible; POX/PPX by hand and always valid; selection pressure |
| `test_experiments.py` | runner output columns, seeds, reproducibility, summary statistics by hand, rank test and Holm correction by hand, partial re-run (`--only`), CLI, every solver feasible on ft06 and on a 50×10 instance |
| `test_robustness.py` | validator vs an independent pairwise check; CSP vs brute force for every setting on random instances; one-job and one-machine instances; SA start-temperature calibration; budget-cut neighbourhood not called a local optimum |

Passing tests do not prove that the methods are *good*. They show that
every returned schedule is feasible, that the exact method agrees with
brute force where brute force is possible, and that the reported numbers are
computed correctly.
