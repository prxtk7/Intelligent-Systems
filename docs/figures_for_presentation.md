# Figures for the presentation and the report

Eight figures that carry the main evidence, in presentation order (Part 1 ->
Part 5 -> comparison), for the final report or a later talk.  The interim
talk on 07.12.2026 covers Parts 1-3 only and uses its own slides
(`presentation/interim_presentation.pptx`).  For details on every figure see
`docs/figures_guide.md`.  All numbers are from `results/*/summary.csv` /
`runs.csv`; SA numbers are from the re-run after the start-temperature fix
(2026-11-30, `docs/decisions.md` D16).

Three rules for every slide:
* say **"lower is better"** when a makespan chart appears;
* say "**proven** optimal" only for ft06 = 55 and la01 = 666 (CSP proofs) and the three
  FIFO schedules that equal the lower bound (la06, la12, la14); for ft10 and
  abz7 say "best found";
* every study result is **ft10 only, 10 runs** - say so.

---

## 1. What a schedule looks like - `results/figures/main/gantt/ft06_CSP.png`

![ft06 CSP Gantt](../results/figures/main/gantt/ft06_CSP.png)

**Caption:** Schedule for ft06 (6 jobs, 6 machines) found by our CSP solver;
makespan 55, proven optimal by complete branch & bound search.

**Why selected:** introduces the problem and our shared schedule representation
in one picture; it is the only medium-sized result with a proof of optimality.

**What to say:** "Each row is a machine, each bar an operation, the number is
the job. A job's operations must run in a fixed order, and a machine can do only
one thing at a time. The white gaps are idle time. The dashed line is the makespan, the
time the last job finishes - that is what we minimise. This schedule has
makespan 55, and our CSP search explored the whole search tree, so 55 is proven
optimal. The same chart is drawn for every algorithm, because all of them
produce the same schedule object."

---

## 2. FIFO vs SPT on all 81 instances - `results/figures/heuristics_all/gap_vs_size.png`

![gap vs size](../results/figures/heuristics_all/gap_vs_size.png)

**Caption:** Distance of FIFO and SPT schedules to the lower bound for all 81
benchmark instances (one dot per instance and rule; lower is better).

**Why selected:** Part 1 research question (quality across sizes) answered
with the complete benchmark set, not just three instances.

**What to say:** "Each dot is one instance. The y-axis is how far the makespan is
above a simple lower bound - lower is better, zero means provably optimal.
FIFO is better than SPT on 80 of 81 instances; the mean gap is 48 % for FIFO
and 82 % for SPT. Size alone does not decide the gap: at 500 operations FIFO
is 1-9 % above the bound on five instances and 58-68 % on five others of the
same size. On three instances FIFO even hits the bound, so those schedules are
optimal. Careful: a large gap can also mean the bound is weak."

---

## 3. CSP search over time - `results/figures/main/csp_incumbent_over_time.png`

![CSP incumbent](../results/figures/main/csp_incumbent_over_time.png)

**Caption:** Branch & bound CSP: gap of the best schedule found so far vs.
time (logarithmic). Lines end when the search stopped.

**Why selected:** shows in one chart the strength (proof on small instances)
and the limit (problem size) of the exact approach - Part 2 research question.

**What to say:** "The time axis is logarithmic. On ft06 the search finds 55
after less than a millisecond and has *proven* it optimal after 1.2 ms. On ft10
the improvements get rarer: the last one, to 1041, comes after 32 seconds, then
nothing until the 60-second limit. On abz7 nothing improves after 15 ms. So the
exact method is excellent for small problems but does not scale: for ft10 and
abz7 we only have 'best found', not optimal."

*Backup slide:* `csp_study/la01_makespan.png` - without the machine-load
propagation the search does not even solve la01 (10x5) in 30 s (735 instead of
the proven 666).

---

## 4. Local search settings - `results/figures/ls_study/ft10_boxplot.png`

![LS study](../results/figures/ls_study/ft10_boxplot.png)

**Caption:** Final makespan of hill climbing on ft10 for 10 settings
(10 runs each; left is better; orange = setting used in the main benchmark).

**Why selected:** answers the Part 3 questions on neighbourhood, acceptance
rule and start solution in one chart, and shows a clear plateau effect.

**What to say:** "Each box is 10 runs of one setting; further left is better.
The top row is a surprise: with adjacent swaps and strict improvement, local
search never improves the SPT start - all 81 neighbours have exactly the same
makespan, a plateau. Allowing 'sideways' moves to equally good neighbours helps
everywhere: swap and insert improve from about 1040-1110 to about 995, with
less spread. The start solution makes little difference compared with the
spread between runs."

