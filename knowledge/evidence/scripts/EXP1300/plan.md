# Saved owner check for six uncovered rectangles (2026-12-19)

Start only with the six EXP-1297 rectangle IDs whose 20 nm coplanar intersection has zero area in the paired STL. Keep the seventh near-rounding case separate. Read active native ownership before comparing any exact exported sibling. Check the selected configuration, native solid BODY pointer and in-part attribute, the shell's forward/back membership, and whether the face appears in the ordinary shell chain. Check the same fields on exact sibling rectangles. Do not assign meaning to other fields or infer an export setting from coverage.

Use the exact three-corner pair comparisons from EXP-1297 as the independent STL witness. One exact sibling on the same native BODY is enough to rule out complete body omission for that case. A same-shell match further limits that explanation. The test does not diagnose absence of an individual face without independent face-level evidence.
