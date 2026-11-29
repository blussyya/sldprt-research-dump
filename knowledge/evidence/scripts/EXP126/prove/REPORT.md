# Blind prove report, 2026-11-29 (EXP-123, 125, 126 claims)

The prove agent's report as delivered, unedited apart from formatting. The claims it was given are
in `../../../2026-11-29_v0.5-EXP126.md` under "Blind check".

Short version: claim 1 fails as stated (the radial numbers hold, but the explanation and two of its
numbers don't). Claim 2 holds. Claim 3 holds for the code and fails for the chart points. Claim 4
holds; one number differs a little (7.43e-9, not about 7.3e-9). Claim 5 holds.

Bar: 1e-8 m for every fitted curve and surface.

References: `ref.js`, independent of the converter's geometry: its own NURBS basis and derivatives,
its own extension past the knot range, parametric offsets S + d·n, and Levenberg-Marquardt solves on
exact residuals. Spine of 2664 and 13194: OA(uA,vA) = OB(uB,vB) with the point held in a normal
plane. Spine of 13171/13093: six equations (crease point on both crease surfaces, |c − k| = r,
c − k normal to the crease, station plane). Crease: offset(15923) ∩ bspline 15500. The converter is
used only to read the body (readBrep + native.build) and to produce the fits under test.

## Controls (all passed)

- Evaluator: B-spline points equal the converter's to 0 m and tangents to 4e-14 relative, on 7
  B-surfaces.
- Vertices: every vertex on faces over 4589, 4590, 15909, 15910 and 15923 lies within its stored
  tolerance (worst at 0.022 of its tolerance).
- Chart points: all Parasolid chart points lie on their offsets within 5e-17 m; the solvers land
  back on every chart point within 6e-16 m (spines 5689 and 17190, crease 16795, ball spine 16794).
- Built points: points built exactly r, r + 1e-7 and 5e-8 from the spine read back within
  2e-17 m; points built 1e-7 off a contact, off the crease, or off a fitted patch read 1e-7
  within 2e-17 m.
- Edge vertices: all lie within their tolerances of the exact curves.

## Claim 1: fails as stated

ddbfd8f, faces 2664 and 13194, fitted patch to the exact pipe (radial): max 9.77e-9 m, 0 of
419,727 samples over the bar (t ≥ 0.0005). The worst point (u 0.965) gives 9.773e-9 m from the
exact solver too.

Along the arc, over the bar: near the far end (u 0.97 to 1.0; vertex 2018 is at u 0.983, so partly
inside the face), the boundary row v=0 is up to 1.42e-6 m from the exact support-0 contact curve.
Exact contact points are up to 1.51e-6 m from the patch. Patch points go up to 5.1e-7 m past the
contact arc. The converter's surface check measures only radial distance, so it cannot see this.

Spine: the fitted spine is within 9.3e-10 m of the exact intersection, except within about 2.4 µm
of the T limit. In that stretch the two offsets are within 2.3e-10 m of each other over a ±4 µm
box; the intersection is ill-conditioned there and has two branches. The traced exact branch is up
to 2.2e-6 m from the fitted spine there, yet every fitted spine point there is within 6.3e-11 m of
both offsets. The fitted spine also doubles back about 0.19 µm along itself in its first knot
interval.

The 6.645e-8 m figure is the converter's own reported spine-fit error, checked against its own
corrector points. Near the T limit those points scatter 1e-7 to 5.3e-5 m from the fitted spine,
all within about 5e-9 m of both offsets. Nothing near 6.6e-8 m was measured, so "the spine is about
6.6e-8 m off" is not reproduced. "What is left is the spine's error" also fails: the patch's worst
radial point (u 0.965) sits where the spine is 3.6e-12 m off.

d5667a7: the converter reports 1.03e-4 m. The exact solver finds radial errors of at least 6.3e-5 m
(in the dense window 22,608 of 65,641 samples didn't converge and were left out, so a lower bound).
Exact contacts are up to 4.38e-4 m from the patch. Points of the patch sit far from their own
sections: u 0.4174 lies next to spine station t 0.023, not 0.302. The cause holds: its contact
points were not feet. They ran to the knot edge (u = 0 on 4590 and u = 1 on 4589, where the true
feet are at 0.49 and 0.51), 3.15e-4 m from the true foot and 1.49e-3 m off the normal. The spine is
identical in both commits. The fast dense pass (`radial-fast.js`) gave invalid numbers for d5667a7
(it landed on local minima), marked invalid in `radial-fast.out`.

## Claim 2: holds

Edge 1371 on ddbfd8f (converter reports 7.68e-9 m): fitted to exact is 7.10e-9 m max over 2001
samples, none over the bar; exact to fitted 3.66e-9 m. The edge's end station is 4.2 µm from the
T point, outside the ill-conditioned stretch. The scratch copy gives the same.

## Claim 3: holds for the code, fails for the chart points

Code: ddbfd8f evaluates S + Su·a + Sv·b + Suv·a·b at corners (0 m from a bilinear model), and
d5667a7 evaluates S + Su·a + Sv·b (0 m from a plane model). Chart points: none of the 14 chart
points (or the limits) of spines 5689 and 17190 has a foot past a corner on either support; the ones
outside the range (chart0, 5 and 6, and the limits) are past an edge only. There both models are the
same and the points lie on them within 5e-17 m, so "not on S + Su·a + Sv·b" is false. Under the
plane model the corner region holds spurious near-feet at 6.13e-6 m (chart6) and 7.1e-8 m
(chart5), matching the 6.1e-6 m in the code comment; that a solver settled on one is a guess.

## Claim 4: holds

| | ddbfd8f reported | ddbfd8f measured | samples over bar | with the change, reported | with the change, measured |
|---|---|---|---|---|---|
| Edge 11196 | 9.67e-9 | 1.29e-8 m | 80 of 2001 | 9.44e-9 | 9.30e-9 m, none over (max at vertex 12317, pinned, itself 9.30e-9 m off) |
| Edge 11197 | 9.85e-9 | 1.19e-8 m | 17 | 7.43e-9 | 7.43e-9 m, none over |

## Claim 5: holds

Edge 11180 is 9.65e-9 m from the crease on ddbfd8f and 7.58e-9 m with the change, no samples over
the bar in either. The change also refits 11180 (reported 7.44e-9).

## Not checked

- No full `procedural.resolve` (stopped twice by load and restarts). The fits come from a harness
  that copies resolve's calls (blendSurface per face, an SP_CURVE on that face's fit, the fin
  fallback); the reported errors match the claims, but the harness isn't checked against a resolve.
- Edge 1364 not fitted directly; its gap to the patch comes from the exact contact-to-patch measure.
- The exact rolling-ball surface within about 2.4 µm of the T limit can't be pinned at 1e-8 m in
  double precision.

## Scripts

All in this folder, with a `.out`, `.log` or `.json` next to each. Reference geometry: `ref.js`.
Controls and set-up: `control-eval.js`, `crease-check.js`, `explore.js`. Claim 3: `chart-corner.js`,
`chart-minima.js`, `corner-code.js`. Claim 1 fits: `fit-face.js`, `measure-face.js`,
`face-detail.js`, `radial-fast.js`, `worst-check.js`. Claim 1, T end: `t-end.js`, `t-end2.js`,
`t-map.js`, `conv-corrector.js`. Claims 2, 4, 5: `fit-edges.js`, `measure-edges.js`,
`t-station.js`. The code snapshots it used (git archive of ddbfd8f and d5667a7) were in the
session's scratch folder and are not kept.
