# Group 058 reproduction guide

Use Python 3.11 or later from Source_Codes. The solvers, tests and benchmarks use the standard library. Coverage and PDF generation use the pinned packages in requirements.txt. The reported counts were measured with Python 3.14.11 and coverage.py 7.13.4. Other versions may count source lines differently.

## Installation

In a terminal, change to the Source_Codes directory. On Linux or macOS run

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install -r requirements.txt

On Windows use `py -m venv .venv`, activate it with `.venv\Scripts\Activate.ps1` in PowerShell and use `python` in place of `python3`. Keep the bundled Liberation Sans files and SIL Open Font License in fonts/ for PDF generation. No system font installation is needed.

## Demo and tests

    python3 polygon.py 5 --seed 58509 --exact
    python3 -m unittest discover -s tests -v

The demo prints baseline, local search and exact results with an implicit closing edge. Omit --exact for large n. Import baseline, heuristic or brute_force for custom integer pairs. Each returns (cycle, exact fractional area). A cycle needs at least three distinct points and a noncollinear triple. The validator accepts JSON lists and Python tuples.

## Verify the supplied results

    python3 check_coverage.py evaluation
    python3 replay.py evaluation --jobs 4

The first command runs the automated tests under coverage.py and updates tests.txt, coverage.txt and coverage.json in the selected results directory. The measured modules are polygon.py, measure.py and config.py. The coverage runner does not profile the separate replay, PDF generation or packaging.

The second command regenerates each input from its seed and checks both solvers against raw.csv. It checks the returned area, the area recomputed from the cycle and membership of every input vertex. It does not repeat the timing study or certify polygon simplicity on every large instance. Omit --jobs 4 to use a single worker. Run the replay separately from any timing experiment.

## Reproduce the experiment

    python3 measure.py replication
    CS301_RUN=replication python3 -m unittest discover -s tests -v

Use a fresh run name for every attempt. Existing directories are protected. Run on an idle machine. Each randomized block visits all sizes and both methods. The same points go to both solvers. Timings exclude data generation and file writes. Batch means use four blocks. The final design collects 160 blocks. Each stage uses conservative 95% Student intervals per series. Failure at the final check stops the run before quality testing and retains the measurements. Timing and regression estimates will vary.

Only Experiment_Results/evaluation supplies the current figures. Earlier original, pilot and paired folders are historical. first80 contains the preliminary prefix of evaluation, not an independent run. We kept its first 80 blocks and resumed for 80 more after a sensitivity diagnostic. The default replication collects all 160 from scratch. Do not combine archived timing rows with evaluation.

The study design lives in config.py. Study identifiers, sizes and trials occupy disjoint integer fields. Preserve the full decimal seed as text when importing into spreadsheets. Exact comparison uses fresh uniform sets and four structured families. A separate prefix search verifies every optimum. Raw time is in nanoseconds. Summaries use milliseconds. Savings measure area reduction against the baseline, not distance from the optimum. The solver reports local optimum, round cap or chain DP via solve(points).

## PDFs and submission

    python3 publish.py evaluation

The last command runs the coverage suite, updates direct.csv from the recorded calls and regenerates both PDFs at the repository root and chart PDFs in the named run. To replace the default names, run `export CS301_NAMES="First Member, Second Member, Third Member"` before publishing. The default covers use Person1, Person2 and Person3. The embedded fonts support Turkish names. If you publish a replication, use a copy of the project, verify the interpretation and update the chosen run in the tests and packaging. The report describes this experiment design. Changes to solver policy or sampling design require corresponding prose changes.

From Source_Codes in the Git checkout, build the ZIP with

    cd ../..
    python3 package_submission.py

The script includes the reference data, the published run and the source files. The root packaging helper is only needed when assembling a new submission.
