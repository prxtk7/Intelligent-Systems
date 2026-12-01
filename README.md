# Job Shop Scheduling - Intelligent Systems assignment (Uni Oldenburg, WiSe 2026/27)

Python implementation of the five compulsory parts of the assignment:

| Part | What | Module |
|---|---|---|
| 1 | JSON loading, problem model, schedule, validation, objectives, Gantt charts, FIFO and SPT | `jssp/io.py`, `model.py`, `schedule.py`, `validate.py`, `objectives.py`, `viz.py`, `algorithms/dispatching.py` |
| 2 | Constraint satisfaction: backtracking + forward checking + branch & bound | `algorithms/csp.py` |
| 3 | Hill climbing with swap / adjacent-swap / insert neighbourhoods | `algorithms/local_search.py`, `algorithms/neighborhoods.py` |
| 4 | Simulated annealing | `algorithms/sa.py` |
| 5 | Genetic algorithm (POX/PPX crossover, swap/insert mutation, tournament/roulette, elitism) | `algorithms/ga.py`, `algorithms/ga_operators.py` |

The optional Part 6 is not implemented.  All algorithms are written from
scratch; only numpy, matplotlib, PyYAML and pytest are used (the rank tests
in the analysis are also written by hand, no scipy needed).

Status (2026-11-30): Parts 1-5 are implemented, tested and benchmarked.
Still open: the written documentation (30-35 pages); see
`docs/report_outline.md`.

## Installation

Conda (as required by the assignment):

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
pytest -q          # 119 tests, about 20 s
```

Note: all reported runs used a Python venv (Python 3.15, numpy 2.5.5,
matplotlib 3.11.2, PyYAML 6.0.4, pytest 9.2.0).  `environment.yml` has not
yet been tested with conda (decision D13) - one team member should run
`conda env create -f environment.yml` and `pytest -q` once.

## Benchmark data

The 81 benchmark files from `benchmark_problems.zip` are in
`data/benchmarks/` (format description: `data/benchmarks/README.txt`).
Instances can be given by short name (`ft06`) or by path.  Other files in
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

Algorithm names: `fifo`, `spt`, `csp`, `ls`, `sa`, `ga`.  `--set` overrides
any parameter (see the `DEFAULTS` dict at the top of each algorithm module).
The output shows status, makespan, feasibility check and statistics.

## Running the experiments

```bash
python experiments/run.py experiments/configs/main.yaml          # one experiment
python experiments/run.py experiments/configs/heuristics_all.yaml experiments/configs/main.yaml experiments/configs/csp_study.yaml experiments/configs/ls_study.yaml experiments/configs/sa_study.yaml experiments/configs/ga_study.yaml   # everything
python experiments/run.py experiments/configs/main.yaml --quick  # 2 seeds, tiny budgets (smoke test)
python experiments/run.py experiments/configs/main.yaml --only SA   # re-run one algorithm, keep the rest
python experiments/analyze.py                                    # tables + tests + figures for all results
```

Approximate run times on one laptop core (from `meta.json`): heuristics_all < 1 min, main
~10 min (CSP has a 60 s limit per instance), csp_study ~6 min, ls_study
~1 min, sa_study ~8 min, ga_study ~11 min.

Reproducibility: re-running a config reproduces every makespan exactly,
except for CSP runs that hit the time limit - how far a time-limited
search gets depends on the speed of the machine (marked "time limit" /
FEASIBLE in the tables).

| Config | Content |
|---|---|
| `heuristics_all.yaml` | FIFO and SPT on all 81 instances |
| `main.yaml` | all six algorithms on ft06 (small), ft10 (medium), abz7 (large); 10 seeded runs for LS/SA/GA, equal budget of 50 000 evaluations |
| `csp_study.yaml` | CSP value ordering / propagation / branching / warm start (ft06, la01, ft10) |
| `ls_study.yaml` | neighbourhood x acceptance x start solution (ft10, 10 runs each) |
| `sa_study.yaml` | cooling rate, start temperature, neighbourhood, start solution (ft10, 10 runs each) |
| `ga_study.yaml` | operators, selection, population size, elitism, mutation rate, seeding (ft10, 10 runs each) |

## Where results go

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
  analyze.py          CSV -> summary tables + figures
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
  interim_presentation.pptx         interim talk (07.12.2026), Parts 1-3, Oldenburg template
  interim_presentation_script.md    speaker script with timing and plain-language terms
```

## Notes

* Objective: makespan.  EDD and tardiness are not implemented because the
  benchmark files contain no due dates (see `docs/decisions.md`, D1).
* Results are reproducible: every stochastic run uses
  `numpy.random.default_rng(seed)` with the seed stored in `runs.csv`.
  Runtimes naturally vary between machines.
