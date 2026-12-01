# Experiments: methodology, results and limitations

This file explains how the experiments were set up, what the data shows,
and what it does **not** show. All numbers are copied from files written by
the code:
* `results/<experiment>/summary.csv` / `summary.md` (descriptive statistics);
* `results/<experiment>/tests.csv` / `tests.md` (rank tests);
* `results/<experiment>/runs.csv` (one row per run).

If a number here and a CSV ever disagree, the CSV is right. Re-create the
tables with `python experiments/analyze.py`.

How the code works: `docs/algorithms.md`. How to read each figure:
`docs/figures_guide.md`. Reasons for the decisions: `docs/decisions.md`.

---

## 1. Setup

### 1.1 Instances

| Name | Jobs × machines | Operations | Lower bound (LB) | Known optimum | Role |
|---|---|---|---|---|---|
| ft06 | 6 × 6 | 36 | 47 | 55 (lecture; also proven by our CSP) | small |
| ft10 | 10 × 10 | 100 | 655 | not established in this project | medium |
| abz7 | 20 × 15 | 300 | 556 | not established in this project | large |
| la01 | 10 × 5 | 50 | 666 | 666 (proven by our CSP) | CSP study only |
| all 81 files | 6×6 … 50×10 | 36 … 500 | – | – | Part 1 only |

LB = max(longest job, most loaded machine). It is a guaranteed lower limit,
not the optimum. "Gap to LB" therefore over-states the distance to the
optimum. Literature best-known values are **not** used anywhere, because
none of them come from our own runs. If the report cites them, it must give
a source.

### 1.2 Experiments (configs in `experiments/configs/`)

| Config | Instances | What varies | Runs |
|---|---|---|---|
| `heuristics_all` | all 81 | FIFO, SPT | 1 each (deterministic) |
| `main` | ft06, ft10, abz7 | FIFO, SPT, CSP, LS, SA, GA | 1 for FIFO/SPT/CSP; 10 seeds for LS/SA/GA |
| `csp_study` | ft06, la01, ft10 | ordering, propagation, branching, warm start, first-solution mode | 1 each, 30 s limit |
| `ls_study` | ft10 | neighbourhood × acceptance × start solution, best-improvement | 10 seeds each |
| `sa_study` | ft10 | cooling rate alpha, start temperature p0, neighbourhood, start solution | 10 seeds each |
| `ga_study` | ft10 | crossover, mutation, selection, population size, elitism, mutation rate, seeding | 10 seeds each |

Settings used in `main`:
* **CSP**: Giffler–Thompson branching, min-slack ordering, full propagation,
  no warm start, 60 s limit.
* **LS**: insert moves, first improvement, strict acceptance, SPT start;
  stops after 5 000 evaluations without improvement or 50 000 in total.
* **SA**: insert moves, SPT start, automatic T0 with p0 = 0.5, alpha 0.95,
  500 evaluations per temperature level.
* **GA**: population 50, tournament k = 3, POX, p_c 0.9, insert mutation
  with p_m 0.3, 2 elites, FIFO+SPT seeding.
* The full parameter sets are stored in the `params` column of every row
  of `runs.csv`.

Study designs vary **one factor at a time** around a baseline, which is the
main-benchmark setting. Interactions between factors are therefore not
studied.

### 1.3 Fair comparison

LS, SA and GA get the same budget of **50 000 objective evaluations**. One
evaluation is one decoding of a sequence into a schedule (D9). The budget is
independent of how fast our Python code is.
* LS usually stops earlier: on ft10 after 5 315–11 423 evaluations, because
  5 000 evaluations in a row brought no improvement.
* SA pays for its start-temperature calibration out of the same budget.
* The GA runs only complete generations (49 970 evaluations with population 50).

The CSP is limited by time (60 s) instead, because a search node is not
comparable to a decoding. Runtimes are wall-clock seconds of pure Python on
one laptop core (`meta.json`). Compare them with each other, never as
absolute speed.

