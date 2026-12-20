## Scaled exact offset/plane root check

A continuous finite root chain passes on 37 of 38 selected native EDGE records, representing 27 of 28 exact source definitions. The other record, f666f342 EDGE 11249, has a degree-1 direction and an interior knot where the required C² premise fails. This proof refuses the edge rather than assuming a continuous offset normal or inferring that no geometric intersection exists.

The input cohort is all EXP-1477 finite sample traces with 65 solved points, at least one in-cut CHART point and no contrary in-cut witness. It excludes the two repeated contrary traces. All inputs come from selected Config-0 original graphs: 82981f2a (code 6000), 316fc38a (19000) and f666f342 (6000). Each actual EDGE is rebound through its reciprocal FINs to the ordered VERTEX and POINT words. Ten pairs share identical raw controls, knots, signed offset/plane data, ordered vertex and tolerance words, numerical seed rows and withheld witnesses. The replay verifies full equality for each occupant before sharing a certificate. There is no Net or alternate-config transfer claim.

For every proposed rectangle, build exact Bernstein hulls of the occupied nonrational B-spline and its derivative nets, split at knots. Outward evaluations check a nonzero surface normal, opposite signed residuals on the two fixed-coordinate faces and a strict fixed-coordinate derivative over the entire rectangle. A wider candidate bracket or a bisection of the free-coordinate span changes only the proposal. Each accepted neighbouring pair has a separate opposite-sign test in the overlap at its shared boundary. Numerical seeds never establish the root or supply its derivative bound.

| Check | Result |
| --- | ---: |
| Certified boxes across the 37 records | 2,372 |
| Shared boundaries with a separately enclosed root | 2,335 |
| Records using an adaptive subdivision | 4 (two exact definitions) |
| Withheld in-cell CHART positions checked after the proof | 45 |
| Largest directed held-out point error | 1.2413843e−14 m |
| Largest directed endpoint error against unchanged native vertex | 1.85392594479e−10 m |

On this replay, a narrower proposal budget passed 25 records in 21.60 s; the wider budget passed 37 in 30.38 s. Both used six worker processes and certified exact root boxes, not a mesh or dense approximation. These timings exclude raw extraction and do not set a converter performance target. The 45- and 65-digit interval runs are checked for byte equality. All three representative reversed-offset classes still produce different continuous chains. Their endpoint and held-out chart distances are approximately 4.00–4.25 mm, so a root-existence proof alone does not choose the stored edge.

The archived BODY resolution is the binary64 word for 1e−8 m. None of the checked EDGE and VERTEX records supplies a separate tolerance. Neither the observed endpoint discrepancy nor that archived resolution establishes a final serialization tolerance. The proof is local to the admitted subfamily and certified parameter rectangles. It does not establish an offset surface's full trim, extension through a non-C² knot, or converter support.

Run with the public inputs from EXP-1448, EXP-1460 and EXP-1477:

    bash replay.sh "$READER" "$S" "$DUMP_ROOT" "$NET"

Raw native arrays are regenerated in a temporary directory and removed on exit. No display or ghost stream is opened. The frozen reports contain IDs, digests and bounds, not raw spline controls or coordinates.
