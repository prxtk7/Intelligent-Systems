# Design decisions

Format: date - decision - alternatives considered - why.  This file feeds the
"Design" and "Implementation" chapters of the report.  Items marked
**[confirm]** should be checked with the lecturer (Cem Yesil).

---

### D1 (2026-11-27) No EDD rule, no tardiness objective **[confirm]**
- **Decision:** Part 1 implements FIFO and SPT only.  Objectives are makespan
  plus statistics (utilisation, idle time, flow time, waiting time).
- **Alternatives:** (a) EDD with synthetic due dates, e.g. TWK rule
  d_j = k * (total work of job j); (b) ask for a due-date data set.
- **Why:** none of the 81 supplied JSON files contains due dates (verified
  by script: the only keys are `resources` and `jobs`; operations only have
  `index`, `duration`, `resource`).  The assignment's compulsory task list
  only requires FIFO and SPT; EDD appears only in the *possible research
  questions* and as an *example* start solution in Part 3.  With the TWK
  rule and one common k, EDD would just sort jobs by total work - a
  different rule under a misleading name.  CLAUDE.md planned `due_dates.py`
  for this; it was deliberately left out.  If the lecturer wants EDD, adding
  a due-date generator plus one entry in `dispatching.RULES` is small.

### D2 (2026-11-27) Only one single-solution metaheuristic: Simulated Annealing
- **Alternatives:** Tabu Search (planned as `tabu.py` in CLAUDE.md), Great Deluge, Threshold Accepting.
- **Why:** the assignment asks for "a single solution-based metaheuristic".
  SA reuses the same neighbourhoods as the local search, has few
  parameters, and its acceptance rule is easy to explain (lecture VL05).

### D3 (2026-11-27) Instance stored as two numpy arrays `proc[j,k]`, `mach[j,k]`
- **Alternatives:** object per job/operation/machine.
- **Why:** all benchmarks are rectangular (every job has one operation per
  machine; checked for all 81 files).  Arrays are compact, make lower bounds
  and statistics one-line numpy expressions, and are easy to explain.
  Machines are available from time 0 with capacity 1 (the format has no
  other availability data); this is explicit in `Instance.machine_available_from`.
  Jagged instances are rejected with a clear error.

### D4 (2026-11-27) One schedule representation for all algorithms
- **Decision:** a schedule is the array `start[j,k]`; end times, machine
  sequences, makespan and plots are derived from it.
- **Why:** validation (`validate.py`), objectives (`objectives.py`) and
  plots (`viz.py`) are written once and used by every algorithm, which is
  what the "central coordination of solution evaluation" requirement asks.

### D5 (2026-11-27) Operation-based encoding + decoder for LS, SA and GA
- **Decision:** solutions of the improvement methods are sequences in which
  every job id appears n_ops times (lecture VL06, slide 52).  The decoder
  turns any such sequence into a feasible schedule.
- **Alternatives:** machine-based encoding (one permutation per machine),
  random keys, binary encoding (VL06 slide 58 shows that bit mutation
  produces invalid sequences).
- **Why:** feasibility is guaranteed by construction: precedence holds
  because operations of a job are decoded in order; machine overlaps are
  impossible because the decoder only uses idle machine time.  Therefore no
  move, crossover or mutation ever needs a repair step.  Machine-based
  encodings can create cyclic (infeasible) orders and need repair or
  checking.  Drawback: many sequences decode to the same schedule
  (redundancy, plateaus) - visible in the LS results with adjacent swaps.

### D6 (2026-11-27) Decoder with gap filling ("insertion") as default
- **Decision:** an operation is placed into the earliest idle gap of its
  machine that starts after its job predecessor ends and is long enough;
  otherwise it is appended.  A pure append ("semi-active") mode is kept as
  an option.
- **Why:** this is how the lecture decodes sequences: VL06 slides 54-57 give
  makespan 17 for (1,1,1,2,2,2,3,3,3) and 14 for (3,3,3,1,2,1,2,1,2), which
  is only reproduced with gap filling (append decoding gives 28 and 25).  Both values are unit tests.  Gap filling is never worse
  than appending for the same sequence (also tested).
  Cost: O(N * n_jobs) instead of O(N) per decoding.

