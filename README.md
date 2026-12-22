# CS301 Term Project · Minimum Area Polygonization

**Group 58** · **Fall 2026–2027** · [Course requirements and report template](Project%20Report%20Template.pdf)

Given a set of points in the plane, connect them into a simple polygon with the smallest possible area. Each point must appear exactly once as a vertex. The last vertex connects back to the first. Edges may meet only at shared endpoints of consecutive edges.

- **Decision problem** — Given a threshold K, does a valid polygon exist with area at most K?
- **Optimization problem** — Which valid ordering of the points minimizes the enclosed area?

For example, take the corners of a square A(0,0), B(4,0), C(4,4), D(0,4) and an interior point E(1,2). Following A → B → C → D → E → A gives an area of 14. Moving E between B and C gives A → B → E → C → D → A, with an area of 10. The same points can enclose different areas.

## Team responsibilities

Code paths below are relative to [the supplementary materials folder](CS301_Project_Supplementary_Materials_Group058/). Replace the member labels with names once roles are agreed. Each member writes their own report sections and prepares the corresponding demo slides.

| Owner | Implementation and deliverables | Report sections |
| --- | --- | --- |
| Member 1 · Geometry and exact solver | Implement area, segment intersection and polygon validation in `Source_Codes/geometry.py`. Test them in `Source_Codes/tests/test_geometry.py`. Build `Source_Codes/brute_force.py` and provide optimal areas for small instances. | 1, 2.1, 3.1 and support for 6 |
| Member 2 · Heuristic and testing | Build `Source_Codes/heuristic.py` and `Source_Codes/local_search.py`. Test feasibility and edge cases in `Source_Codes/tests/test_heuristic.py` using methods covered in class. | 2.2, 3.2 and 7 |
| Member 3 · Data and experiments | Build `Source_Codes/generator.py`. Write scripts in `Source_Codes/experiments/` for timing, quality comparisons, statistics and plots. Save inputs and results with reproducible seeds. | 4, 5 and lead 6 |
| Everyone | Review results, explain limitations and differences between theory and measurements, assemble the report and rehearse the demo. | 8 |

## Algorithm plan

**Member 1** will enumerate vertex orders, reject invalid polygons and retain the smallest area computed using the shoelace formula. Fixing one starting point and skipping reversed duplicates leaves (n − 1)! / 2 candidate cycles for n ≥ 3. Use this solver as the reference for small instances. Explain why the enumeration covers every candidate, derive worst-case time and space bounds, and cite a source for the problem's hardness theorem. Include examples and relevant applications in Section 1.

**Member 2** will start with a proposed heuristic of sorting points by angle around the centroid, then trying reversals of consecutive subsequences. Accept only valid moves that reduce area. Bound the number of attempts by a polynomial in n. Resolve angle ties and points at the centroid before relying on this construction. Prove the starting polygon is valid for the supported inputs and that each accepted move preserves validity. Derive worst-case running time including validation. A formal approximation ratio requires a proof.

Both algorithm owners should include pseudocode and explain their design technique. The exact solver must prove optimality. The heuristic must always return a valid polygon on feasible supported inputs.

## Working together

The repository starts with a Python folder structure. The modules and interfaces below are planned work.

1. **Agree on inputs.** Start with distinct integer coordinate pairs. Decide together how to handle duplicates, collinear points and infeasible inputs. Document these decisions in the generator and tests.
2. **Build in parallel.** Member 1 shares geometry tests first. Member 2 uses the same validator. Member 3 saves small seeded datasets so both solvers can be checked on identical inputs.
3. **Check integration.** Run both solvers on the example above. Verify that each result uses every input point once, has no invalid intersections and reports the recomputed area. The heuristic area must be at least the exact minimum.
4. **Run experiments.** Record the commands, environment, seeds and raw measurements needed to reproduce each figure.

| Proposed Python interface | Return value |
| --- | --- |
| `generate_points(n, seed=None)` | List of n coordinate pairs |
| `polygon_area(polygon)` | Nonnegative area, including the closing edge |
| `is_valid_polygon(points, polygon)` | Whether the ordering forms a simple polygon using exactly the input points |
| `brute_force(points)`, `heuristic(points)` | Pair of ordered vertices and area, with the closing edge implicit |

## Experiments and testing

- **Performance (Section 5)** — Time the heuristic repeatedly across a wide range of sizes, including sizes beyond the exact solver's reach. Exclude input generation and plotting from timing. For each size report a confidence interval [a − b, a + b] at 90% confidence or higher, where a is the mean and b is the half-width. Report b/a and collect enough measurements to achieve b/a < 0.1. Fit a line, plot the measurements and derive the empirical runtime expression. Use log-log axes if appropriate.
- **Quality (Section 6)** — Run both algorithms on the same small instances. For positive optimal areas, compute the percentage gap as `100 × (heuristic_area − optimal_area) / optimal_area`. Plot how the gap changes with input size. Investigate any negative gap.
- **Functional testing (Section 7)** — Include triangles, convex sets, interior points, negative coordinates, angle ties and degenerate cases. Check expected rejection for infeasible inputs and validate every successful result independently of its area gap.

## Group 58 repository layout

Keep drafts in the two named working folders. Export the finished PDFs to the repository root using the filenames shown under Submission.

```text
CS301_Project_Report_Group058/               # Report drafts
CS301_Project_Presentation_Group058/         # Slide drafts
CS301_Project_Supplementary_Materials_Group058/
├── Source_Codes/                            # Geometry, solvers and generator
│   ├── tests/
│   └── experiments/                         # Benchmark and plotting scripts
└── Experiment_Results/
    ├── datasets/                            # Inputs and seeds
    ├── csv/                                 # Measurements and statistics
    └── graphs/                              # Charts and illustrations
```

## Submission

Once the PDFs, source code and results are ready, run `python3 package_submission.py` from the repository root. Check the archive before one member uploads it to SUCourse. The script leaves out drafts, the course template and repository files.

```text
CS301_Project_Submission_Group058.zip
├── CS301_Project_Report_Group058.pdf
├── CS301_Project_Presentation_Group058.pdf
└── CS301_Project_Supplementary_Materials_Group058/
    ├── Source_Codes/
    └── Experiment_Results/
```