### 1.4 Seeds and reproducibility

* Every stochastic run uses `numpy.random.default_rng(seed)` with seeds
  1–10. The seeds are listed in each YAML file and stored in `runs.csv`.
* During the audit (2026-11-30), runs from every experiment were re-executed
  from their stored parameters and seeds. Makespans and evaluation counts
  were identical.
* Exception: CSP runs that hit the time limit. How many nodes fit into 30 s
  or 60 s depends on the machine. For example, ft06 "all-branching" reached
  the same makespan 106 but explored 8.0 M instead of 11.6 M nodes.
* Every run's schedule was checked by the validator. All 578 runs in
  `results/*/runs.csv` are feasible, and no makespan is below the lower bound.

### 1.5 Statistics

* **Descriptive** (per instance and configuration, `summary.csv`): best
  (min), worst (max), mean, median, sample standard deviation and sample
  variance (ddof = 1), gap of best and mean to the LB, mean and max
  runtime, and mean evaluations.
* Deterministic methods have a single run. For them std and variance are
  left **empty**: a single value has no spread. They are not 0.
* **Rank tests** (`tests.csv`, D17): two-sided Mann–Whitney U test on the
  final makespans.
  - In `main`: every pair of LS/SA/GA per instance.
  - In the studies: every configuration against the baseline.
  - p-values are Holm-corrected within each family (one experiment and
    instance), because many comparisons are made on the same data.
  - The effect size "P(A better than B)" (Vargha–Delaney A) is the chance
    that a random run of A beats a random run of B. 0.5 means no difference.
* Why this test:
  - Only 10 runs per configuration.
  - The makespans are discrete and skewed.
  - Runs of different algorithms with the same seed are not paired.
  - With 10 vs 10 runs, even complete separation gives p ≈ 0.0002 before
    correction. A non-significant result means "no evidence of a difference
    with this sample size", not "equal".

---

## 2. Part 1 – FIFO and SPT on all 81 instances

**Results** (`results/heuristics_all/`)
* FIFO gives the shorter makespan on **80 of 81** instances. SPT is better
  only on orb08 (`fifo_vs_spt.json`).
* Mean gap to the LB: FIFO 47.8 % (median 49.1 %), SPT 81.9 % (median 85.2 %).
* Mean machine utilisation (busy time / makespan): FIFO 0.60, SPT 0.47.
* FIFO reaches the lower bound, and is therefore **provably optimal**, on
  la06, la12 and la14.
* The longest single run took 0.010 s.
* Mean gap to the LB by instance shape (number of instances in brackets):

  | Jobs × machines | FIFO | SPT |
  |---|---|---|
  | 10×5 (5), 15×5 (5), 20×5 (5), 30×10 (5) | 21.5 / 10.2 / 11.1 / 11.2 % | 56.9 / 48.4 / 40.7 / 56.2 % |
  | 50×10 (10) | 33.9 % | 56.9 % |
  | 15×10 (5), 20×10 (10) | 41.2 / 48.8 % | 94.1 / 81.7 % |
  | 6×6 (1), 10×10 (18), 15×15 (5), 20×20 (4) | 38.3 / 73.2 / 58.9 / 63.6 % | 100.0 / 101.8 / 101.0 / 107.0 % |
  | 20×15 (8) | 83.2 % | 112.6 % |

  The gap does not simply grow with the number of operations. It is small
  where there are many more jobs than machines (ratio ≥ 3) and large for
  square instances. This is the instance *shape*, not the size.

**Interpretation (to be argued in the report, not tested).**
* With many jobs per machine, the most loaded machine dominates the LB, and
  a busy machine is easy to keep busy. The LB is then tight.
* With square instances, the LB is weak, so the gap says little about the
  distance to the optimum.
* SPT probably postpones long operations, so jobs that contain them finish
  late.

