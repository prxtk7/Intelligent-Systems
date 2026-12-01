# Guide to the figures

Every figure in `results/figures/` explained: what question it answers, how to
read it, what our data shows, and what we may (and may not) conclude.
All numbers below come from `results/<experiment>/runs.csv`, `summary.csv` and
`histories/`; they were checked against those files on 2026-11-27.
The figures are re-created from the CSVs with `python experiments/analyze.py`
(no experiment has to be re-run).

**Selection for the presentation:** see `docs/figures_for_presentation.md`.
Labels used below: **[KEY]** = one of the 8 most important figures,
**[REPORT]** = belongs in the report body, **[APPENDIX]** = supporting detail.

---

## 0. Words you need for every figure

| Term | Plain meaning |
|---|---|
| **makespan (C_max)** | time when the last operation of the whole schedule finishes. Our only objective. **Lower is better.** Unit: the time units of the benchmark file. |
| **lower bound (LB)** | max(longest job, most loaded machine). No schedule can be shorter. It is usually *below* the optimum (ft06: LB 47, optimum 55), so "gap to LB" is **not** "distance from optimal". If a makespan equals the LB, that schedule is provably optimal. |
| **gap to lower bound (%)** | 100 x (makespan - LB) / LB. 0 % = provably optimal; a big gap can mean a bad schedule *or* a weak bound. |
| **objective evaluation** | decoding one operation sequence into a schedule and computing its makespan. LS, SA and GA each got the same budget of 50 000 evaluations, which makes them comparable independent of computer speed. |
| **best so far** | best makespan found up to that point of a run. It can only go down. |
| **run / seed** | LS, SA and GA are random; each was run 10 times with seeds 1-10. FIFO, SPT and CSP are deterministic: one run. |
| **mean curve + band** | in convergence charts the line is the average of the 10 runs' best-so-far, the light band reaches from the best to the worst run. |
| **box plot** | box = middle 50 % of the 10 runs, line in the box = median, whiskers = the other runs, circle = outlier (far from the box). With only 10 runs, overlapping boxes mean "no clear difference". |
| **search node (CSP)** | one partial assignment the backtracking search visited. Measures search effort independent of computer speed. |

Benchmark instances used: **ft06** (6 jobs x 6 machines, 36 operations, small),
**ft10** (10x10, 100 ops, medium), **abz7** (20x15, 300 ops, large), and for the
CSP study also **la01** (10x5). The heuristic experiment uses all 81 files.

General cautions that apply to all figures:
* 10 runs are few. Differences smaller than the spread of the runs (box widths,
  std in `summary.md`) should not be called "better". No significance tests were done.
* All parameter studies use **only ft10**. Results may differ on other instances.
* Runtimes are pure Python on one laptop; compare them only with each other.

---

## Part 1 - Constructive heuristics (experiment `heuristics_all`)

Config `experiments/configs/heuristics_all.yaml`: FIFO and SPT on all 81
instances, one run each (deterministic).
FIFO = among operations waiting for the same machine, take the one whose job
has waited longest; SPT = take the shortest operation.

### 1.1 `heuristics_all/gap_vs_size.png` [KEY]
* **Question:** which rule gives shorter schedules, and does that depend on instance size?
* **Axes:** x = instance size (number of operations = jobs x machines);
  y = gap to lower bound in %. One dot per instance and rule; FIFO dots are
  shifted slightly left, SPT slightly right, so they do not hide each other.
* **Reading:** lower = closer to the bound = better. 0 % = provably optimal.
* **Result:** FIFO has the smaller makespan on **80 of 81** instances
  (`results/heuristics_all/fifo_vs_spt.json`); SPT wins only on orb08
  (1183 vs 1225). Mean gap: FIFO 47.8 %, SPT 81.9 %. FIFO reaches the bound
  exactly on la06, la12 and la14 (these three FIFO schedules are therefore
  provably optimal). Within one size the gap varies a lot: at 500 operations
  (all 50x10 "swv" instances) FIFO has 1-9 % on swv16-20 but 58-68 % on swv11-15.
  Small gaps appear mainly on instances with many jobs per machine
  (15x5, 20x5, 50x10), where the machine-load bound is tight.
