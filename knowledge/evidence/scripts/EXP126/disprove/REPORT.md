# Blind disprove report, 2026-11-29 (EXP-123, 125, 126 claims)

The disprove agent's report as delivered, unedited apart from formatting. The claims it was given
are in `../../../2026-11-29_v0.5-EXP126.md` under "Blind check".

## Verdicts

- Claim 1 fails, except the d5667a7 part, which holds. Radially the ddbfd8f fit is better than
  the claim says. The face boundary is worse. The 6.6e-8 attributed to the spine is the
  converter's own reported number.
- Claim 2 holds.
- Claim 3 partly holds. The code part is true. The evidence part fails: none of those chart points
  lies past a corner.
- Claim 4 holds.
- Claim 5 holds.

## References and controls

All references are built in the supports' own parameters, with no nearest-point solver. A spine
point is O1(u1,v1) = O2(u2,v2) in a given plane. A contact is the B-surface point at the same
(u,v). For blend 15483 the spine is offset15478 at 2 mm from the exact crease, and the crease is
offset15921 ∩ bspline15500. The B-spline evaluator is the agent's own (NURBS Book A2.3/A4.4).

Controls:
- The agent's evaluator matches the converter's inside the knot range: 0 m on points, 2e-16 on
  derivatives.
- Parasolid's chart points lie on its exact spines and creases to 1e-15 to 1e-17: spines 5689 and
  17190, 15483's spine and crease, and three more crease blends (15498, 4178, 4172).
- ddbfd8f's own contacts equal its exact contacts to 7.8e-15 m at 227 spine points.
- Faces 2664 and 13194 (mirror images) give identical numbers.
- Edge 11196's own Parasolid fin is 1.37e-6 m from its exact contact, inside its 3.5e-6 tolerance.

## Claim 1 (face 2664 on ddbfd8f; 13194 identical)

The converter reports 6.645e-8, which is its spine fit error.

| Check (dense) | Result |
|---|---|
| Fitted surface to exact pipe, radial (9009 points) | max 9.66e-9, under the bar |
| Boundary row v=1 to exact contact 1 (2001 points) | 1.82e-7 short of the contact; 144 over 1e-8 |
| Boundary row v=0 to exact contact 0 (2001 points) | 3.8e-7 beyond the contact at the vertex station; 137 over 1e-8 |
| Exact contact 0 to fitted surface, inside the face | 7.26e-8; 70 of 2001 over 1e-8 |
| Exact contact 1 to fitted surface, inside the face | 1.83e-7; 129 of 2001 over 1e-8 |
| Fitted edges 1371 / 1364 to the fitted surface | 1.8e-7 inside the face; 5.8e-7 where 1371 runs past vertex 2017's station; 71 / 45 of 1001 over |

The worst points sit 20 to 40 µm before vertex 2018, where the spine leaves the supports' u knot
ranges (4589 at 2.9995e-3 m from T, 4590 at 3.0253e-3 m). Row errors of about 9e-8 also sit at
the near vertex.

The fitted spine is within 1.2e-10 of the exact intersection over the whole face. It is over 1e-8
only in its first 1.5 µm, at Parasolid's T point. The face itself starts 26 µm from T.
- The T point is 2.2e-6 m from the exact intersection. It is 1.7e-11 off each offset, and the
  normals there are 1.5e-8 rad apart. The true intersection passes 2.2 µm from T and turns away.
- The converter's own corrector is 5.1e-6 from its fitted spine at t = 1e-4.

So the residual is not the spine's error. It is the boundary rows sliding along the arc, and the
converter cannot see that: blendSurface checks only the radial distance to its fitted spine.

d5667a7:
- Reported 1.03e-4 reproduces.
- Measured independently: radial 4.5e-5; exact contacts up to 3.0e-4 m from the fitted surface.
- d5667a7's contact feet are up to 3.2e-4 m off the exact contacts, inside the knot range.
- The fitted spine is identical on both commits.
- d5667a7 plus only the corner term still gives 1.03e-4.
- ddbfd8f minus the corner term gives a bit-identical surface (control-point difference 0).
- So the foot-solver fix alone explains it.

## Claim 2

Edge 1371 on ddbfd8f is 3.91e-9 m from the exact contact (1000 samples), and 3.67e-9 in the other
direction. Both ends are on the exact curve.
- Vertices 2018 and 2017 are 3.66e-5 and 8.7e-6 m off the curve. Their tolerances are 5.7e-5 and
  2.0e-5.