**Cannot conclude:** that FIFO is "better than SPT" for job shops in general.
This holds only for these 81 instances and for our specific FIFO definition
(D7).

## 3. Part 2 – CSP

**Results** (`results/main/`, `results/csp_study/`)

| Instance | Makespan | Status | Time | Nodes |
|---|---|---|---|---|
| ft06 | 55 | proven optimal | 0.001 s | 358 |
| la01 (study, default settings) | 666 | proven optimal | 0.06 s | 9 184 |
| ft10 | 1 041 | not proven (60 s limit) | 60 s | 7.9 M |
| abz7 | 844 | not proven (60 s limit) | 60 s | 6.4 M |

* **Propagation** (ft06):
  - The proof needs 358 nodes with full propagation, 21 307 with forward
    checking only, and 371 399 with none.
  - On la01, only full propagation finished within 30 s. Forward checking
    and no propagation both stopped at 735.
* **Branching**: without the Giffler–Thompson conflict set ("all"), the
  search did not even prove ft06 within 30 s (best 106) and reached 1 951
  on la01 and 4 062 on ft10.
* **Ordering**:
  - On ft06, all four orderings prove 55. MWKR needs the fewest nodes (196).
  - On ft10 (30 s), SPT ordering reached 1 016, the others 1 045–1 058.
    All of them are unproven.
* **Correctness**: on random small instances, the CSP agrees with
  brute-force enumeration for every combination of settings
  (`tests/test_robustness.py`).

**Interpretation.**
* The machine-load check prunes most of the tree, and the conflict-set
  branching keeps the tree small while staying complete.
* Beyond ~50 operations, a proof within a minute is out of reach with this
  approach.

**Cannot conclude:**
* that 1 041 or 844 are optimal;
* which ordering is best for large instances (one run each, time-limited,
  machine-speed dependent).

## 4. Part 3 – Local search (hill climbing)

**Results** (`results/ls_study/`, ft10, 10 runs each, mean makespan)

| Neighbourhood | strict, SPT start | sideways allowed, SPT start |
|---|---|---|
| adjacent swap | 1 429.0 (no run improved at all) | 1 133.4 |
| swap | 1 040.2 | 995.0 |
| insert (main setting) | 1 109.1 | 994.2 |

* **Start solution**, insert/strict: SPT 1 109.1, FIFO 1 095.3, random 1 097.6.
  Insert/sideways from FIFO: 1 023.8.
* **Best improvement** with adjacent swaps stops immediately (1 429). All
  81 adjacent-swap neighbours of the SPT start have the same makespan: a
  plateau.
* **Main benchmark, mean of 10 runs**:
  - ft06: 61.6 (range 59–65; the optimum 55 was never reached).
  - ft10: 1 109.1.
  - abz7: 906.2, which is *worse than the FIFO schedule (803)*. LS starts
    from SPT (1 099).
* With insert moves, every run improved its start solution.
* **Rank tests vs insert/strict/SPT** (`results/ls_study/tests.md`):
  - Significantly better: swap/strict, swap/sideways, insert/sideways,
    insert/sideways/FIFO (p_holm ≤ 0.021).
  - Significantly worse: both adjacent-swap strict variants.
  - Not significant: adjacent/sideways and the FIFO/random starts with
    strict acceptance.

**Interpretation.**
* Makespan landscapes have large plateaus. Accepting equal moves lets the
  search cross them.
* With strict acceptance, the start matters less than the neighbourhood.

**Cannot conclude:** a ranking of swap vs insert under sideways acceptance
(995.0 vs 994.2), or of the start solutions (differences of ~10–15 with std ~30–50).

## 5. Part 4 – Simulated annealing

**Results** (`results/sa_study/`, ft10, 10 runs each; all SA numbers are
from the re-run after the start-temperature fix, D16)

