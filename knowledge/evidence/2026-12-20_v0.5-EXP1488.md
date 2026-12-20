## Native finite-edge evidence census, 2026-12-20

The selected native graphs contain 5,643 INTERSECTION edges. Published source-geometry checks account for 3,034 finite EDGE cuts at the historical 1 nm endpoint comparison and 203 complete closed edges without a finite vertex pair. This census does not measure whole-file conversion or tessellation.

| Finite EDGE support pair | Original | Independent Net | Total |
| --- | ---: | ---: | ---: |
| Cone/plane | 511 | 947 | 1,458 |
| Cylinder/cylinder | 197 | 493 | 690 |
| B-spline/plane | 351 | 0 | 351 |
| Cylinder/torus | 122 | 25 | 147 |
| Cylinder/swept | 3 | 158 | 161 |
| Cone/cylinder | 50 | 63 | 113 |
| Plane/torus | 72 | 42 | 114 |
| Total | 1,306 | 1,728 | 3,034 |

The earlier absence of a certificate in this index does not prove an edge unsupported. The selected face graphs cover 215 original and 999 independent Net parts (142,707 edges, 61,348 faces). Of those edges, 131,008 have an explicit analytic curve, 6,056 have an explicit parametric curve and 2,179 rely on native FIN geometry because they lack a primary EDGE curve. The last count can overlap a representation class. Procedural blend faces number 630; this inventory does not certify a complete patch. Twenty admitted parts have multiple configuration IDs; only the selected native graph is included. The underlying membership run contains three additional parts with no admitted face graph.

The index separates 23 prefix certificates, seven analytic or exact-rectangle cases above the 1 nm stored-vertex comparison, and three finite two-turn cuts without direct in-range chart ordering. None contribute to 3,034. EXP-1483 proves an exact unique root through 356 rectangles; 351 pass the measured finite-edge tests. EXP-1484 proves positive discriminant and orientation over 114 directed plane–torus cuts, with stored-vertex residuals kept separate. EXP-1485 admits 161 swept intervals with strict hull margin, both native vertex upper bounds at or below 1 nm and no contrary in-range chart point. Charts outside a finite cut do not extend it. No included result requires stored vertices to equal the supported curve exactly, or tests decimal STEP output or mesh sampling.

Use the pinned reader and fixture corpus from EXP-1448. From this directory, with an up-to-date public dump checkout:

```bash
S="$DUMP/knowledge/evidence/scripts"
bash replay.sh "$READER" "$DUMP" "$NET" "$S" | cmp - <(xz -dc census.json.xz)
python3 -B audit.py edge-keys.json.xz census.json.xz | cmp - summary.json
python3 -B sources.py "$S" | cmp - <(xz -dc edge-keys.json.xz)
```

Mandatory replay uses public EXP-1448 membership and the public EXP-1460 loader, plus the frozen redacted key snapshot. The source-pin command reconstructs the snapshot from public evidence. Keys match full file hashes, native EDGE IDs and support types, plus native curve IDs where present. All keys join to the same selected native graphs; none require display or ghost data. The row proof contains only identifiers and aggregate counts.
