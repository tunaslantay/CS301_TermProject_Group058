# CS301 Term Project · Minimum Area Polygonization

**Group 58** · **Fall 2026–2027** · [Course requirements and report template](Project%20Report%20Template.pdf)

Given a set of points in the plane, connect them into a simple polygon with the smallest possible area. Each point must appear exactly once as a vertex. The last vertex connects back to the first. Edges may meet only at shared endpoints of consecutive edges.

- **Decision problem** — Given a threshold K, does a valid polygon exist with area at most K?
- **Optimization problem** — Which valid ordering of the points minimizes the enclosed area?

For example, take the corners of a square A(0,0), B(4,0), C(4,4), D(0,4) and an interior point E(1,2). Following A → B → C → D → E → A gives an area of 14. Moving E between B and C gives A → B → E → C → D → A, with an area of 10. The same points can enclose different areas.

## Local demo

Use Python 3.11 or later. The solvers and tests use only the standard library.

```sh
cd CS301_Project_Supplementary_Materials_Group058/Source_Codes
python3 polygon.py 5 --seed 58509 --exact
python3 -m unittest discover -s tests -v
```

The exact search checks one orientation of each cycle and minimizes the shoelace area. The baseline keeps the smallest of eight sweep polygons. Small sets use bounded reversals and vertex relocation. Large sets use dynamic programming to combine noninterfering chain swaps. The demo shows a 9.22-fold baseline area ratio falling to 1.00 after local search.

## Suggested division for review and presentation

| Member | Responsibility | Sections |
| --- | --- | --- |
| Person1 | Explain the problem, hardness proof, geometry checks and exhaustive search. Verify small optima. | 1, 2.1, 3.1 |
| Person2 | Demonstrate sweeps and local improvements, prove validity and explain functional testing. | 2.2, 3.2, 7 |
| Person3 | Explain the generator, confidence intervals, fitted curve and quality comparison. | 4, 5, 6 |
| Everyone | Discuss limitations and review the final submission. | 8 |

## Files and results

- [Report](CS301_Project_Report_Group058.pdf) and [presentation](CS301_Project_Presentation_Group058.pdf)
- [Reproduction instructions](CS301_Project_Supplementary_Materials_Group058/Source_Codes/RUN.md) for polygon.py, measure.py and publish.py
- [Experiment results](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/) include the uniform holdout, structured cases and randomized timing blocks. Local search matched 178 of 210 fresh uniform optima, versus 62 for the baseline.

## Lecture alignment

The report connects test design and confidence intervals to Lecture 10, dynamic programming to Lecture 12, segment intersection to Lecture 15 and deterministic versus randomized behavior to Lecture 16. The seven-point chain example is an isolated subroutine test.

- [Measured coverage](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/coverage.txt) covers the solver, measurement code and configuration. The [detailed results](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/coverage.json) separate statements from branch destinations.
- [Direct Student intervals](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/direct.csv) and [batch intervals](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/timing.csv) use the same recorded timings.
- [Setup, coverage and full replay commands](CS301_Project_Supplementary_Materials_Group058/Source_Codes/RUN.md) use the pinned dependencies in `requirements.txt`. The [full replay](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/replay.txt) confirmed both solver areas and vertex sets across 1,760 inputs.

## Submission

Set the CS301_NAMES environment variable to the three real names, rebuild the PDFs and review the names. From the repository root run `python3 package_submission.py`. One member uploads the resulting CS301_Project_Submission_Group058.zip to SUCourse. The archive contains both PDFs and CS301_Project_Supplementary_Materials_Group058 with Source_Codes and Experiment_Results.