### D7 (2026-11-27) FIFO/SPT as Giffler-Thompson style dispatching
- **Decision:** at every step only operations competing for the machine that
  can finish first (the conflict set) are eligible; the rule picks one of them.
  FIFO = earliest arrival at the machine (release time of the operation =
  end of its job predecessor), ties by job id.  SPT = shortest duration,
  ties by FIFO.
- **Alternatives:** apply the rule to all next operations regardless of time.
- **Why:** without the conflict set, SPT would prefer a short operation that
  can only start much later and leave machines idle; the conflict set gives
  active schedules (standard textbook approach).  The dispatch order is
  also returned as an operation sequence -> start solution for LS/SA/GA.
- **Interpretation note:** "FIFO" in a job shop has several readings; ours
  is "first to arrive in the machine queue is served first".

### D8 (2026-11-27) CSP: start-time variables, interval domains, B&B
- **Decision:** variables = operation start times; domain = [est, lst]
  derived from the horizon H; constraints = precedence ("sequential"),
  machine disjunction ("serialized") and C_max <= H (lecture VL04 slides
  42-48).  Depth-first backtracking assigns each chosen operation the
  smallest consistent start time; forward checking prunes when a domain
  becomes empty; a machine-load check adds propagation.  After every
  solution H := C_max - 1 (branch & bound).
- **Alternatives:** enumerate every integer start time as a value (huge
  domains, hopeless); a general CSP library (forbidden).
- **Why:** smallest-value assignment is enough because some optimal schedule
  is left-justified; branching on the Giffler-Thompson conflict set keeps
  the search complete while the tree is far smaller ("all" branching option
  shows the difference).  Status OPTIMAL is only reported when the complete
  tree was searched or the trivial lower bound is reached; otherwise
  FEASIBLE / NO_SOLUTION / INFEASIBLE.

### D9 (2026-11-27) Fair comparison by evaluation budget
- **Decision:** LS, SA and GA get the same budget of objective evaluations
  (decodings), 50 000 in the main experiment.  Runtime is recorded too.
- **Why:** CLAUDE.md requires it, and it measures search efficiency
  independent of how fast our Python code is.  LS may stop earlier (no
  improvement for 5 000 evaluations); SA's automatic T0 calibration walk
  (D16) is paid from its budget (typically ~100 evaluations with insert
  moves, up to 2 000 with adjacent swaps); the GA only runs complete
  generations so up to pop_size - elite - 1 evaluations can stay unused.

### D10 (2026-11-27) SA start temperature calibrated automatically
- **Decision:** `t0: auto` sets T0 so that an average worsening move is
  accepted with probability p0 = 0.5 (T0 = -mean(delta+) / ln p0).
  Geometric cooling T := alpha * T every `steps_per_temp` evaluations.
- **Why:** makespans range from 55 (ft06) to several thousand (swv); a fixed
  T0 would mean very different behaviour per instance.  p0 is a parameter
  in the SA study.
- **Update:** the way the worsening moves are sampled was corrected on
  2026-11-30, see D15 (problem) and D16 (fix).

