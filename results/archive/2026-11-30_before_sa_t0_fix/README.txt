Archived results from before the SA start-temperature fix (decision D16, 2026-11-30).

Contents: results/main and results/sa_study (+ their figures) exactly as produced on
2026-11-27 with the OLD automatic T0 estimate (100 neighbours of the start solution).

Why archived: with the old estimate, T0 rested on 0-10 worsening samples; for the
adjacent-swap configuration of sa_study NO worsening neighbour was found in any of the
10 runs, so T0 fell back to 1.44 and that "SA" behaved like hill climbing.  All SA runs
were re-run with the corrected calibration.  Only the SA rows of results/main were
re-run (run.py --only SA); FIFO, SPT, CSP, LS and GA rows there are unchanged.

Kept for transparency only - do not use these SA numbers in the report.
