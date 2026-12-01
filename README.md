# Job Shop Scheduling - Intelligent Systems assignment (University of Oldenburg, Winter Semester 2026/27)

A Python implementation and benchmark study of six methods for the Job Shop
Scheduling Problem (JSSP): two dispatching rules (FIFO, SPT), an exact
constraint-satisfaction search, hill climbing, simulated annealing and a
genetic algorithm. All methods are written from scratch, share one problem
model and one schedule checker, and are compared on the 81 benchmark
instances supplied with the assignment.

**Status (2026-12-01):** the five compulsory parts are implemented, tested
and benchmarked. The written documentation (30-35 pages) is still open; its
outline is in `docs/report_outline.md`. The optional Part 6 is not
implemented.

## The problem

A job shop has `n` jobs and `m` machines. Each job is a fixed sequence of
operations; each operation needs one specific machine for a fixed time. A
schedule assigns a start time to every operation such that

1. every operation is scheduled exactly once,
2. the operations of a job run in their given order, and
3. no machine processes two operations at the same time.

The goal used throughout this project is to minimise the **makespan**: the
time at which the last operation finishes.

**Why it is hard.** The constraints are simple, but the number of possible
machine orders grows as (n!)^m. Small changes in the order on one machine
can delay other machines through the job sequences. The JSSP is NP-hard,
so exact methods only work for small instances, and larger instances need
heuristics.

**Why it is studied here.** The assignment asks for one system in which
constructive rules, exact search, local search and metaheuristics can be
plugged in, run on the same instances and compared fairly. The focus is on
the questions in the assignment: how much each approach gains, at what
cost, and why.

## Implemented methods

| Part | Method | Idea | Module |
|---|---|---|---|
| 1 | FIFO, SPT | Build one schedule step by step (Giffler-Thompson conflict set). FIFO picks the operation that has waited longest, SPT the shortest one. | `algorithms/dispatching.py` |
| 2 | Constraint satisfaction (CSP) | Start-time variables with [earliest, latest] domains; depth-first backtracking with forward checking and a machine-load check; branch & bound tightens the horizon after each solution. Reports "proven optimal" only if the search finished. | `algorithms/csp.py` |
| 3 | Hill climbing | Starts from a FIFO, SPT or random schedule and moves to a better neighbour (first or best improvement, optionally accepting equal moves) until no improvement is found or the budget is used. | `algorithms/local_search.py`, `algorithms/neighborhoods.py` |
| 4 | Simulated annealing (SA) | Like hill climbing, but sometimes accepts worse neighbours (Metropolis rule) with geometric cooling. The start temperature is calibrated from a short random walk. | `algorithms/sa.py` |
| 5 | Genetic algorithm (GA) | Population of sequences; POX or PPX crossover, swap or insert mutation, tournament or roulette selection, elitism, optional FIFO/SPT seeding. | `algorithms/ga.py`, `algorithms/ga_operators.py` |

**Shared building blocks** (Part 1):

* `jssp/io.py`, `model.py`: JSON loading into numpy arrays `proc[j,k]`,
  `mach[j,k]`; lower bound LB = max(longest job, most loaded machine).
* `encoding.py`, `decoder.py`: hill climbing, SA and the GA search over an
  operation-based sequence (a permutation of job ids with repetition). The
  decoder turns any sequence into a feasible schedule, by default filling
  idle gaps on the machines. One decoding counts as one evaluation.
* `validate.py`: an independent checker for the three hard constraints.
  Every run in every experiment and every solver test is checked with it.
* `objectives.py`: makespan, machine utilisation, idle time, flow time.
* `viz.py`: Gantt charts, convergence, bar and box plots.
* `algorithms/registry.py`: name -> solver, so new methods plug in without
  changes elsewhere.

Not implemented:

* EDD and tardiness, because the benchmark files contain no due dates
  (`docs/decisions.md`, D1).
* Tabu search, because the assignment asks for one single-solution
  metaheuristic and SA was chosen (D2).

Only numpy, matplotlib, PyYAML and pytest are used. No optimisation,
metaheuristic or constraint-solver libraries are used. The rank tests in the
analysis are also implemented by hand, so scipy is not needed.

## Main findings

All numbers below come from `results/*/summary.md` and `results/*/tests.md`.
Rank tests are two-sided Mann-Whitney U tests, Holm-corrected. Interpretation
and limits are discussed in `docs/experiments.md`.

**Main benchmark.** All methods on a small, a medium and a large instance.
LS, SA and GA each had 10 seeded runs with the same budget of 50 000
evaluations; the CSP had a 60 s time limit. Mean values, with the range in
brackets:

| Instance (jobs x machines) | LB | FIFO | SPT | CSP | Hill climbing | SA | GA |
|---|---|---|---|---|---|---|---|
| ft06 (6x6) | 47 | 65 | 94 | **55, proven optimal** | 61.6 (59-65) | 55.0 (55-55) | 55.0 (55-55) |
| ft10 (10x10) | 655 | 1 184 | 1 429 | 1 041, not proven | 1 109.1 (1 036-1 192) | 968.4 (953-987) | 1 000.2 (958-1 041) |
| abz7 (20x15) | 556 | 803 | 1 099 | 844, not proven | 906.2 (855-951) | 722.2 (711-736) | 756.0 (729-772) |