* **Can conclude:** on this benchmark set SPT is clearly worse than FIFO for makespan;
  the gap is not explained by size alone (instance family/structure matters).
* **Cannot conclude:** that FIFO is "close to optimal" (a gap of 50 % may partly be a
  weak bound); anything about EDD (not implemented, no due dates in the data).

### 1.2 `heuristics_all/runtime_vs_size.png` [REPORT]
* **Question:** how does the runtime of the rules scale with instance size?
* **Axes:** x = number of operations; y = runtime in milliseconds (one run each).
* **Reading:** lower = faster. Values below ~1 ms are dominated by timer noise.
* **Result:** runtime grows with size, up to about 5-10 ms for 500 operations
  (mean 7.7 ms FIFO, 6.8 ms SPT). FIFO and SPT cost the same.
  This fits the expected O(N x n_jobs) work (N = operations; each step looks at
  one candidate per job).
* **Can conclude:** both rules are practically instant on every instance here.
* **Cannot conclude:** an exact growth law - single runs on one laptop are too noisy for curve fitting.

### 1.3 `heuristics_all/utilization_vs_size.png` [APPENDIX]
* **Question:** how busy are the machines in FIFO vs SPT schedules?
* **Axes:** x = number of operations; y = mean machine utilisation
  = busy time / makespan, averaged over machines (1.0 = never idle).
* **Reading:** higher = less idle time.
* **Result:** FIFO is higher on almost every instance (e.g. 10x5: 0.70 vs 0.54).
* **Important:** for a fixed instance the total busy time is fixed, so mean
  utilisation = (sum of processing times) / (machines x makespan). It is just
  the makespan in another form. This chart therefore repeats figure 1.1 and
  adds no new evidence - put it in the appendix. (Idle-time *patterns* are
  better shown by the Gantt charts, 1.4.)

### 1.4 Gantt charts `main/gantt/<instance>_<algorithm>.png` (18 files) [KEY: `ft06_CSP.png`; others APPENDIX]
* **Question:** what does a schedule look like; where are machines idle?
* **Axes:** x = time; y = machine (M0 at top). Each bar is one operation,
  colour and number = job. Dashed line = makespan.
* **Reading:** white gaps in a row = machine idle. A shorter chart = better schedule.
  Each operation of a job must start after the previous operation of that job
  ends (on another row) - the chart lets you check this by eye.
* **Result:** makespans shown match `results/main/summary.md` (ft06: FIFO 65,
  SPT 94, CSP 55, LS 59, SA 55, GA 55). `ft06_CSP.png` is a schedule the CSP
  **proved optimal** (55). For ft10/abz7 the CSP chart is only the best found in 60 s.
  LS/SA/GA charts show the best of the 10 runs. abz7 charts (300 operations)
  have no numbers on the bars (too small); job identity relies on colour.
* **Can conclude:** every displayed schedule is feasible (also checked by the
  validator when the figure is drawn).
* **Cannot conclude:** general statements from one picture; for ft10/abz7 that a schedule is optimal.

---

## Part 2 - Constraint satisfaction / branch & bound

### 2.1 `main/csp_incumbent_over_time.png` [KEY]
* **Question:** how does the CSP search progress over time, and how does that depend on problem size?
* **Axes:** x = time in seconds, **logarithmic** (each grid step = 10x longer);
  y = gap of the best schedule found so far to the lower bound (%).
* **Reading:** each step down = the search found a better schedule. The line
  ends when the search stopped. Lower = better.
