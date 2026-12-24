# How to run

Python 3.11 or newer is needed. The algorithms and experiments only use the standard library. The coverage report needs coverage.py:

    python3 -m pip install -r requirements.txt

Run all commands in the `Source_Codes` folder. On Windows, use `python` instead of `python3`.

## Files

| File | Content |
| --- | --- |
| polygon.py | brute force, heuristic, polygon checks and random instance generator |
| config.py | input sizes, number of trials and seeds of the experiments |
| measure.py | running time and quality experiments |
| chain_quality.py | compares the chain DP with the optimum on the small inputs |
| replay.py | runs the saved seeds again and compares the areas |
| check_coverage.py | runs the tests and measures the coverage |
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