| Setting | Mean | Median | Range | vs baseline (rank test) |
|---|---|---|---|---|
| baseline: alpha 0.95, p0 0.5, insert, SPT start | 968.4 | 966.0 | 953–987 | – |
| alpha 0.90 (faster cooling) | 979.3 | 972.5 | 948–1 029 | n.s. |
| alpha 0.99 (slower cooling) | 1 013.2 | 1 010.5 | 994–1 039 | worse, p_holm 0.001 |
| p0 0.2 (colder start) | 969.7 | 971.0 | 937–1 012 | n.s. |
| p0 0.8 (hotter start) | 983.7 | 980.5 | 965–1 007 | n.s. (p 0.049 before correction) |
| swap moves | 975.8 | 969.0 | 960–1 008 | n.s. |
| adjacent-swap moves | 1 041.2 | 1 030.0 | 998–1 117 | worse, p_holm 0.001 |
| random start | 975.8 | 981.5 | 951–1 001 | n.s. |

n.s. = not significant after Holm correction (`results/sa_study/tests.md`).

* The start temperature (T0) of the baseline ranged from 46.7 to 88.7 over
  the 10 seeds. The calibration walk always found 20 worsening steps within
  96–120 evaluations. With adjacent swaps it needed 1 108–2 000 steps and
  found 18–20 worsening steps.
* With alpha 0.99 and 500 evaluations per level, T only falls to about 37 %
  of T0 within the budget, so the search never "freezes".

**Interpretation.**
* The cooling speed must fit the budget.
* The smallest neighbourhood (adjacent swap) moves too slowly through the
  search space for this budget.
* Within a reasonable range (alpha 0.90–0.95, p0 0.2–0.8, insert or swap)
  SA is robust: the differences cannot be resolved with 10 runs.

**Cannot conclude:** an optimal alpha or p0; that SA is insensitive to these
settings on other instances.

**Note.** Before the fix the adjacent-swap setting ran with T0 = 1.44 in all
10 runs (mean 1 023.4) and was effectively a hill climber. That number is
archived and must not be used (D15, D16).

## 6. Part 5 – Genetic algorithm

**Results** (`results/ga_study/`, ft10, 10 runs each, mean makespan; baseline 1 000.2)

| Variant | Mean | Variant | Mean |
|---|---|---|---|
| PPX crossover | 991.7 | population 20 | 1 025.1 |
| swap mutation | 989.6 | population 100 | 984.3 |
| roulette selection | 989.2 | no elitism | 995.5 |
| tournament k = 5 | 995.1 | p_m 0.05 | 1 014.5 |
| no FIFO/SPT seeding | 996.9 | p_m 0.8 | 982.9 |

None of the ten variants differs significantly from the baseline after
Holm correction (`results/ga_study/tests.md`). The smallest raw p-value is
population 20 (worse, p = 0.031, p_holm 0.31). Ranges: baseline 958–1 041,
population 100 955–1 013, p_m 0.8 954–1 013.

**Interpretation (tentative).** A small population and a low mutation rate
lose diversity early (see the diversity figures). The operator choices
(POX/PPX, swap/insert, tournament/roulette) make little difference at this
budget.

**Cannot conclude:** an operator ranking, or anything for instances other
than ft10.

## 7. Main benchmark: all methods on a small, medium and large instance

**Results** (`results/main/summary.md`, `tests.md`; LS/SA/GA: 10 runs,
50 000 evaluations; CSP: 60 s)

| Instance | LB | FIFO | SPT | CSP | LS mean (range) | SA mean (range) | GA mean (range) |
|---|---|---|---|---|---|---|---|
| ft06 | 47 | 65 | 94 | **55 proven** | 61.6 (59–65) | 55.0 (55–55) | 55.0 (55–55) |
| ft10 | 655 | 1 184 | 1 429 | 1 041 (not proven) | 1 109.1 (1 036–1 192) | 968.4 (953–987) | 1 000.2 (958–1 041) |
| abz7 | 556 | 803 | 1 099 | 844 (not proven) | 906.2 (855–951) | 722.2 (711–736) | 756.0 (729–772) |