* **Result:** ft06: first solution 67 after 0.2 ms, 55 after 0.7 ms, search
  finished after 1.2 ms (358 nodes) -> **55 proven optimal**. ft10: first
  solution 1179 after 0.8 ms; last improvement to 1041 at 32 s; no further
  improvement until the 60 s limit (7.9 million nodes) -> not proven.
  abz7: 844 after 0.015 s, then nothing better for the rest of the 60 s.
* **Can conclude:** the exact method proves optimality on the small instance
  almost instantly but cannot finish ft10 or abz7 within 60 s; its
  improvements become rare as time goes on.
* **Cannot conclude:** what the CSP would reach with more time; exact node
  counts/times are machine dependent (a rerun of ft10 visited 5.3 M instead of
  7.9 M nodes; the makespan was the same).

### 2.2 `csp_study/<inst>_makespan.png` (ft06, la01, ft10) [REPORT; la01 is the clearest]
Config `csp_study.yaml`: 9 search settings, one run each, 30 s limit.
Default = min-slack ordering, full propagation, branching on the conflict set.
* **Question:** how do value ordering, propagation and branching affect the result?
* **Axes:** y = search setting; x = makespan reached. Dotted line = lower bound.
  Colour = how the search ended: proven optimal / time limit reached / stopped
  at first solution (by design). A '>' marker = value too large for the axis
  (number written next to it).
* **Reading:** further left = better. Colour is as important as position: a
  dot at the same makespan can be proven or not.
* **Result:**
  * ft06: all orderings with full propagation, forward checking only and no
    propagation prove 55. Branching on every job (no conflict set) gets only
    106 in 30 s. First-solution mode stops at 67.
  * la01: all four orderings with full propagation prove 666 (= lower bound);
    forward checking only and no propagation get stuck at 735 (time limit);
    branching on every job 1951.
  * ft10: nothing is proven; SPT ordering reaches 1016, min-slack/MWKR 1045,
    FIFO 1058, forward/no propagation 1169, every-job branching 4062.
* **Can conclude:** the machine-load check ("full" propagation) and the conflict-set
  branching are what make the search work; without them even la01 is not solved in 30 s.
* **Cannot conclude:** that SPT ordering is generally best on ft10 - it is one
  run with a time limit; the ranking of orderings differs between instances
  (ft06: MWKR needs fewest nodes).
  The warm start with the SPT makespan gave the same result as the default
  (the search finds better bounds within milliseconds anyway).
  Note: the ft10 FIFO-ordering run stopped after 40.6 s instead of 30 s
  (the time limit is checked periodically, not continuously).

### 2.3 `csp_study/<inst>_nodes.png` (ft06, la01, ft10) [REPORT for ft06/la01; ft10 APPENDIX]
* **Question:** how much search effort does each setting need?
* **Axes:** y = setting; x = number of search nodes, **logarithmic**.
* **Reading:** for settings that **proved** optimality (blue), fewer nodes = more
  efficient search. For time-limited runs (orange) the node count only says
  how many nodes fit into 30 s - not comparable with the blue dots.
* **Result:** ft06 proofs: MWKR 196 nodes, min-slack 358, FIFO 697, SPT 1507,
  forward checking only 21 307, no propagation 371 399 nodes. So propagation
  cuts the effort by about 60x (vs forward) and 1000x (vs none) on ft06.
  la01 proofs: 8 817 - 9 184 nodes (FIFO ordering 48 535).
* **Can conclude:** stronger propagation = far fewer nodes for the same proof.
* **Cannot conclude:** runtime differences on other machines; ft10 node counts say nothing about quality.

---

## Part 3 - Local search (hill climbing)

### 3.1 `ls_study/ft10_boxplot.png` [KEY]
Config `ls_study.yaml`: ft10, 10 settings x 10 runs, max 50 000 evaluations,
stop after 5 000 evaluations without improvement.
Neighbourhoods: **adjacent swap** (swap two neighbouring entries of the
sequence), **swap** (any two entries), **insert** (move one entry to another place).
Acceptance: **strict** = only better neighbours; **sideways** = also equally good ones.
* **Question:** which neighbourhood / acceptance rule / start solution gives the best local search?
* **Axes:** y = setting; x = final makespan of the 10 runs. Orange box =
  setting used in the main benchmark (insert, strict, SPT start).