### D11 (2026-11-27) GA: POX + PPX crossover, swap + insert mutation
- **Decision:** two crossovers and two mutations are implemented so they can
  be compared (assignment: "implement and compare different crossover and
  mutation operators").  Tournament and roulette selection, elitism,
  generational replacement, optional FIFO/SPT seeding.
- **Why:** both crossovers preserve the job-id counts, so children are
  always valid -> no repair.  Roulette uses "windowing" weights
  (worst - f + 1) because raw 1/makespan gives almost equal weights.
- **Diversity measures:** fitness std/variance, number of distinct
  individuals, number of distinct makespans, mean Hamming distance to the best.

### D12 (2026-11-27) Instances for the main benchmark: ft06, ft10, abz7
- **Why:** small / medium / large by number of operations (36 / 100 / 300);
  ft06 has the optimum 55 given in the lecture, ft10 is a well-known hard
  10x10 instance, abz7 (20x15) is large but still allows 10 x 50 000
  evaluations in reasonable time.  The constructive heuristics are run on
  all 81 instances.  The 50x10 "swv" instances (500 ops) are the largest in
  the set; they are covered by the heuristic experiment and by a
  feasibility test for every solver, but not by the 10-run main benchmark.

### D13 (2026-11-27) Environment
- `environment.yml` (conda, required by the assignment) and
  `requirements.txt` (pip).  Development and all reported runs used a
  Python 3.15 virtual environment with numpy 2.5.5, matplotlib 3.11.2,
  PyYAML 6.0.4, pytest 9.2.0 because conda was not installed on the
  development machine.  **The conda environment file itself has not been
  tested** - one team member should run `conda env create -f environment.yml`
  and `pytest` once.

### D14 (2026-11-27) Figure conventions (readability pass)
- **Decision:** every figure has a title that states the question, a grey
  reading hint ("lower is better", what a band/box means) and readable
  configuration names (`DISPLAY` in `experiments/analyze.py`; the short
  labels stay in the CSVs).  CSP study charts are horizontal dot plots
  coloured by how the search ended (proven optimal / time limit / first
  solution); node counts use a logarithmic axis, and an extreme makespan
  (no conflict-set branching) is drawn "off scale" with its value.  The CSP
  incumbent chart uses a logarithmic time axis and each curve stops when
  its search stopped (before, ft06 was drawn up to 60 s although it was
  proven optimal after ~1 ms).  GA diversity is shown as "% of sequence
  positions that differ from the best individual" instead of "distinct
  individuals", because distinct individuals stayed at ~95-99 % in every
  configuration and therefore could not separate them.
- **Alternatives:** keep the old figures and explain them in text only;
  add new figure types.  Rejected: the old charts hid the CSP status and
  squashed differences; no new experiment was needed.
- **Why:** figures must be understandable without reading the code.
  Explanations of every figure: `docs/figures_guide.md`.

### D15 (2026-11-27) Known weakness of the automatic SA start temperature  -> resolved by D16
- **Observation (at the time not changed):** T0 (D10) is estimated from 100 random
  neighbours of the start solution.  From the poor SPT start most
  neighbours are improvements or neutral; on ft10 only ~5-8 of 100 are
  worse, on ft06/abz7 often 0-4.  T0 therefore rests on very few samples
  and varies a lot between seeds (abz7: 1.4 to 56.3; when no worse
  neighbour is found the code falls back to mean delta = 1, i.e. T0 = 1.44).
- **Consequence:** "p0 = 0.2 / 0.5 / 0.8" in the SA study does not set the
  real acceptance rate precisely.  SA still gave the best results in the
  main benchmark, but the report should mention this limitation.  A fix
  would be to calibrate T0 on random walks / random solutions or to use
  more samples - not done, to avoid re-running all SA experiments.

### D16 (2026-11-30) SA start temperature from a random walk; all SA runs repeated
- **Problem (D15, confirmed in the audit):** T0 came from 100 neighbours of
  the start solution.
  - In `sa_study` "a0.95/adj" not one of the 100 adjacent-swap neighbours
    of the SPT start was worse, in any of the 10 runs (ft10 has a plateau
    there).  T0 silently fell back to 1.44.  That configuration was
    therefore almost a hill climber, and the neighbourhood comparison was
    confounded.
  - abz7 seed 7 had the same fallback.
  - Elsewhere T0 rested on 0-10 samples (abz7: 1.4 to 56.3).
  - So `t0_accept` (p0) did not control the start acceptance rate as described.
- **Decision:** `auto_t0` now makes a random walk from the start solution and
  accepts every move.  It stops once `t0_worse_samples` = 20 worsening steps
  were seen, or after `t0_max_steps` = 2 000 steps (and at most 10 % of the
  budget).  Then T0 = -mean(delta+) / ln(p0) as before.  The walk is paid
  from the evaluation budget.  SA then starts from the start solution as
  before.  `info` now records `t0_worse_found` and `t0_walk_steps`.
- **Alternatives:** more neighbour samples of the start (does not help on a
  plateau: all neighbours are equal); calibrating on random solutions (T0
  would then describe a different region than where SA starts); a fixed T0
  per instance (manual tuning per instance, which D10 wanted to avoid).
- **Why a walk:** it leaves plateaus, needs no extra parameters except the
  sample count, and is a common way to calibrate SA.  In a pre-check (seeds
  1-10, ft06/ft10/abz7, all three neighbourhoods) it always found worsening
  steps:
  - insert and swap need about 60-190 steps;
  - adjacent swap needs about 500-5 000 steps, hence the cap.
- **Consequence - re-run:**
  - Old results are archived in `results/archive/2026-11-30_before_sa_t0_fix/`.
  - `sa_study` (80 runs) was re-run completely.
  - Of `main`, only the 30 SA runs were re-run (`run.py --only SA`, D19).
  - Every re-run run is feasible.  The baseline of `sa_study` is identical
    to the SA of `main` (same seeds and settings), as expected.
- **Effect** (mean makespan, old -> new):

  | Run | Old mean | New mean | New T0 | Old T0 |
  |---|---|---|---|---|
  | main ft06 | 55 | 55 | 4.3-10.7 | 2.9-7.9 |
  | main ft10 | 974.5 | 968.4 | 46.7-88.7 | 49.8-97.5 |
  | main abz7 | 715.0 | 722.2 | 26.7-40.5 | 1.4-56.3 |
  | sa_study adjacent swap | 1023.4 | 1041.2 | 34-82 | 1.44 in every run |

  The other study settings changed by -6 to +16.  The overall picture (SA
  best in `main`; alpha 0.99 and adjacent swap clearly worse) is unchanged.
  On abz7, however, GA now leads SA until ~19 000 evaluations (before:
  ~5 000), and the hot-start setting (p0 = 0.8) is now the third-worst
  instead of among the best.
- **Lesson for the report:** a parameter that is "set automatically" must be
  checked to behave as described.  The fallback value hid the problem.

### D17 (2026-11-30) Rank tests for the 10-run comparisons
- **Decision:** `analyze.py` writes `results/<exp>/tests.csv|.md`.  The test
  is the two-sided Mann-Whitney U test (normal approximation with tie and
  continuity correction).
  - In `main` it compares every pair of LS/SA/GA per instance.
  - In the studies it compares every configuration against the baseline.
  - Holm correction is applied within each experiment and instance.
  - Effect size: P(A better than B) (Vargha-Delaney A).
- **Alternatives:** no tests (descriptive only); t-test; scipy.
- **Why:**
  - Several study differences are smaller than the run-to-run spread, and
    without a test the report could over-interpret them.
  - With 10 runs and discrete, skewed makespans a rank test is more
    appropriate than a t-test.
  - Runs with the same seed are not paired across algorithms, so the test is unpaired.
  - About 25 lines of numpy avoid a new dependency (scipy is not installed
    in our environment).
  - Checked by hand-computed examples in `tests/test_experiments.py`.
- **Limitation:** no correction across experiments; "not significant"
  means "not resolvable with 10 runs", not "equal".

### D18 (2026-11-30) No standard deviation for single runs
- **Decision:** for deterministic methods (one run) `std` and `variance`
  are left empty in `summary.csv` (before: 0.0).
- **Why:** a single value has no spread.  Writing 0.0 suggested "perfectly
  stable", which is not a measured property of FIFO, SPT or CSP.

### D19 (2026-11-30) Partial re-runs with `run.py --only`
- **Decision:** `run.py --only LABEL ...` re-runs only the listed
  algorithms of a config and merges them into the existing
  `runs.csv`/histories/schedules.  `meta.json` records the re-run.
- **Why:** after the SA fix (D16) only SA had to be repeated.  Re-running
  all of `main` would also have repeated the time-limited CSP runs, whose
  result depends on machine speed, and would have replaced data that was
  not affected by the fix.

### D20 (2026-11-30) Robustness fixes from the final audit (no effect on stored results)
- **Single-job instances:** LS, SA and GA crashed: there is no move that
  changes the only possible sequence.  They now decode the sequence and
  stop (`stop_reason = "single_job"`).
- **Move sampling:** `random_move` gave up with an error after 1 000
  rejected draws.  It now falls back to choosing uniformly among all
  non-trivial moves.  The fallback is only reached when almost no move
  exists, so the random numbers of all stored runs are unchanged.
- **Insert neighbourhood enumeration** (`all_moves`) no longer lists moves
  inside a block of the same job (they do not change the sequence).  Only
  "best improvement" with insert moves uses this, and no stored run does.
- **Local search, best improvement:** when the budget ends in the middle of
  a neighbourhood, the stop reason is now `max_evals` instead of
  `local_optimum` (which was not proven).
- **SA:** `t0_accept` must be in (0, 1) and a numeric `t0` must be > 0
  (before: division by zero / log error); acceptance guards against T
  underflowing to 0.
- **Input:** a job without operations is rejected with a clear error.
- **Tests:** `tests/test_robustness.py` covers all of the above, plus the
  validator against an independent pairwise check and the CSP against
  brute force for every setting combination.