* **Rank tests** (Holm-corrected, three comparisons per instance):
  - LS is worse than SA and GA on all three instances (p_holm ≤ 0.0006).
  - SA is better than GA on ft10 (P(SA better) = 0.90, p_holm 0.003) and
    abz7 (0.975, p_holm 0.0006).
  - On ft06, SA and GA are identical (all 55).
* **Convergence** (mean best-so-far, `figures/main/<inst>_convergence.png`):

  | Instance | Method | after 1 000 | after 10 000 | after 30 000 | end |
  |---|---|---|---|---|---|
  | ft10 | GA | 1 035 | 1 010 | 1 000 | 1 000 |
  | ft10 | SA | 1 090 | 1 035 | 974 | 968 |
  | abz7 | GA | 780 | 764 | 759 | 756 |
  | abz7 | SA | 808 | 774 | 736 | 722 |

  - The GA is ahead early. SA overtakes at about 23 000 evaluations on ft10
    and 19 000 on abz7.
  - On ft06 the GA reaches 55 after a median of 338 evaluations, SA after 2 200.
  - LS stops after 5 000–11 000 evaluations on ft10.
* **Runtime per run** (one laptop core, mean):
  - FIFO and SPT: ≤ 0.002 s.
  - LS: 0.1–2.1 s.
  - SA: 1.2–15 s.
  - GA: 3.4–20 s.
  - CSP: 0.001 s on ft06, 60 s (the limit) on ft10 and abz7.

**Interpretation.**
* The two metaheuristics clearly beat the constructive rules, the
  time-limited CSP and plain hill climbing at this budget.
* The GA converges faster, while SA keeps improving as it cools.
* The ranking SA > GA therefore depends on the budget: at 10 000 evaluations
  the GA was ahead on both instances.
* LS started from SPT is worse than FIFO on abz7: the start solution and
  getting stuck dominate.

**Cannot conclude:**
* that SA is better than GA in general (two instances where they differ,
  one budget, one parameter setting each, parameters studied on ft10 only);
* how far any ft10/abz7 value is from the optimum (no proof);
* runtime rankings beyond "orders of magnitude".

---

## 8. Limitations and threats to validity

* **Few instances for the metaheuristic comparison.**
  - Three instances in the main benchmark.
  - Parameter studies on ft10 only, one factor at a time.
  - Parameters were not tuned per instance, and the defaults were partly
    chosen while looking at ft10 results.
* **10 runs per configuration.** Small differences cannot be resolved; see
  the rank tests. Many comparisons are made; Holm correction is applied per
  family but not across experiments.
* **Lower bound ≠ optimum.** Gaps to the LB overstate the distance to the
  optimum. Optimality is established only for ft06 (55), la01 (666) and the
  three FIFO schedules that reach the LB (la06, la12, la14).
* **CSP results depend on time and machine.** The 30/60 s limits are
  arbitrary. Unproven CSP values are snapshots.
* **Runtime.** Pure Python on one laptop; the SA re-run shared the machine
  with other work. Evaluation counts, not seconds, are the fair measure.
* **Budget only in evaluations.** One evaluation costs the same for LS, SA
  and GA (one decoding), but the GA has extra overhead per generation and
  the CSP is measured in nodes. Cross-family runtime comparisons are
  therefore rough.
* **Objective.** Makespan only. There are no due dates in the data, so no
  EDD or tardiness (D1).
* **Conda environment untested** (D13); all runs used a venv.

## 9. Changes made during the final audit (2026-11-30)

* **SA start temperature corrected and all SA runs repeated** (D15, D16).
  - Old results: `results/archive/2026-11-30_before_sa_t0_fix/`.
  - Only the SA rows of `main` were re-run (`run.py --only SA`); all other
    rows of `main` are the original 2026-11-27 runs.
* Robustness fixes without effect on any stored result (D20).
* Rank tests added, and single-run std left empty (D17, D18).
