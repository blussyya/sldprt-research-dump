# Compare the saved display and paired STL grids (2026-12-19)

All eight existing paired STL files have denser curved grids than the display in their corresponding SLDPRT files. One fitted normalized chord budget predicts all six held-out STL grids, but that budget does not equal the fitted display budget.

## Read the same native surfaces in both checks

Read the binary STL counts and require the length to equal 84 plus 50 bytes per facet. Interpret coordinates as millimetres. Undo the positive-space translation using the negative limits of the native box, where present. Treat a facet as cap geometry if all its vertices lie within 10 nm of a native cap plane. The remaining vertices lie within 1.26 nm of their native curved support. Their angular addresses differ from uniform chart ticks by at most 0.987 µrad. The quarter torus has one extra meridian angle on the end rims; exclude it from the count of regular angular stations.

| Shape | Saved curved grid | Paired STL curved grid | Curved STL facets per file |
| --- | ---: | ---: | ---: |
| Cone | 48 | 55 | 55 |
| Sphere | 68 × 34 | 77 × 39 | 5,852 |
| Full torus | 74 × 40 | 85 × 46 | 7,820 |
| Quarter torus | 26 × 55 | 30 × 63 | 3,782 |

Both releases show the same curved counts in the table. The cone caps have 53 and 55 STL facets in the 2011 and 2022 files; the two quarter-torus caps together have 124 and 128. The same curved counts do not establish identical STL payloads.

## Refit only the tolerance

Keep the directional budget split from [the display check](../../2026-12-19_v0.5-EXP1242.md). Fit `0.025D/Q`, the older formula, on the existing SW2011 C13 and C14 exports. Index 52 is the only integer that gives both observed counts. Keep it fixed for the six remaining STLs. It matches their curved counts; index 40, which fits the display counts, matches none.

The shared STL interval for tolerance divided by the part diagonal is [0.000480471, 0.000480840). Under the modern denominator, only the continuous interval from 61.2404 exclusive to 61.2903 inclusive maps into those bounds; no integer does. Neither index was recovered as a saved setting. The two fitted budgets are empirical descriptions of those meshes.

## Not checked yet

The translation, scale and grid tests cover these eight existing exports. They do not infer export preferences, reproduce STL order or vertex bits, or identify a source field for selecting either budget. No new export is required to repeat this check.

Run [the paired STL comparison](compare_paired_stl_grids.cjs) with `FROZEN_READER ORIGINAL_FIXTURE_ROOT` and compare [the result](paired_stl_grids.json). The wrapper in the display check runs it too. Two runs produce identical results.