- The end at 2017 is 1.15e-5 m from the vertex, not 8.7e-6. It sits about 8 µm along the curve
  past the vertex's nearest point.
- On d5667a7 the same edge was 2.55e-4 m off, while the converter reported 7.5e-9.

## Claim 3

Spine 5689's chart6 is its end L, and its foot on 4589 is at u -2.2468, v 0.86435: past the u edge
only; v is inside by 0.0014.
- d5667a7's own foot for that point lands past the corner, at u -2.1958, v 0.859955. That offset
  point is 6.13e-6 m from the chart point, which is where the claim's 6.1e-6 comes from.
- The flat corner patch of S + Su a + Sv b folds 6.13e-6 m nearer to the point than the true foot.
- At the true foot both rules give the same point, to 9.8e-18 m. So these chart points cannot tell
  the two corner rules apart.
- Scan of all of f666f342 (6259 chart points): 5955 inside the range, 72 past a u edge, 230 past a
  v edge. Only 2 are past a corner, by 4e-21 of the range (rounding level), and there the two rules
  agree to 1.4e-17.
- For faces 2664 and 13194 the corner term changes nothing.
- Without it, converter feet past the u edge land on the fold: 62 of 227 spine points are 2.5e-4 m
  off, beyond the face's fit range. That makes the term a valid foot-solver fix. It does not show
  it is Parasolid's rule.

## Claim 4

| Edge | ddbfd8f measured | ddbfd8f reported | Scratch copy measured |
|---|---|---|---|
| 11196 | 1.294e-8 (40 of 1000 over) | 9.67e-9 | 9.30e-9 |
| 11197 | 1.193e-8 | 9.85e-9 | 7.43e-9 |

- Scratch 11196's max is at vertex 12317, which is itself 9.30e-9 off the exact contact; the fit is
  pinned there. Its interior max is about 3.3e-9.
- The scratch edges stay within 1e-8 of their own fitted surface: 9.1e-9, 7.2e-9 and 7.5e-9
  (11196, 11197 and 11180).
- Face 13171's rows are within 9.7e-9 of the exact contacts.

The same change on other edges made nothing worse:
- 11184: 3.59e-8 on ddbfd8f (reported 6.98e-9), 9.91e-9 with the change.
- 1204: 1.08e-8 to 9.83e-9.
- 11178: 9.0e-9 to 6.5e-9.
- 1539: 8.8e-10 to 3.6e-12.
- 11860 (blend 15058): reported only, 2.6e-9 to 3.6e-9; no reference for it.

## Claim 5

Edge 11180 against the exact crease, checked both ways: 9.65e-9 on ddbfd8f and 7.58e-9 with the
change. Vertex 12056 is 7.1e-9 off the crease and the fit is pinned to it.

## Other faces

On the other 16 two-offset blend faces of f666f342, d5667a7 and ddbfd8f report the same errors, to
about 1e-17. These are reported numbers only, not measured independently.

## Scripts

All in this folder. Libraries: geo.js, exact.js, spines.js, spineB.js, spineBgen.js, load.js. Fit
drivers: fit-run.js, compare-trees.js. Controls: control-geo.js, control-spine5689.js,
control-B.js, control-Bgen.js. Claim 1: measure-face-A2.js, measure-face-A3.js, compare-spine.js,
tend.js, face2664-end.js, face2664-start.js, feet-test.js, edge-on-surface.js,
edge-on-surface-prof.js. Claim 2: measure-edge-A.js. Claim 3: claim3-charts.js, claim3-chart6.js,
claim3-converter-feet.js, claim3-corpus.js. Claims 4 and 5: measure-edge-B.js, measure-edge-Bgen.js,
measure-face-B.js, measure-face-Bgen.js. The fitted JSONs and the hybrid converter trees (h-ab:
d5667a7 plus only the corner term; h-away: ddbfd8f minus the corner term) were in the session's
scratch folder and are not kept. `run-outs.sh` (a re-run of the quick checks) was queued and did
not run: the session's worker restarted.

## Next, with more time

- Add a tangential (along-arc) row check to blendSurface, then re-measure every blend face, both
  ways.
- Look for real corner chart points in head_back, the only other part with blends on B-surfaces.
- Measure the 16 other two-offset faces and the d5667a7 crease fits independently.
- Find out why edge 1371's end overshoots vertex 2017.
