# Group 058 reproduction guide

Use Python 3.11 or later from Source_Codes. The solvers, tests and benchmarks use the standard library. Only the PDF generator requires ReportLab 4 (tested with 4.4.10).

## Demo and tests

    python3 polygon.py 5 --seed 58509 --exact
    python3 -m unittest discover -s tests -v

The demo prints baseline, local search and exact results with an implicit closing edge. Omit --exact for large n. Import baseline, heuristic or brute_force for custom integer pairs. Each returns (cycle, exact fractional area). A cycle needs at least three distinct points and a noncollinear triple. The validator accepts JSON lists and Python tuples.

## Reproduce the experiment

    python3 measure.py replication
    CS301_RUN=replication python3 -m unittest discover -s tests -v

Use a fresh run name for every attempt. Existing directories are protected. Run on an idle machine. Each randomized block visits all sizes and both methods. The same points go to both solvers. Timings exclude data generation and file writes. Batch means use four blocks. Two planned precision checks use conservative 95% intervals per series. Failure at the final check stops the run before quality testing and retains the measurements. Timing and regression estimates will vary.

Experiment_Results/original contains the first project's sequential timings and original exact references. The pilot folder contains the preliminary randomized run with individual timings as sampling units. Only paired supplies the published tables. Raw time is in nanoseconds. Summaries use milliseconds. quality.jsonl stores all three cycles. Tests compare the exact minima to the original benchmark and replay both heuristics.

## PDFs and submission

    python3 -m pip install 'reportlab>=4,<5'
    python3 publish.py paired

The last command regenerates both PDFs at the repository root and chart PDFs in the named run. To replace the default names set CS301_NAMES to a comma-separated string. If you publish a replication, use a copy of the project, verify the interpretation and update the chosen run in the tests and packaging. The report describes this experiment design. Changes to solver policy or sampling design require corresponding prose changes.

Run python3 package_submission.py from the repository root to build the ZIP. The script includes the reference data, the published run and the source files. The root packaging helper is only needed when assembling a new submission.