* **Reading:** further left = better; narrow box = reliable.
* **Result (mean of 10 runs):**
  * adjacent swap, strict, SPT start: **1429 in every run = no improvement at all**.
    The SPT schedule has no strictly better adjacent-swap neighbour (all 81
    neighbours have the same makespan); the best-improvement variant stops
    after 82 evaluations at this "local optimum".
  * strict: swap 1040.2, insert 1109.1.
  * sideways allowed: adjacent swap 1133.4, swap 995.0, insert 994.2 - better
    and less spread than strict (std 15.5 / 27.1 vs 40.0 / 51.0).
  * insert, strict, different starts: SPT 1109.1, FIFO 1095.3, random 1097.6.
  * insert, sideways, FIFO start: 1023.8.
* **Can conclude:** allowing sideways moves helps clearly on ft10 (plateaus
  are common: many neighbours have exactly the same makespan); the adjacent-swap
  neighbourhood is too small to leave the SPT start with strict acceptance.
* **Cannot conclude:** that the start solution matters for strict insert LS -
  the three means differ by ~14 while runs spread by 30-50.

### 3.2 `ls_study/ft10_convergence_neighbourhood_strict.png` and `..._equal.png` [REPORT]
* **Question:** how fast does each neighbourhood improve?
* **Axes:** x = evaluations; y = mean best-so-far makespan of 10 runs.
* **Reading:** steeper drop = faster progress; the line ends when the longest of the 10 runs stopped.
* **Result:** strict: swap improves fastest and lowest (1040.2), insert
  1109.1, adjacent swap is a flat line at 1429. Sideways: swap and insert reach
  ~995 within a few thousand evaluations; adjacent swap creeps from 1429 down to
  1133 over ~34 000 evaluations.
* **Can conclude:** typical pattern = big improvements in the first ~1 000
  evaluations, then a long flat phase until the stopping rule triggers.
* **Cannot conclude:** behaviour on other instances.

### 3.3 `ls_study/ft10_convergence_start_solution.png` [APPENDIX]
* **Question:** does the start solution change the convergence?
* **Axes/reading:** as 3.2.
* **Result:** starts at 1429 (SPT), 1184 (FIFO), ~1277 (mean of random starts);
  after ~1 000 evaluations all three are around 1100 and end at 1095-1109.
* **Can conclude:** for strict insert LS on ft10 the start mainly changes the
  first few hundred evaluations. **Cannot conclude:** a ranking of the starts.

---

## Part 4 - Simulated annealing

SA accepts a worse neighbour with probability exp(-delta / T). The temperature T
starts at T0 and is multiplied by alpha (0.95) every 500 evaluations.
T0 is set automatically so that a typical worse move is accepted with
probability p0 = 0.5. T0 is estimated with a short random walk from the start
solution that collects 20 worsening steps (decisions D15/D16; this replaced an
earlier estimate from too few samples on 2026-11-30, and all SA results below
are from the re-run). Main benchmark T0 range over 10 runs: ft06 4.3-10.7,
ft10 46.7-88.7, abz7 26.7-40.5.

### 4.1 `main/<inst>_sa_trace_seed1.png` (ft06, ft10, abz7) [KEY: ft10]
* **Question:** what does SA do differently from hill climbing?
* **Axes:** x = evaluations; y = makespan. Blue = the solution SA currently
  holds; orange = best found so far. One run (seed 1), not an average.
* **Reading:** when blue goes **up**, SA has accepted a worse schedule on
  purpose (to escape local optima). Orange never goes up.