* SA and GA beat the dispatching rules, the time-limited CSP and hill
  climbing on ft10 and abz7. Hill climbing is significantly worse than SA
  and GA on all three instances.
* SA ends better than the GA on ft10 and abz7 (both significant). The GA is
  ahead early; SA overtakes at about 23 000 (ft10) and 19 000 (abz7)
  evaluations. This ranking therefore depends on the budget.
* Hill climbing started from SPT ends worse than plain FIFO on abz7
  (906.2 vs 803): the start solution and getting stuck matter.

**Part 1 - FIFO vs SPT (all 81 instances).**

* FIFO gives the shorter makespan on 80 of 81 instances (SPT wins only on
  orb08).
* FIFO reaches the lower bound, so it is provably optimal, on la06, la12 and
  la14.
* Each run takes at most about 0.01 s.
* The gap to the lower bound depends more on instance shape than size: it is
  small when there are many more jobs than machines, and large for square
  instances.

**Part 2 - CSP.**

* ft06 is proven optimal (55) in 358 search nodes, and la01 (666) in
  0.06 s.
* ft10 and abz7 are not proven within 60 s.
* The machine-load check matters most: on ft06 the proof needs 358 nodes
  with it, 21 307 with forward checking only and 371 399 with no
  propagation.

**Part 3 - Hill climbing (ft10, 10 runs per setting).**

* Allowing moves to equally good neighbours ("sideways") improves the mean
  from 1 109.1 to 994.2 with insert moves.
* With adjacent swaps and strict acceptance, no run improved on the SPT
  start (1 429). All its adjacent-swap neighbours have the same makespan,
  so the search is stuck on a plateau.

**Parts 4-5 - Parameter studies (ft10, 10 runs per setting).**

* SA: only slow cooling (alpha 0.99) and the adjacent-swap neighbourhood
  are significantly worse than the baseline. The other cooling rates, start
  temperatures, moves and start solutions could not be told apart with 10
  runs.
* GA: none of the ten variants (operators, selection, population size,
  elitism, mutation rate, seeding) differs significantly from the baseline.

## Limitations and scope

* **Makespan only.** There are no due dates in the data, so there are no
  tardiness objectives.
* **Few instances for the metaheuristics.** The main comparison uses three
  instances. The parameter studies use ft10 only, one factor at a time,
  with 10 runs each, so small differences cannot be resolved. Results
  should not be read as a general ranking of SA vs GA.
* **Lower bound is not the optimum.** Optimality is proven only for ft06,
  la01 and the three FIFO schedules that reach the LB. For the other
  instances, the gap to the LB overstates the distance to the optimum.
* **CSP results depend on machine speed.** Time-limited CSP values are
  snapshots; runs that hit the limit may reach a different value on
  another computer.
* **Runtime.** All runs are pure Python on one laptop core, so seconds are
  only a rough measure. LS, SA and GA are compared by number of
  evaluations.
* **Environment.** All reported runs used a pip/venv setup (Python 3.15.2,
  numpy 2.5.5). `environment.yml` has not yet been tested with conda (D13).

## Installation

Conda (as required by the assignment; not yet tested, see above):

```bash
conda env create -f environment.yml
conda activate jssp
```

or pip / venv:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

Check the installation:

```bash
pytest -q          # 119 tests, about 20-30 s
```

The tests check, among other things:

* every solver's output with the validator;
* the validator against an independent pairwise check;
* the CSP against brute-force enumeration on small random instances;
* edge cases such as single-job instances;
* seed reproducibility.

## Benchmark data

The 81 benchmark files from `benchmark_problems.zip` are in
`data/benchmarks/` (format description: `data/benchmarks/README.txt`).
Instances can be given by short name (`ft06`) or by path. Other files in
the same JSON format can be used by passing their path.

## Running a single algorithm

```bash
python -m jssp.cli --list                                  # instances + default parameters
python -m jssp.cli ft06 fifo --gantt ft06_fifo.png
python -m jssp.cli ft06 csp --set time_limit_s=10
python -m jssp.cli ft10 ls --seed 1 --set neighborhood=insert acceptance=equal
python -m jssp.cli ft10 sa --seed 1 --set max_evals=50000 alpha=0.95 --plot-history sa.png
python -m jssp.cli ft10 ga --seed 1 --set pop_size=50 crossover=ppx --gantt ga.png
```

* Algorithm names: `fifo`, `spt`, `csp`, `ls`, `sa`, `ga`.
* `--set` overrides any parameter. The available parameters are in the
  `DEFAULTS` dict at the top of each algorithm module.
* The output shows the status (e.g. `OPTIMAL` or `FEASIBLE`), makespan,
  feasibility check and schedule statistics.

