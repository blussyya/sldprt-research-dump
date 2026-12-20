## Segmented periodic face boundaries, 2026-12-20

Two previously refused torus faces use full isocircles split into 60 and 26 FINs. Each finite FIN agrees with the same analytic circle and advances in the same azimuth direction. The total winding and the face sense select the band over its complement. See Net `92978022` face 71, save code 7000, and `d694ebd1` face 131, save code 15000.

Nine cylinder faces between two azimuth-winding boundaries admit 44 contractible holes. Eight have one occupied axial interval before removing holes. Net `c5c1b541` face 50425, save code 11000, has two occupied intervals in two angular cells and up to 28 holes in an active section. A rule that assigns one lower and one upper height to every azimuth refuses this face.

Check finite FIN endpoints against the native vertices. On an axial line, azimuth is constant. For a circular or elliptic FIN with plane normal not perpendicular to the cylinder axis, the plane equation gives height as `C + A cos(u) + B sin(u)`. Expand the squared radial distance into harmonics to check the FIN lies on the cylinder. For a projected conic `P(t)=C + A cos(t) + B sin(t)`, the sign of `det(P,P')` determines azimuth traversal, and the constant term dominates both sinusoidal terms in these records. The FIN direction agrees with the induced sign.

Partition the periodic azimuth range at FIN endpoints. Inside each open cell, order the outer crossings by height and pair the face-entering and face-leaving orientations. Hole crossings have the reverse signs and subtract an interval. Compare all height differences at the cell endpoints and at any internal stationary value of the sinusoid. This checks the order over each cell rather than only at a sampled ray. The minimum hole-to-band clearance is 0.385 mm, and the two-interval face has at least 24 mm between simultaneously active holes. Reversing just the face sense fails the outer orientation check on all nine.

The two chart seams and the 24/48 sample runs agree on the recovered regions and yield integrated face areas within 3e−17 m². Native FIN endpoint differences reach 1.48e−15 m. The extrema comparisons use f64 arithmetic. Events within 1e−9 rad are grouped; these are open-cell checks and do not define inside/outside for queries on a FIN, at a vertex, or inside that event tolerance. The test does not cover tangent support singularities, non-analytic FINs, or other multiple-winding families. No display data or mesh is used.

Use the pinned reader and fixture inputs from EXP-1454. Set `BRIDGE_PACKET` to `knowledge/evidence/scripts/EXP1460`.

```sh
FIN_STEPS=24 bash replay.sh "$BRIDGE_PACKET" "$READER" "$S" "$ORIGINAL" "$NET" | cmp - regions24.json
FIN_STEPS=48 bash replay.sh "$BRIDGE_PACKET" "$READER" "$S" "$ORIGINAL" "$NET" | cmp - regions48.json
python3 -B audit.py regions24.json regions48.json
```

### Angular event sensitivity

The hole counts by owner are 1, 2, 4, 2, 2, 2, 28, 2 and 1, in proof order. The reports include slab widths, the number of occupied strips, and each active hole's loop ordinal and containing strip ordinal. Comparing grouping thresholds of 1e−12, 1e−9 and 1e−8 rad leaves the checked slabs and areas unchanged. The largest actual event group spans 7.55e−14 rad. At 1e−15 rad, twelve of eighteen face/seam runs refuse because stored angular endpoints that previously grouped together produce extra section events. Eight refusals are unpaired hole crossings and four are unpaired outer crossings. This is why the checks do not call membership at event coordinates exact.

Replay the additional controls by setting `FIN_STEPS=24` and `EVENT_EPS=1e-12`, `1e-8`, or `1e-15` to produce `strict-events.json`, `loose-events.json`, or `ultra-events.json`, respectively. Pass these three files after the two base reports to `audit.py`.
