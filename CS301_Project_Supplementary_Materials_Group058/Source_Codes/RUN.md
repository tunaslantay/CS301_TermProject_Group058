# Group 058 reproduction guide

Use Python 3.11 or later from Source_Codes. The solvers, tests and benchmarks use the standard library. Coverage and PDF generation use the pinned packages in requirements.txt. The reported counts were measured with Python 3.14.11 and coverage.py 7.13.4. Other versions may count source lines differently.

## Demo and tests

    python3 polygon.py 5 --seed 58509 --exact
    python3 -m unittest discover -s tests -v

The demo prints baseline, local search and exact results with an implicit closing edge. Omit --exact for large n. Import baseline, heuristic or brute_force for custom integer pairs. Each returns (cycle, exact fractional area). A cycle needs at least three distinct points and a noncollinear triple. The validator accepts JSON lists and Python tuples.

## Reproduce the experiment

    python3 measure.py replication
    CS301_RUN=replication python3 -m unittest discover -s tests -v

Use a fresh run name for every attempt. Existing directories are protected. Run on an idle machine. Each randomized block visits all sizes and both methods. The same points go to both solvers. Timings exclude data generation and file writes. Batch means use four blocks. The final design collects 160 blocks. Each stage uses conservative 95% Student intervals per series. Failure at the final check stops the run before quality testing and retains the measurements. Timing and regression estimates will vary.

Only Experiment_Results/evaluation supplies the current figures. Earlier original, pilot and paired folders are historical. first80 contains the preliminary prefix of evaluation, not an independent run. We kept its first 80 blocks and resumed for 80 more after a sensitivity diagnostic. The default replication collects all 160 from scratch. Do not combine archived timing rows with evaluation.

The study design lives in config.py. Study identifiers, sizes and trials occupy disjoint integer fields. Preserve the full decimal seed as text when importing into spreadsheets. Exact comparison uses fresh uniform sets and four structured families. A separate prefix search verifies every optimum. Raw time is in nanoseconds. Summaries use milliseconds. Savings measure area reduction against the baseline, not distance from the optimum. The solver reports local optimum, round cap or chain DP via solve(points).

## PDFs and submission

    python3 -m pip install 'reportlab>=4,<5'
    python3 publish.py evaluation

The last command runs the coverage suite, updates direct.csv from the recorded calls and regenerates both PDFs at the repository root and chart PDFs in the named run. To replace the default names set CS301_NAMES to a comma-separated string. If you publish a replication, use a copy of the project, verify the interpretation and update the chosen run in the tests and packaging. The report describes this experiment design. Changes to solver policy or sampling design require corresponding prose changes.

Run python3 package_submission.py from the repository root to build the ZIP. The script includes the reference data, the published run and the source files. The root packaging helper is only needed when assembling a new submission.
