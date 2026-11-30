# Blind prove report, 2026-11-30 (EXP-127 claims)

The prove agent's report as delivered, unedited apart from formatting. The claims it was given are in
`../../../2026-11-30_v0.5-EXP127.md` under "Blind check". Part: f666f342 (head_face). Bar: 1e-8 m.

## Verdicts

- Claim 1: partly holds. The 7c6e777 half holds. On 78cfd94 one row is just over the bar, 3 mm
  from T.
- Claim 2: partly holds. The size of the bad region (about 2.2 to 2.4 µm) and the reported
  1.09e-7 m hold. The 6.7e-8 m fails against the exact contact curves: the rows there are about
  1e-6 m off. "Doubles back along itself" is a sharp hook, not a retrace.
- Claim 3: holds, with little margin.

## Reference

- Its own rational B-spline evaluator, foot finder and Newton solvers with finite-difference
  Jacobians. Spine and contacts solved together: S0 + r n0 = S1 + r n1, plus a station plane.
- For 13093 the crease contact is the crease point K nearest the ball centre, K on both the 2 mm
  offset of 15923 and on 15500.
- Offset sides from the file (d times the basis sense, along the natural normal), confirmed by
  Parasolid's chart points.
- Supports past their knot range use the linear extension, bilinear in a corner (the converter's
  formula). The T region lies in the v-extension of both supports.
- Fits from each commit's own `blendSurface` at 1e-8.
- Rows sampled at 2,200 to 3,100 u values (10 per knot span, 2,000 uniform, log-spaced near u 0),
  measured both ways.

## Controls (all pass)

- Evaluator: agrees with the converter's on the supports and the fitted surfaces to 0 m.
- Spine chart points on the exact spine to 3.5e-15 m for 2664/13194 (5 of 7; the other two are the
  T point and an L-end point outside the fitted range); all 9 of 13093's to 4.2e-17 m.
- Contact charts: edge 1364 14/14 within 5.7e-14 m, edge 1371 6/6 within 2.5e-13 m; the same on the
  mirror face. Crease chart: 11 points within 4.9e-17 m.
- Synthetic offsets: points built 1e-9 to 5.8e-7 m off a contact measure back within 1.7e-4
  relative; a point 1e-8 m along the curve measures 2e-11 m; points r + d from the spine within
  3e-9 relative.
- Second method on the peaks: dense exact polylines (stations at most 5.3 nm apart) and the row at
  du 2e-7 agree with the main method.

## Claim 1 (face 2664; 13194 matches to the printed digits, rows swapped)

- 78cfd94 reported 1.0914e-7 m.
- Row v = 0: past t 5.41e-4 on the fitted spine (where it meets the exact spine, 2.205 µm from T),
  max 4.93e-9 m.
- Row v = 1: max 1.0355e-8 m, over the bar, at u 0.96935, about 3.0 mm from T, inside the face
  (its far vertex is at u about 0.9706). Both ways 1.0355e-8 / 1.0354e-8; two samples over. Likely
  cause: next to where the contact leaves support 4589's knot range (u 0 of 4589, at row u about
  0.9706). The converter's three samples per interval fall either side of the peak (about 9.6e-9 m
  at u 0.96924).
- 78cfd94 radial: max 5.6e-10 m.
- 7c6e777 reported 6.645e-8 m. Rows inside the face, past the hook: 5.69e-7 (v = 0) and 6.10e-7 m
  (v = 1), matching "about 5.8e-7". In the 2% the fit runs past the far vertex, row v = 0 reaches
  1.61e-6 m at u 0.9795. 7c6e777 radial: 9.76e-9 m.

## Claim 2

- The exact spine never reaches T. Parasolid's T point is 1.68e-11 m inside one offset and outside
  the other. Where the offsets' normals are parallel (6e-11 m from T) the gap is 3.36e-11 m. The
  intersection passes T at 2.205 µm and turns away by about 90 degrees. No exact station is nearer
  T than 2.205 µm.
- The fitted spine (the same on both commits) starts exactly at T heading 77 degrees off the spine
  direction, toward the other branch, goes 2.23 µm across, turns about 129 degrees and joins the
  exact spine at t about 5.5e-4. It doesn't retrace itself.
- Rows in that hook on 78cfd94: up to 9.46e-7 (v = 0) and 1.03e-6 m (v = 1) from the exact contact
  curves, 169 to 189 samples over.
- Rows against the feet of the converter's own fitted spine: within 9.2e-10 m. Neither reference
  gives 6.7e-8 m.
- Caveat: moving one support's offset by -3.36e-11 m pulls the closest approach from 2.2 µm to
  7e-8 m and moves contacts 3 µm from T by about 8.5e-7 m. Within a few µm of T the exact geometry
  depends on 1e-11-level detail, including how the B-surfaces extend past their range.

## Claim 3 (face 13093, no T limit)

- 78cfd94: rows 8.938e-9 and 9.491e-9 m (near u 0.533); radial 7.99e-9; reported 9.45e-9.
- 7c6e777: rows 8.806e-9 and 9.367e-9; radial 7.09e-9; reported 7.03e-9.

## Not checked or not trusted

- How Parasolid extends B-surfaces is unknown. The T region and the far end of 2664/13194 lie in the
  extensions; chart points fit the linear extension to about 1e-12 m, which doesn't prove it.
- `sensitivity-T2.js` is not trusted (it printed the same distance at every distance from T); the
  numbers come from `sensitivity-T.js`.
- Which converter sample gives the reported 1.09e-7 m wasn't traced.

## Scripts

All in this folder, outputs under `out/`. `lib.js` (evaluator, Newton, foot finder), `exact.js`
(exact spine and contacts), `fitdump.js` and `runfits.sh` (the fits on both commits), `ctl1.js`,
`ctl1b.js`, `probe-13093.js` (controls), `p127-measure.js` (main measurement), `bands.js` (hook,
face, past the far vertex), `p127-peak.js` (dense second method), `saddle.js` (the gap at T),
`explore-T.js`, `explore-T2.js`, `spinecheck.js`, `spineshape.js` (the spine near T),
`p127-convref.js` (rows against the converter's own spine), `sensitivity-T.js`, `sensitivity-T2.js`,
`p127-vertices.js` (the face's vertices on the rows).
