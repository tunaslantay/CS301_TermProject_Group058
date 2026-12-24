# How to run

Extract the entire ZIP and run the commands below from `CS301_Project_Supplementary_Materials_Group058/Source_Codes`. Use Python 3.11 or newer. The algorithms, experiments and unit tests use only the standard library.

## Set up the build environment

Install coverage.py for coverage measurement and ReportLab for PDF generation. The pinned versions are in `requirements.txt`. Installation needs internet access unless the packages are cached. The Liberation Sans fonts and license are included in `fonts/` and need no system installation.

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install -r requirements.txt

On Windows PowerShell, use `python` instead of `python3` and activate with `.\.venv\Scripts\Activate.ps1`.

## Rebuild the report, presentation and figures

Use a spare extraction if you want to preserve the original files. This command uses the saved measurements, runs the tests with coverage and overwrites the two PDFs at the ZIP root. It also refreshes the graphs, `direct.csv`, `savings.csv` and test and coverage files under `Experiment_Results/evaluation`.

    python3 publish.py evaluation

To reuse the included test and coverage results, run `python3 publish.py evaluation --no-tests` instead. Neither command repeats the timing experiments.

## Files

| File | Content |
| --- | --- |
| polygon.py | brute force, heuristic, polygon checks and random instance generator |
| config.py | input sizes, number of trials and seeds of the experiments |
| measure.py | running time and quality experiments |
| chain_quality.py | compares the chain DP with the optimum on the small inputs |
| replay.py | runs the saved seeds again and compares the areas |
| check_coverage.py | runs the tests and measures the coverage |
| publish.py | builds the report, presentation and graphs |
| figures.py | loads the saved data, calculates statistics and draws the figures for publish.py |
| tests/ | automatic tests |

## Small example

    python3 polygon.py 8 --seed 5 --exact

This prints the area and the vertex order of the sweep (baseline), the heuristic and the brute force algorithm. Do not use `--exact` for more than about 10 points.

## Tests

    python3 -m unittest discover -s tests -v
    python3 check_coverage.py evaluation

## Checking the saved results

    python3 replay.py evaluation --jobs 4

## Running the experiments again

    python3 measure.py newrun
    python3 chain_quality.py newrun

The results are written to `Experiment_Results/newrun`. An existing folder is never overwritten. The areas will be the same, but the running times depend on the computer.

After both commands finish, use `python3 publish.py newrun` to build the PDFs from the new measurements. This replaces the same two PDFs at the ZIP root.

## Result files (Experiment_Results/evaluation)

| File | Content |
| --- | --- |
| raw.csv | all running time measurements (ns) and areas |
| direct.csv | means and 95% confidence intervals used in the report |
| timing.csv | the same measurements with intervals from groups of 4 |
| savings.csv | area reduction compared to the sweep |
| quality.csv, quality.jsonl | small inputs, exact and heuristic results |
| chain_quality.csv | chain DP results on the same small inputs |
| tests.txt, coverage.txt, coverage.json, replay.txt | test outputs |
| graphs/ | figures of the report |

In raw.csv and the quality files, `baseline` is the best sweep and `improved` is the full heuristic. The seeds are longer than 15 digits, so import them as text in Excel.
