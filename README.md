# Minimum Area Polygonization

**CS301 Term Project · Group 058 · Fall 2026–2027**

How little area can a polygon enclose if its boundary has to visit every point in a given set? This project compares an exact search with two faster ways to find a small polygon. On 210 random point sets small enough to solve exactly, local search reduced the average area gap from **64.71% to 3.64%**.

[Project report](CS301_Project_Report_Group058.pdf) · [Presentation](CS301_Project_Presentation_Group058.pdf) · [Source code](CS301_Project_Supplementary_Materials_Group058/Source_Codes/) · [Experimental results](CS301_Project_Supplementary_Materials_Group058/Experiment_Results/evaluation/)

## Why the order matters

A valid polygon visits each point exactly once and returns to the starting point. Edges can meet only at the shared endpoint of consecutive edges. The challenge is choosing the order of the vertices.

Consider a square with corners A(0, 0), B(4, 0), C(4, 4) and D(0, 4). An extra point E(1, 2) must also lie on the boundary. The original square encloses 16 square units.

| Visiting order | Edge replaced by a detour through E | Area removed | Area enclosed |
| --- | --- | ---: | ---: |
| A → B → C → D → E → A | Left edge | 2 | 14 |
| A → B → E → C → D → A | Right edge | 6 | 10 |

E lies farther from the right edge, so the second detour cuts out a larger triangle. Both polygons are valid, but only the second meets an area limit of 10. Asking whether any polygon meets a given limit is the **decision problem**. Finding the smallest possible area is the **optimization problem**.

## How the algorithms work

**Exact search.** The solver fixes one starting vertex and skips reversed copies of the same cycle. It rejects crossings and overlaps, then uses the shoelace formula to calculate each valid polygon’s area. The smallest area is the true minimum. Even after removing duplicates, 10 points leave 181,440 candidate cycles. This factorial growth limits exact comparisons to small inputs.

**Directional sweeps.** The baseline sorts the points along eight different directions. For each direction, a line through the two extreme points divides the others into two groups. The solver follows one side in sorted order and returns along the other. Each chain advances in one direction, and the chains meet only at their endpoints. The solver keeps the smallest of the eight polygons.

**Improving the best sweep.** The solver chooses an improvement method based on the number of points.

- **Up to 24 points**, local search tries reversing short sections of the polygon and moving individual vertices. Each round accepts the largest area reduction that preserves a valid polygon.
- **Above 24 points**, the solver considers swapping the middle two vertices of each four-vertex section along a chain. Dynamic programming selects the combination of compatible swaps that saves the most area. This step takes linear time after sorting.

Both methods start from a valid polygon and preserve or reduce its area. Neither guarantees the global minimum.

## What the experiments showed

For small inputs, the exact solver gave a reference area for every point set. The **area gap** measures how much larger a solution is than that minimum, expressed as a percentage of the minimum.

| Method | Exact minima reached | Mean area gap |
| --- | ---: | ---: |
| Directional sweeps | 62 of 210 | 64.71% |
| Sweeps followed by local search | 178 of 210 | 3.64% |

The study used 30 uniform random sets at each size from 4 through 10 points. Local search reached every minimum at 4 and 5 points, and 15 of 30 at 10 points. A separate evaluation covered 40 clustered, nearly collinear, convex and grid inputs.

For larger inputs, the comparison measured area saved relative to the sweep baseline, since the exact minimum was unknown. At **30,000 points**, chain optimization reduced area by **13.15% on average** across 160 paired inputs. Mean runtime increased from **226 ms to 269 ms**.

## Verification

A second exhaustive search confirmed all 250 small-instance minima. The test suite also checks geometric edge cases, every feasible subset of a 3 × 3 grid, and the dynamic programming results against exhaustive choices on short chains. Replaying all 1,760 timing inputs reproduced the recorded areas and vertex sets for both solvers.

The [reproduction guide](CS301_Project_Supplementary_Materials_Group058/Source_Codes/RUN.md) contains the setup, test and experiment commands.
