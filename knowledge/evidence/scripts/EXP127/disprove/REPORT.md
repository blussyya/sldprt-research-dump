# Blind disprove report, 2026-11-30 (EXP-127 claims)

The disprove agent's report as delivered, unedited apart from formatting. The claims it was given are
in `../../../2026-11-30_v0.5-EXP127.md` under "Blind check".

All three claims partly break. The worst finding: near the T limit the rows are about 15 times
further off than claim 2 says. There is also one row point over the bar on 78cfd94 well away from
the T limit.

## How it measured

- Its own reference, not the converter's: its own NURBS evaluator and ball solver, one Newton system
  on the support parameters, S0 + aN0 = S1 + aN1 plus a station plane, so the contacts come out of
  the solve with no foot finder. A radius-0 crease support is solved as a crease point on both of
  its sheets.
- The ball is marched along the exact spine. Each row point is matched to the exact contact curve by
  a 1D Newton along the curve, which gives the distance across the curve. Also measured the other
  way, from exact contact points to the row.
- About 5,300 points per row, then dense looks wherever a row came near the bar.

## Controls

- Evaluator: agrees with the converter's to 0 m inside the knot range and 1e-17 m on the ruled
  extension past it.
- Chart points: every spine chart point of the three faces is solved to within 1.8e-14 m, including
  points far out on the extension (support u 3.15 and -2.25 on 2664).
- Offset sense: with a '-' basis an offset runs the other way. Before flipping it, 13093's chart
  points were 5 mm off; after, 1e-17 m.
- Second method: a brute-force distance to a dense polyline of exact contact points agrees with the
  main measure to 5e-12 m near the T limit and 6e-16 m at the over-bar spot.
- Positive control: contact points pushed a known 5e-9, 1e-7 and 1e-6 m across the curve come back
  at that distance.

## Claim 1: partly holds

- On 78cfd94, faces 2664 and 13194, rows at stations more than 2.3 µm from the T end (arc length
  along the exact spine) are within 1e-8 m almost everywhere; typical maxima 4.93e-9 and 9.86e-9 m.
- Counterexample: a dense look finds row v = 1 of 2664 at 1.035e-8 m around u 0.96934 (eight points
  over 1e-8 at 2e-5 steps). Inside the face, 3.2 mm from the T limit, 4 to 5 µm in from the stations
  nearest vertex 2018. The polyline method confirms it.
  - Probable cause (not tested): next to where support 1's contact crosses that support's u = 0 knot
    edge, about s 1.3618e-3, where the ruled extension begins.
  - The converter's own check samples three points per interval and passed this stretch at 9.80e-9.
  - 13194's row v = 0 is the mirror image; its 4,000-point pass shows 9.86e-9 at u 0.96925; no dense
    look there.
- Read as straight-line distance from the file's T point, the bad zone reaches 3.6 µm; along the
  fitted spine, 3.4 µm.
- 7c6e777 rows: up to 1.97e-6 m over the whole fit (in the margin past vertex 2018), 1.03e-6 m next
  to the T limit, 4.75e-7 m inside the face between the vertices. So "up to about 5.8e-7"
  understates the fit.
- 7c6e777 radial: 9.50e-9 m at most against the exact spine; holds; no dense look.

## Claim 2: fails on the size, partly on the cause

- Within about 2.2 µm of the T end the rows are up to 9.46e-7 m (v = 0) and 1.03e-6 m (v = 1) off on
  78cfd94, not 6.7e-8. The error lies across the curve, in the support surface.
- The fitted spine does double back: its exact station runs up to 0.86 µm past the T end and
  returns. The root cause: the spine is pinned at the file's T point, which is 2.205e-6 m from the
  exact spine. Elsewhere the fitted spine is within 6e-10 m of the exact spine.
- The two offsets touch at the T point to within 1.7e-11 m with parallel normals. The exact
  intersection never reaches it: it turns about 100 degrees with a closest approach of 2.2 µm, the
  shape of a crossing of two branches opened by a tiny gap.
- Inside this zone the reference itself depends on the data at the 1e-11 m level; treat the near-T
  numbers as model-dependent.
- Reported 1.09e-7 holds (1.0914e-7 m for both faces), but it isn't the true maximum: the converter
  checks against its own fitted spine. At u 0, where the true error is 9.46e-7, its check gives
  3e-11. Its 1.10e-7 peak is at u 5.7e-4. It also reads up to 1.96e-8 at u about 0.97, where the
  exact error is 5e-11.
- The whole near-T zone is at u < 1.729e-3, past vertex 2017's station, in the fit's margin; the
  trimmed face doesn't contain it. Vertex 2017 is 1.14e-5 m off the contact curves (tolerance 2e-5).

## Claim 3: holds, close to the bar

- Face 13093 on 78cfd94: rows at most 9.49e-9 m (dense look 8.94e-9 / 9.49e-9). On 7c6e777: 9.37e-9.
- Radial 7.99e-9 and 7.09e-9 m.
- On 7c6e777 the converter reported 7.03e-9, below the 9.37e-9 measured.
- The polyline cross-check wasn't repeated on 13093's crease contact.

## Other faces: incomplete

- head_back 2279, 2274, 2299, 2294 (B-surface and offset supports): reported 9.0e-9 and 9.3e-9 m;
  400-sample check 9.37e-9 and 9.11e-9 m. No dense look.
- head_back cylinder faces 1981 and 1887: the scan said 1.01e-8 and 1.02e-8 m against a reported
  3.5e-9, but this is not reliable: the foot finder didn't converge on cylinders (sideways residual
  7e-5 m).
- The rest of head_face's 302 blend faces: not done.

## Scripts

All in this folder, outputs in `out/`. Reference: `nurbs.js`, `exact.js`, `march.js`. Measurements:
`measure.js`, `radial.js`. Controls: `control1.js`, `chartcheck.js`, `control2.js`. Analysis:
`convcheck.js`, `neart.js`, `vstation.js`, `tbranch.js`, `tfoot2.js`. Scan: `scan.js` (its
analytic-support path is broken). Runners: `runfit.js`, `runmeasure.sh`, `rundense.sh`. `tfoot.js`
used a foot that didn't converge and is replaced by `tfoot2.js`. The fits, marches and JSON results
were in the session's scratch folder and are not kept.

## Next, with more time

1. Fix the analytic-support foot in `scan.js`; redo head_back's cylinder T-limit faces.
2. Dense looks at 2279, 2274, 2299, 2294.
3. Scan all of head_face.
4. Dense look at 7c6e777's radial error near u 0.965.
5. Confirm 13194's counterpart of the 1.035e-8.
6. Test the knot-edge cause by refitting with a section at the crossing.