---

## 5. Inside simulated annealing - `results/figures/main/ft10_sa_trace_seed1.png`

![SA trace](../results/figures/main/ft10_sa_trace_seed1.png)

**Caption:** One SA run on ft10 (seed 1): makespan of the current solution
(blue) and best solution so far (orange).

**Why selected:** explains the key idea of SA (accepting worse moves) with
real data, which a table cannot show.

**What to say:** "This is a single run. Orange is the best schedule found so
far - it can only go down. Blue is the schedule SA is currently working on.
Every upward jump of blue is SA deliberately accepting a worse schedule - 2 190
times in this run - to escape local optima. As the temperature falls, blue sticks
closer to orange and SA behaves like hill climbing. This run ends at 987 (the
mean over 10 runs is 968.4); plain hill climbing reached 1109 on average."

*If asked about the start temperature:* it is calibrated by a short random
walk that collects 20 worsening moves (`docs/decisions.md` D16); an earlier
version sampled too few and was corrected before these runs.

---

## 6. GA diversity - `results/figures/ga_study/ft10_diversity_diversity_control.png`

![GA diversity](../results/figures/ga_study/ft10_diversity_diversity_control.png)

**Caption:** Population diversity of the GA on ft10 (% of sequence positions
that differ from the best individual; mean of 10 runs) for baseline, no
elitism, and mutation probability 0.05 / 0.8.

**Why selected:** Part 5 asks to measure diversity and premature convergence;
this chart shows that mutation rate and elitism really control it.

**What to say:** "Higher means a more diverse population. With mutation
probability 0.05 the population quickly becomes similar to its best member -
about 25 % of positions differ, against 51 % for the baseline. That setting
also gives one of the two worst results in the GA study (mean 1014.5 vs 1000.2
for the baseline); the other is population size 20, which is also the second-least
diverse. So low diversity goes together with worse results. But more diversity is
not automatically better: without elitism diversity is highest (71 %), and the
result is not clearly better than the baseline."

*Backup slide:* `ga_study/ft10_boxplot.png` (final makespans of all 11 GA settings).

---

## 7. Convergence of LS, SA and GA - `results/figures/main/ft10_convergence.png`

![ft10 convergence](../results/figures/main/ft10_convergence.png)

**Caption:** Best makespan found so far vs. number of evaluated schedules on
ft10 (mean of 10 runs; band = best to worst run; same budget of 50 000 evaluations).

**Why selected:** the assignment asks to compare convergence; this is the
fair comparison at equal evaluation budget.

**What to say:** "The x-axis counts evaluated schedules, so the comparison does
not depend on code speed. Local search improves quickly and then gets stuck at
around 1109. The GA is fastest at the start - after 10 000 evaluations it is at
1010 while SA is at 1035. SA overtakes at about 23 000 evaluations and keeps
improving while it cools; it ends at 968.4, GA at 1000.2. With a smaller budget
the GA would have looked better - the ranking depends on the budget."

---

## 8. Final comparison - `results/figures/main/ft10_comparison.png`

![ft10 comparison](../results/figures/main/ft10_comparison.png)

**Caption:** Makespan of all six algorithms on ft10 (bar = mean of 10 runs for
LS/SA/GA, whiskers = best/worst run; FIFO, SPT, CSP: single deterministic run;
CSP stopped at its 60 s limit).

**Why selected:** the one-slide answer to "which algorithm is best?" required
by the benchmarking section.

**What to say:** "Lower is better; the dotted line is the lower bound. SPT is
worst at 1429, FIFO 1184. CSP with 60 seconds reaches 1041 but cannot prove it
optimal. Local search alone, started from SPT, gets 1109. The two metaheuristics
are best: SA 968.4 on average, GA 1000.2 - a difference that is
statistically significant over the 10 runs. On ft06 SA and GA reach the proven
optimum 55 in every run; on abz7 SA is again ahead (722.2 vs 756.0). We cannot
say how far SA is from the optimum on ft10, because we have no proof there."

*Backup slides:* `main/abz7_comparison.png`, `main/abz7_boxplot.png`.

---

## Things not to claim
* "SA is better than GA" in general - true (and significant) for ft10 and
  abz7 at one budget with one parameter setting each; equal on ft06.
* "The gap to the lower bound is the distance to the optimum" - it is not.
* Any parameter-study ranking that is not significant in `results/<study>/tests.md`
  (e.g. PPX vs POX, alpha 0.90 vs 0.95, p0 0.2 vs 0.5) - with 10 runs these
  differences cannot be resolved.
* Anything about EDD or tardiness - not implemented (no due dates in the data).