* **Result:** ft10 seed 1 (T0 88.7): 2 190 of 50 000 evaluations were accepted
  worse moves; final 987. abz7 seed 1 (T0 31.2): 2 028 accepted worse moves,
  final 729. ft06 seed 1: 55. In the first half of the run blue lies far
  above orange; towards the end (T small) blue stays close to orange - SA then
  behaves almost like hill climbing.
* **Can conclude:** the mechanism works as designed: exploration first, exploitation later.
* **Cannot conclude:** anything about average performance (one run only).

### 4.2 `main/<inst>_sa_temperature_seed1.png` [APPENDIX]
* **Question:** what temperature schedule was used?
* **Axes:** x = evaluations; y = temperature T.
* **Result:** seed 1: ft10 88.7 -> 0.55, abz7 31.2 -> 0.19, ft06 10.7 -> 0.067
  (about 100 cooling steps of x0.95).
* **Note:** this is a plot of the formula, not a result. Useful only to explain cooling.

### 4.3 `sa_study/ft10_boxplot.png` [REPORT]
Config `sa_study.yaml`: ft10, 8 settings x 10 runs, 50 000 evaluations each.
* **Question:** which SA parameters matter?
* **Axes:** y = setting; x = final makespan. Orange box = baseline (= main benchmark SA).
* **Result (mean, median):** alpha 0.90: 979.3 / 972.5, alpha 0.95 (baseline):
  968.4 / 966.0, alpha 0.99: **1013.2** / 1010.5, cold start (p0 0.2): 969.7 /
  971.0, hot start (p0 0.8): 983.7 / 980.5, swap neighbourhood: 975.8 / 969.0,
  adjacent-swap neighbourhood: **1041.2** / 1030.0, random start: 975.8 / 981.5.
* **Rank tests vs baseline** (`results/sa_study/tests.md`, Holm-corrected):
  only alpha 0.99 and adjacent swap differ significantly (p_holm 0.0014 each);
  hot start p = 0.049 before and 0.25 after correction.
* **Can conclude:** too slow cooling (alpha 0.99 - with 50 000 evaluations T
  only falls to 37 % of T0, so the search never "freezes") and the
  adjacent-swap neighbourhood are clearly worse.
* **Cannot conclude:** a best value among alpha 0.90/0.95, p0 0.2/0.5/0.8,
  insert/swap or the start solutions - none of these differences is
  significant with 10 runs.
* **Note on adjacent swap:** before the T0 fix this setting ran with T0 = 1.44
  in all 10 runs (no worse neighbour was ever sampled), i.e. it was almost a
  hill climber (mean 1023.4). With a real temperature (T0 34-82) it is worse
  (1041.2): with this tiny move and this budget, the hot phase wastes many
  evaluations (see 4.4). The old value is archived and must not be used.

### 4.4 `sa_study/ft10_convergence_<group>.png` (cooling, start_temperature, neighbourhood, start_solution) [APPENDIX; cooling REPORT]
* **Question:** how do the parameters change the *course* of the search?
* **Axes:** x = evaluations; y = mean best-so-far of 10 runs.
* **Result:** cooling: alpha 0.90 is ahead until 20 000-30 000 evaluations
  (1011 vs 1035 at 10 000) but then stalls (979 at the end), alpha 0.95 overtakes
  it between 20 000 and 30 000 (968 at the end), alpha 0.99 stays highest (1013).
  Start temperature: cold start (p0 0.2) leads until 20 000-30 000 (1008 at
  10 000) and ends level with the baseline (970 vs 968); hot start is behind
  throughout (1060 at 10 000, 984 at the end).
  Neighbourhood: adjacent swap is still at the start value 1429 after 1 000
  evaluations (its calibration walk uses up to 2 000) and ends at 1041.
  Start solution: random start begins lower (1276.5) but ends at the same level (975.8).
* **Can conclude:** hotter / slower settings explore longer and improve later;
  with a fixed budget this costs quality if the cooling is too slow.
