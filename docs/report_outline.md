# Outline for the written documentation (30-35 pages, excluding appendix)

This is a skeleton only.  It points to the material produced by the code;
the analysis, interpretation and conclusions are for the team to write.
Page numbers are suggestions.  The assignment weights the **"why"** most;
`docs/decisions.md` lists each decision with alternatives and reasons.
Supporting material: `docs/algorithms.md` (how each part works),
`docs/experiments.md` (methodology, results, statistics, limitations),
`docs/figures_guide.md` (how to read every figure).

Mapping to the assignment's required aspects: Design -> ch. 2;
Implementation -> ch. 3; Benchmarking Results (setup, small/medium/large
instance, 10 runs with min/max/mean/median/variance) -> ch. 4-9;
Evaluation & Discussion (performance, convergence, interpretation,
strengths and weaknesses) -> ch. 10.  The research questions of each part
are listed in that part's chapter.

Title page: group number, names of all members (+ optional: who did which part).

## 1 Introduction (1-2 p.)
- JSSP in one paragraph (no textbook basics - the lecture is assumed).
- Objective used (makespan) and why no tardiness (no due dates in data, D1).
- Structure of the document.

## 2 Design (5-6 p.)  - assignment item "Design"
- Data model: `Instance` arrays, machine availability assumption (D3).
- Schedule representation shared by all algorithms (D4).
- Operation-based encoding + decoder; why every sequence is feasible (D5, D6);
  the lecture example (17 / 14) as illustration.
- Validation and evaluation module; lower bound; statistics.  How the
  validator is checked independently (`docs/algorithms.md` §3, §11).
- Assumptions and limitations (rectangular instances, capacity 1, 0-duration op in orb07, no due dates).

## 3 Implementation / architecture (3-4 p.)  - item "Implementation"
- Package diagram (README "Project structure"; `docs/algorithms.md` §1).
- Plug-and-play: solver interface + registry; experiment runner driven by YAML.
- Reproducibility: seeds, `meta.json`, tests (table in `docs/algorithms.md` §11),
  partial re-run after a bug fix (`run.py --only`, D19), archived superseded
  results (`results/archive/`).
- Research question "design principles for extensibility" (Part 1) fits here.

## 4 Part 1 - Constructive heuristics (3-4 p.)
- FIFO / SPT definitions as implemented (conflict set, D7).
- Data: `results/heuristics_all/runs.csv`, `fifo_vs_spt.json`;
  figures `results/figures/heuristics_all/gap_vs_size.png`,
  `runtime_vs_size.png`, `utilization_vs_size.png`;
  Gantt charts `results/figures/main/gantt/<inst>_FIFO.png`, `_SPT.png`.
- Possible questions: quality and utilisation vs. size; runtime scaling;
  structural differences between FIFO and SPT schedules (idle-time patterns
  in the Gantt charts).

## 5 Part 2 - CSP (3-4 p.)
- Formulation (variables, domains, constraints, objective via horizon) (D8).
- Search: branching, value ordering, propagation levels, B&B, limits, status.
- Data: `results/main/summary.md` (CSP rows), `results/csp_study/summary.md`;
  figures `results/figures/main/csp_incumbent_over_time.png`,
  `results/figures/csp_study/*_makespan.png`, `*_nodes.png`.
- Possible questions: CSP vs. heuristic formulation; quality/effort compared
  to Part 1; effect of problem size on feasibility and runtime.

## 6 Part 3 - Local search (3-4 p.)
- Neighbourhoods, strategies, acceptance, stopping criteria; start solutions.
- Data: `results/ls_study/summary.md`, figures
  `results/figures/ls_study/ft10_boxplot.png`, `ft10_convergence_*.png`;
  main benchmark LS rows and `results/figures/main/*_convergence.png`.
- Possible questions: neighbourhood vs. quality; strict vs. sideways moves;
  effect of the start solution; convergence pattern.

## 7 Part 4 - Simulated annealing (3-4 p.)
- Acceptance rule, cooling schedule, T0 calibration (D10), the flaw found in
  it and its correction (D15, D16) - a good example of the scientific
  process; parameters.
- Data: `results/sa_study/summary.md`, figures
  `results/figures/sa_study/ft10_*.png`, `results/figures/main/*_sa_trace_seed1.png`,
  `*_sa_temperature_seed1.png`.
- Possible questions: cooling rate / T0 vs. quality and convergence;
  robustness over 10 runs; SA vs. LS.
- Significance of the study differences: `results/sa_study/tests.md`.

## 8 Part 5 - Genetic algorithm (4-5 p.)
- Encoding, initialisation, selection, POX/PPX, mutation, elitism, replacement (D11).
- Data: `results/ga_study/summary.md`, figures
  `results/figures/ga_study/ft10_boxplot.png`, `ft10_convergence_*.png`,
  `ft10_diversity_*.png`; main benchmark `*_ga_diversity.png`,
  `*_ga_fitness_std.png`, `*_ga_fitness.png`.
- Possible questions: operators, population size, selection pressure,
  diversity & premature convergence, GA vs. SA at equal evaluation budget.

## 9 Benchmark comparison of all algorithms (3-4 p.)  - item "Benchmarking Results"
- Setup: instances (D12), budgets (D9), seeds, hardware/software (`results/main/meta.json`).
- Table: `results/main/summary.md` (min, max, mean, median, std, variance, runtime, evaluations).
- Rank tests LS vs SA vs GA per instance: `results/main/tests.md` (D17).
- Figures: `results/figures/main/<inst>_comparison.png`, `<inst>_boxplot.png`,
  `<inst>_convergence.png`, Gantt charts of the best schedules.

## 10 Evaluation & discussion (3-4 p.)  - item "Evaluation & Discussion"
- Compare performance and convergence; interpret; strengths and weaknesses
  of each approach; threats to validity (single machine timing, LB not
  optimum, limited instances, parameter tuning only on ft10, 10 runs per
  configuration, many comparisons).  List: `docs/experiments.md`
  "Limitations".

## 11 Conclusion and outlook (1 p.)

## Appendix
- Full summary tables of all experiments, parameter tables (`DEFAULTS` of
  each module + YAML configs), additional Gantt charts, test list.
