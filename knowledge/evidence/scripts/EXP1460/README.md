## Native periodic bands and curve cuts, 2026-12-20

FIN orientation selects the band on 158 native torus faces with two full isocircle boundaries. The numerical torus/cylinder trace locates 156 transverse EDGE cuts and 70 more with a T LIMIT. A curve's LIMIT and its EDGE vertices are separate records. Use ordered vertex positions to cut the selected branch.

For two torus isocircles, unwrap consecutive FIN angles and identify the winding direction. Match each supporting circle's radius, centre and normal to the analytic torus chart. The oriented lower boundary runs forward in u for a band that grows in v, or backward in v for a band that grows in u. The upper boundary has the opposite sign. The complement violates both signs. The 24- and 48-step runs agree on the selected widths and areas. Fifty-five selected intervals cross the angular seam. Two opposite-winding faces with multi-FIN boundaries remain outside this check.

The curve runs use a 0.2 nm midpoint check and a 5e−16 m projection criterion. Both values are numerical controls, not whole-curve error bounds. At a mixed LIMIT, trace from L toward T using the ordered support normals and their saved senses. The 2 nm terminal cap passes 56 of 70; the 10 nm cap passes 69. The remaining edge, `678a73af` edge 3137, passes at 30 nm. The final point is the original native T vertex, not a Newton projection of it. The chart is used only after choosing the branch.

For the terminal bridge, bound distance to each analytic support separately. At the segment midpoint let `rho` be radial distance to the support axis and `w` the torus section radius measured from its centre circle. Each is 1-Lipschitz. Subtract half the segment length from `rho` and, on the torus, from `w` to bound them below on the full segment. For cylinder signed distance the Hessian norm is bounded by `1/rho_min`; for torus signed distance it is bounded by the larger of `1/rho_min` and `1/w_min`. This follows from the two tangential curvature factors of those distance fields. Add `H*length^2/8` to the larger endpoint residual to bound the signed residual along the bridge. The largest result with the reported f64 allowance is 3.699e−14 m. The allowance is a numerical margin, not a directed-rounding enclosure. All 70 unique EDGE owners have BODY `res_linear` of 1e−8 m. The vertex and edge tolerance fields in these records decode to null. The bridge check does not measure distance to a mathematical intersection at the singularity and does not justify continuation through it.

### Replay

Use dump `3655ffb5ef4e340f1416608f4230c4af6f4f0ec8` and reader `7fc7a2ef7e6567f1b3360a39a019e6d87377764b`. The independent inputs come from the [pinned SLDPRT-Net archive](https://github.com/anonymous22666aaai/SLDPRT-NET/tree/73b11399fc75e534b745b906f306eb8f27a0f773). Extract its `sub_datset.rar` into a fresh directory with `python3 -B extract_sldprt.py sub_datset.rar net-parts`. No fixture or coordinate is part of this packet. The manifest pins file hashes, save codes, selected configuration IDs and face counts from the earlier native inventory. It retains 192 hashes absent from these replay input folders.

Use the frozen reader and dump checkouts, then from this directory run:

```bash
set -eo pipefail
replay() {
  mode=$1
  expected=$2
  bash run.sh "$mode" ../reader-7fc7a2e ../research/knowledge/evidence/scripts     '../research/test files original' ../net-parts | cmp - <(xz -dc "$expected.json.xz")
}
export FIN_STEPS=24
replay periodic-face periodic24
export FIN_STEPS=48
replay periodic-face periodic48
export TRIM_CHORD_METRES=2e-10
replay precision-mixed precision-mixed
replay cut-transverse cut-transverse
replay cut-mixed-terminal10 cut-mixed-terminal10
replay cut-3137-terminal30 cut-3137-terminal30
replay bridge bridge
```

Adjust checkout paths as needed. The loader opens only the chosen ordinary native partitions, LocalBodies or the legacy native body stream, never DisplayList or GhostPartition.