---

## Part 5 - Genetic algorithm

GA: population of 50 operation sequences; parents chosen by tournament (k = 3);
POX crossover (p = 0.9); insert mutation (p = 0.3); 2 best individuals copied
unchanged (elitism); FIFO and SPT sequences put into the first population.
One generation = 48 new children = 48 evaluations -> ~1 040 generations per run.

### 5.1 `main/<inst>_ga_fitness.png` [REPORT for ft10]
* **Question:** how does the population as a whole improve?
* **Axes:** x = generation; y = makespan. Lines: average makespan of the
  population, and best makespan in the generation (mean of 10 runs).
* **Reading:** lower = better; the gap between the lines = how far the
  average individual lags behind the best.
* **Result:** ft10: population mean 1266 in generation 0, 1036 after 50
  generations, 1019 at the end; best 1000. ft06: mean 56.1 vs best 55.
  abz7: 771.4 vs 756.0.
* **Can conclude:** most improvement happens in the first ~50 generations;
  afterwards the population stays a little worse than its best (mutation keeps
  producing weaker children).

### 5.2 `main/<inst>_ga_diversity.png` [REPORT]
* **Question:** does the population lose its diversity (premature convergence)?
* **Axes:** x = generation; y = %, three measures (mean of 10 runs):
  *distinct sequences* (% of population that are different sequences),
  *distinct makespans* (% of population with different makespan values),
  *positions differing from best* (% of sequence positions in which an
  individual differs from the best one, averaged over the population).
* **Reading:** higher = more diverse; 0 % = all individuals identical.
* **Result:** ft10: distinct sequences stay ~96 %, but distinct makespans drop
  to ~24 % (about 12 of 50) and positions differing from best to ~51 %.
  ft06: 46.4 of 50 sequences distinct, but only 6.5 distinct makespans.
  abz7: positions differing from best fall from 93 % to 44 %.
* **Can conclude:** the population does not collapse into copies, but it
  concentrates on few makespan values. "Distinct sequences" alone would
  overstate diversity (different sequences can decode to equivalent schedules).
* **Cannot conclude:** that diversity is "enough" - there is no reference value.

### 5.3 `main/<inst>_ga_fitness_std.png` [APPENDIX]
* **Question:** how much do makespans differ inside the population?
* **Axes:** x = generation; y = standard deviation of makespan in the population
  (line = mean of 10 runs, band = lowest/highest run).
* **Result:** ft10: 65 at the start, ~32 after 20 generations, then stable around
  ~39 (very noisy). abz7: 42.5 -> 22.7; ft06: 7.0 -> 2.7.
* **Note:** largely repeats 5.1 (gap between mean and best) and 5.2; appendix.

### 5.4 `ga_study/ft10_boxplot.png` [REPORT]
Config `ga_study.yaml`: ft10, 11 settings x 10 runs, 50 000 evaluations, each
setting changes **one** parameter of the baseline.
* **Question:** which operator / parameter matters?
* **Axes:** y = setting; x = final makespan. Orange box = baseline.
* **Result (mean):** baseline 1000.2; PPX crossover 991.7; swap mutation
  989.6; roulette selection 989.2; tournament size 5 995.1; population 20
  **1025.1**; population 100 984.3; no elitism 995.5; mutation prob. 0.05
  **1014.5**; mutation prob. 0.8 982.9; no FIFO/SPT seeding 996.9.
* **Can conclude:** small population (20) and very low mutation (0.05) are
  worse; the other changes are within the spread of the runs (std 11-31).
  Seeding with FIFO/SPT has no visible effect on the final result.
* **Cannot conclude:** that PPX, roulette, swap mutation or pm 0.8 are
  "better than the baseline" - differences of 8-17 with 10 runs and std ~20
  are not established without a statistical test.

