## Circular FINs clipped by neighbouring blends, 2026-12-20

The ten circular FINs not recovered by the two-contact rule all lie in `0739c559`, save code 8000. Native adjacency accounts for the missing contact on these finite arcs. Eight arcs retain one nominal contact; two retain neither. Treating them as full nominal contact-to-contact arcs moves an endpoint by 0.332–3.055 mm.

Each clipped endpoint is a shared native vertex on a different FIN of the same blend face. Twelve endpoint incidences join six INTERSECTION edges shared with neighbouring blend faces. Eight incidences use blend/plane intersection records. The stored vertex agrees with that plane within 1.61e−18 m. Four incidences use blend/BLEND_BOUND records, and each BLEND_BOUND's saved blend reference equals the surface ID of the neighbouring face across that FIN. All twelve vertices agree with a saved intersection LIMIT and a chart sample within 7.21e−16 m. The circular section edge itself has a cylinder across it in these ten cases.

This reconstructs why the finite arc ends before its nominal contact. It does not evaluate a full blend/BLEND_BOUND intersection or prove the neighbouring patch everywhere. Use the actual stored EDGE vertices to trim the circular arcs.

Run the following with the same reader and fixtures as the ellipse-spine replay:

```sh
{ cat "$EXP1460_PACKET/native-input.cjs" check-nested.cjs; } |
  node - "$READER" "$S" "$DUMP_ROOT" "$NET" <(xz -dc "$EXP1460_PACKET/manifest.json.xz") |
  cmp - nested.json
python3 -B nested-audit.py nested.json
```

The evidence gives native IDs, edge types, owner checks and distances without serializing geometry coordinates.
