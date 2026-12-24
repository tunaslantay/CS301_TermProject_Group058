# Minimum Area Polygonization

CS301 Term Project, Group 058, 2026-2027 Fall

Mehmet Tuna Aslantay, Barış Mert Türegün, Helin Yağmur Çağine

Given a set of points in the plane, we want to connect all of them into a simple polygon with the smallest possible area. The problem is NP-hard. We implemented a brute force algorithm that always finds the minimum, and a heuristic that is fast but does not always find it.

- [Project report](CS301_Project_Report_Group058.pdf)
- [Presentation](CS301_Project_Presentation_Group058.pdf)
- [Source codes](CS301_Project_Supplementary_Materials_Group058/Source_Codes/)
- [Experiment results](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/)

## Algorithms

**Brute force.** Tries all orders of the points, rejects the ones with crossing edges and keeps the smallest area. It takes Θ(n!) time, so we use it only up to 10 points.

**Heuristic.** First it sorts the points in 8 directions and builds one simple polygon for each direction. Then it improves the smallest one:

- up to 24 points: local search with small changes (reversing a group of vertices or moving one vertex)
- more than 24 points: a dynamic programming method that selects the best set of neighbor swaps on the two chains of the polygon

It always returns a simple polygon and takes Θ(n log n) time.

## Results

Gap to the minimum area on 210 random inputs with 4 to 10 points:

| Method | Optimal solutions | Mean gap |
| --- | ---: | ---: |
| Sweep only | 62 / 210 | 64.71% |
| Sweep + chain DP | 82 / 210 | 41.42% |
| Sweep + local search | 178 / 210 | 3.64% |

The heuristic solves 30,000 points in about 0.27 seconds. For large inputs it uses the chain DP, so the 3.64% gap is only valid for small inputs.

## How to run

See [RUN.md](CS301_Project_Supplementary_Materials_Group058/Source_Codes/RUN.md) for the tests and experiments.

To build the report and the presentation again, run these in `Source_Codes`:

    python3 -m pip install -r requirements.txt reportlab==4.4.10
    python3 publish.py evaluation

To create the zip file for SUCourse, run this in the main folder:

    python3 package_submission.py

The folders `original`, `pilot`, `paired` and `first80` are older runs. They are not used in the report and are not added to the zip.
