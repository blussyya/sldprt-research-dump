# The offset uses the basis surface sense

Original 0739c559, save code 8000, configuration 0. On raw FACE 6253, EDGE 7023 and EDGE 7055 bind through opposed FINs to their literal CYLINDER peers. The OFFSET basis is B_SURFACE 6994, with sense minus. The 2D chart B_CURVE records have sense plus. The saved offset is about −4.826 mm. The wrong sign comes from applying the chart sense to the offset distance.

| EDGE | Endpoint order | Signed radial difference, metres |
| --- | --- | ---: |
| 7023 | wrapper start to end | +2.48384263135782e−5, −7.80625564189565e−18 |
| 7055 | wrapper start to end | +1.99493810623402e−17, −4.61273811700834e−18 |

The probe independently resolves the raw chart wrapper, evaluates the exact saved UV order by de Boor recursion, and evaluates the counted homogeneous grid with V varying fastest. Reordering the controls changes all four normals. Exact and pinned binary64 normals point to the same side. All four normals are strictly nonzero. Perturbing the endpoint parameters inward stays in the same knot cell, where positive homogeneous weights and a nonzero endpoint normal keep the offset continuous from that side. The near-end tests agree. No clamp or extrapolation is part of the comparison.

Reversing only the offset sign to the chart B_CURVE sense reproduces millimetre-scale discrepancies. The correct sign leaves one approximately +24.838 µm difference and three much smaller strictly nonzero differences. The proof stores exact outward radial intervals and tests coincidence by a signed radical identity. Small nonzero is not an equality or an accepted tolerance. These are endpoint tests, not a whole chart or surface claim.

Use the inputs and reader from EXP-1448. The probe reads only the ordinary native geometry via EXP-1460 and directly applies the counted knot roles. No raw coordinates are written to the report, and no display or Ghost streams are read.

    bash replay.sh "$READER" "$S" "$DUMP" "$NET"