## Reproducing the experiments

```bash
python experiments/run.py experiments/configs/main.yaml          # one experiment
python experiments/run.py experiments/configs/heuristics_all.yaml experiments/configs/main.yaml experiments/configs/csp_study.yaml experiments/configs/ls_study.yaml experiments/configs/sa_study.yaml experiments/configs/ga_study.yaml   # everything
python experiments/run.py experiments/configs/main.yaml --quick  # 2 seeds, tiny budgets (smoke test)
python experiments/run.py experiments/configs/main.yaml --only SA   # re-run one algorithm, keep the rest
python experiments/analyze.py                                    # tables + tests + figures for all results
```

| Config | Content | Approx. run time |
|---|---|---|
| `heuristics_all.yaml` | FIFO and SPT on all 81 instances | < 1 min |
| `main.yaml` | all six methods on ft06, ft10, abz7; 10 seeded runs for LS/SA/GA, equal budget of 50 000 evaluations; CSP 60 s limit | ~10 min |
| `csp_study.yaml` | CSP value ordering / propagation / branching / warm start (ft06, la01, ft10) | ~6 min |
| `ls_study.yaml` | neighbourhood x acceptance x start solution (ft10, 10 runs each) | ~1 min |
| `sa_study.yaml` | cooling rate, start temperature, neighbourhood, start solution (ft10, 10 runs each) | ~8 min |
| `ga_study.yaml` | operators, selection, population size, elitism, mutation rate, seeding (ft10, 10 runs each) | ~11 min |

The run times were measured on one laptop core (recorded in `meta.json`).

**Reproducibility.**

* Every stochastic run uses `numpy.random.default_rng(seed)`. The seeds are
  listed in the configs and stored in `runs.csv`.
* Re-running a config reproduces every makespan exactly, except CSP runs
  that hit the time limit (marked FEASIBLE / "time limit" in the tables).
* Runtimes vary between machines.

## Exploring the results

```
results/<experiment>/runs.csv          one row per run (seed, status, makespan, runtime, evaluations, statistics, parameters)
results/<experiment>/summary.csv|.md   min / max / mean / median / std / variance per instance and algorithm
results/<experiment>/tests.csv|.md     Mann-Whitney U tests (Holm-corrected) for the 10-run comparisons
results/<experiment>/histories/*.csv   convergence history of every run
results/<experiment>/schedules/*.csv   best schedule per instance and algorithm
results/<experiment>/meta.json         config, date, Python/numpy versions, machine
results/figures/<experiment>/*.png     figures (Gantt charts in figures/main/gantt/)
results/experiment_log.txt             console log of the runs
results/archive/                       superseded results, kept for transparency (see README.txt inside)
```

`results/archive/` holds the SA results from before the start-temperature
correction (D16). They are kept for comparison only and are not used in
any of the numbers above.

Suggested reading order:

1. `results/main/summary.md` and the Gantt charts in
   `results/figures/main/gantt/`.
2. `docs/figures_guide.md`, which explains how to read every figure.
3. `docs/experiments.md`, for the full methodology, the results per part
   and what they do and do not show.
4. `docs/algorithms.md`, for how each method works, in plain language
   first and then in detail.
5. `docs/decisions.md`, for each design choice, the alternatives and the
   reasons.

## Project structure

```
jssp/
  model.py            Instance (numpy arrays proc[j,k], mach[j,k]), lower bound
  io.py               JSON loading
  schedule.py         Schedule (start times) - shared by all algorithms
  encoding.py         operation-based sequence (permutation with repetition)
  decoder.py          sequence -> feasible schedule (gap filling or append)
  validate.py         hard-constraint checker
  objectives.py       makespan, utilisation, idle time, flow time
  viz.py              Gantt, convergence, bar and box plots
  cli.py              command line for single runs
  algorithms/
    base.py           Result object, status constants, solver interface
    registry.py       name -> solver (plug-and-play)
    dispatching.py    FIFO, SPT
    csp.py            CSP solver
    neighborhoods.py  swap, adjacent swap, insert
    local_search.py   hill climbing
    sa.py             simulated annealing
    ga.py, ga_operators.py   genetic algorithm
    common.py         start-solution and single-job helpers
experiments/
  configs/*.yaml      experiment definitions (seeds listed explicitly)
  run.py              config -> CSV
  analyze.py          CSV -> summary tables, rank tests, figures
tests/                pytest suite (validator-based feasibility checks for every solver)
docs/
  algorithms.md       how the code works: plain-language idea + details for every part
  experiments.md      experiment methodology, results, statistics, limitations, reproducibility
  decisions.md        design decisions (what / alternatives / why)
  report_outline.md   outline for the written documentation
  figures_guide.md    how to read every figure + what the data shows
  figures_for_presentation.md   key figures with captions and talking points
  assignment.md       text of the assignment sheet
presentation/
  interim_presentation.pptx         interim talk (07.12.2026), Parts 1-3
  interim_presentation_script.md    speaker script with timing
```