### 5.5 `ga_study/ft10_convergence_<group>.png` (operators, selection, population, diversity_control, seeding) [APPENDIX; population REPORT]
* **Axes:** x = evaluations; y = mean best-so-far (10 runs).
* **Result:** population: pop 20 stalls at ~1030 after 10 000 evaluations;
  pop 100 is slower in the first 1 000 evaluations (1048 vs 1035) but best at
  the end (984). Diversity control: pm 0.05 stalls at ~1024 after 10 000
  evaluations. Other groups: lines close together, crossing several times.
* **Can conclude:** small population / low mutation converge early to worse values.

### 5.6 `ga_study/ft10_diversity_<group>.png` (5 files) [KEY: `diversity_control`; others APPENDIX]
* **Question:** how do the parameters change population diversity?
* **Axes:** x = evaluations; y = positions differing from best (%), mean of 10 runs.
* **Reading:** higher = more diverse; 0 % = every individual equals the best.
* **Result (end of run):** mutation 0.05: 25 %; population 20: 31 %;
  swap mutation 44 %; tournament 5: 47 %; no seeding 49 %; baseline 51 %;
  roulette 56 %; mutation 0.8: 60 %; population 100: 60 %; no elitism 71 %;
  PPX 72 %.
* **Can conclude:** the two settings with the lowest diversity (pm 0.05,
  pop 20) are also the two with the worst makespans (5.4) - consistent with
  premature convergence. Mutation rate and elitism clearly control diversity.
* **Cannot conclude:** "more diversity = better" - no elitism and PPX have the
  highest diversity but are not clearly better than the baseline. The link is a
  correlation over 11 settings on one instance, not a proof of cause.

---

## Benchmark comparison of all algorithms (experiment `main`)

Config `main.yaml`: ft06, ft10, abz7; FIFO, SPT, CSP (60 s) once; LS, SA, GA
10 runs each with 50 000 evaluations (LS stops earlier when stuck).

### 6.1 `main/<inst>_comparison.png` [KEY: ft10; abz7 REPORT; ft06 REPORT]
* **Question:** which algorithm produces the shortest schedules?
* **Axes:** x = algorithm (with "1 run", "10 runs", or the CSP outcome);
  y = makespan, starting at 0. Bar = mean of the runs (deterministic: the single
  value); whiskers = best and worst run. Dotted line = lower bound.
* **Reading:** lower = better. Bars start at 0, so small differences look
  small - read the numbers above the bars.
* **Result (mean):**
  * ft06: FIFO 65, SPT 94, CSP 55 (proven optimal), LS 61.6, SA 55, GA 55
    -> SA and GA found the proven optimum in **all** 10 runs.
  * ft10: FIFO 1184, SPT 1429, CSP 1041 (60 s, not proven), LS 1109.1,
    SA 968.4, GA 1000.2.
  * abz7: FIFO 803, SPT 1099, CSP 844 (60 s, not proven), LS 906.2,
    SA 722.2, GA 756.0. LS (started from SPT) ends worse than plain FIFO here.
* **Can conclude:** on all three instances: SA <= GA < LS for the mean
  (significant in `results/main/tests.md` except SA = GA on ft06); SA and GA
  beat the constructive rules and the time-limited CSP on ft10 and abz7. LS does
  not: on abz7 it is worse than FIFO and CSP because it starts from the poor SPT schedule.
* **Cannot conclude:** that SA or GA is optimal on ft10/abz7 (only ft06 is
  proven); that SA beats GA in general (one budget, one parameter set, 3 instances).

### 6.2 `main/<inst>_boxplot.png` [REPORT for ft10/abz7; ft06 APPENDIX]
* **Question:** how reliable are LS, SA and GA over 10 runs?
* **Axes:** x = algorithm; y = final makespan of each run.
* **Result:** ft10: SA 953-987 (median 966), GA 958-1041 (median 1002.5),
  LS 1036-1192. abz7: SA 711-736 (median 719.5), GA 729-772 (median 756),
  LS 855-951. On ft10 and abz7 the SA and LS ranges do not overlap.
  ft06: SA and GA all 55 (boxes are flat lines), LS 59-65.
