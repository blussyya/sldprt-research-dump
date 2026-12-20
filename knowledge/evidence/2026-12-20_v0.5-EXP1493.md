## Native torus/cylinder EDGE census, 2026-12-20

All 303 admitted edges have a literal native INTERSECTION basis in the selected graphs. There are 247 original edges (120 legacy and 127 Config-0) and 56 independent Net Config-0 edges. None uses a TRIMMED_CURVE wrapper, although the enumerator follows wrappers. This extends the previous 226-edge predicate input by 77 original edges.

For each candidate, bind the raw EDGE record to the identified frozen reader edge, then follow the paired FINs in source order to VERTEX and POINT. Validate reciprocal FIN pointers, record senses and the two ordered underlying support pointers. Check the source vertex coordinate words against the frozen graph before constructing the numerical input. The stored words in the 226 earlier cases agree with the previous extraction. Two H/H edges in code-15000 part `10459a56`, EDGE 6010 and 6067, have no native vertex pair and do not enter the finite parameter tests. The other 75 additions bind directly. Of those, 46 are L/L and 29 L/T. There is no ambiguous raw binding in this scope.

| Reused check | Result on the 75 new bound edges |
| --- | --- |
| Parallel-axis analytic interval | 16 full cuts, all in `10459a56`; 32 ambiguous vertex signs and 27 not exactly parallel |
| Perpendicular-axis analytic interval | Two prefix-only cuts, both in `2f121983`; 73 not exactly perpendicular |
| Meridian chain | Four full chains in `f666f342`; 23 stops and 48 parallel axes outside method scope |
| Whole finite cuts at the historical endpoint comparison of 1 nm | 18 (16 parallel and two meridian) |

Eight of the parallel cases choose the longer directed arc. All 128 held-out in-range chart points agree within 2.286e−17 m. The largest stored vertex discrepancy is 2.049e−17 m. The two accepted meridian edges, 11724 and 1670, have a vertex bound of 0.764 nm and eight in-range chart points between them within 1.973e−15 m. Edges 11720 and 1669 close the root chain but exceed 1 nm at one vertex, with a bound of 2.131 nm. Repeating all four chains at 75 digits reproduces the 55-digit rows; reversing the EDGE direction stops all four chains. Prefix bounds do not certify the rest of the edge.

These are finite branch and source endpoint checks, not exact binary64 vertex equality, tessellation parity, a whole-file conversion result, or support for all torus and cylinder arrangements. No DisplayList or GhostPartition data were used. CHART values are read only after the source bind and are withheld from branch selection by the three interval predicates.

Run `bash replay.sh "$READER" "$S" "$DUMP_ROOT" "$NET"` with the reader and fixture archives pinned by EXP-1448. This uses the public loader and the redacted EXP-1456 keys for the prior scope, the three published interval scripts, and mpmath 1.3.0. The raw coordinate material is written only to a temporary directory during replay and removed on exit. This packet contains only the redacted binding and outcome records.
