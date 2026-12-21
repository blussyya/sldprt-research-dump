import json
import sys

out = []
for part, stream, frame, digest, rows in json.load(open(sys.argv[1])):
    slots = []
    for row in rows:
        for key, role in (
            ("form", "localNurbsSurface.surfaceFormCode"),
            ("self", "localSurfaceData.selfIntersectionCode"),
        ):
            offset, _ = row[key]
            slots.append([offset, offset + 1, role, 1809, "plain"])
    slots.sort()
    assert all(b[0] >= a[1] for a, b in zip(slots, slots[1:]))
    out.append([part, stream, frame, digest, slots])
assert sum(len(x[-1]) for x in out) == 1686
print(json.dumps(out, separators=(",", ":")))