* **Rank tests** (`results/main/tests.md`): SA better than GA on ft10
  (P(SA better) = 0.90, p_holm 0.003) and abz7 (0.975, p_holm 0.0006);
  LS worse than both on all three instances.
* **Can conclude:** SA is both better and more consistent than LS; at this
  budget and with these settings SA beats GA on ft10 and abz7.
* **Cannot conclude:** that SA beats GA in general (one budget, one
  parameter set per method, two instances where they differ); the ranges
  still overlap (e.g. abz7: GA best 729 < SA worst 736).

### 6.3 `main/<inst>_convergence.png` [KEY: ft10]
* **Question:** how fast do LS, SA and GA improve with the same budget?
* **Axes:** x = evaluations; y = mean best-so-far over 10 runs, band = best/worst run.
* **Result:** ft10: GA is ahead early (1035 vs 1090 for SA after 1 000
  evaluations; 1010 vs 1035 after 10 000; 1006 vs 1012 after 20 000); SA
  overtakes at ~23 000 and keeps improving (974 at 30 000, 968.4 at the end)
  while GA flattens (1000.4 at 30 000, 1000.2 at the end). LS stops after
  ~5-11 000 evaluations at 1109. abz7: GA ahead until ~19 000 evaluations
  (764 vs 774 at 10 000), SA ahead afterwards (736 vs 759 at 30 000).
  ft06: GA reaches 55 after a median of 338 evaluations, SA after 2 200.
  GA does not start at the SPT value because its first population already
  contains the FIFO and SPT sequences and 48 random ones.
* **Can conclude:** GA converges fast and then stagnates; SA is slow at first and
  keeps improving while it cools - with a smaller budget the ranking could flip.
* **Cannot conclude:** results for other budgets than those observed on the curve.

---

## Redundant, confusing or weak figures (what to do with them)

| Figure | Problem | Recommendation |
|---|---|---|
| `heuristics_all/utilization_vs_size.png` | mean utilisation is 1/makespan in disguise - same information as `gap_vs_size` | appendix, one sentence in the text |
| `main/<inst>_sa_temperature_seed1.png` | plots the cooling formula, not a result | appendix (one instance is enough) |
| `main/<inst>_ga_fitness_std.png` | very noisy; repeats `ga_fitness` + `ga_diversity` | appendix |
| `main/ft06_boxplot.png` | SA and GA are flat lines at 55 | text only: "all 10 SA and GA runs reached the proven optimum 55" |
| `main/ft06_*` GA/SA detail charts | ft06 is solved early (median 338 evaluations for GA, 2 200 for SA); little to see | appendix |
| `ga_study` convergence / diversity groups other than population and diversity_control | lines close together; no clear message | appendix |
| `csp_study/ft10_nodes.png` | all runs hit the limit -> node counts only measure speed | appendix |
| `ls_study/ft10_convergence_start_solution.png` | no clear difference | appendix |
| 18 Gantt charts | too many for the body | body: ft06 CSP (optimal) and, if space, ft06 FIFO for comparison; rest appendix |

Fixed in this revision (2026-11-27, `docs/decisions.md` D14): overlapping end
labels; CSP study squashed by one extreme value (now dot plot with "off scale"
marker, nodes on log axis); CSP-over-time chart showed ft06 running for 60 s
(now each line stops when its search stopped, log time axis); cryptic labels
like `a0.95/p0=0.2` (now readable names); missing "lower is better" hints;
GA diversity measured by "distinct individuals" (stayed at ~96 % for every
setting, could not distinguish anything - replaced by "positions differing
from best"); y-axis of GA diversity started at 38 (exaggerated dips; now 0-100 %);
study box plots now horizontal with the baseline in orange.
