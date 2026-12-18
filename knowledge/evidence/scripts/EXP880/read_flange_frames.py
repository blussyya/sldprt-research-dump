"""Read the checked code-16000 archive frames. The triples are in metres."""
from pathlib import Path
import json
import math
import os
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ("EXP183", "EXP192", "EXP195", "EXP790")]
from parameters import candidates, features_tag, inputs
from verify_template_radii import read_parameter


def literal(name):
    return struct.pack("<3H", 65535, 1, len(name)) + name.encode()


TARGETS = {"f6e650c0", "49282cec", "16cf9b74"}
FLANGE = literal("moMultiEdgeFlangeDataPerEdge_c")
FRAME = literal("moLinearEdgeGeom_c")


def read_archive(root, maps):
    out = []
    for part in inputs(root, maps):
        if part["sha"][:8] not in TARGETS:
            continue
        assert part["version"] == 16000
        s, = [s for s in part["streams"] if s["type"] == "Config-N-ResolvedFeatures"]
        b = s["data"]
        start, = [m.start() for m in re.finditer(re.escape(FLANGE), b)]
        assert struct.unpack_from("<H", b, start - 2)[0] == 1
        hdr = start + len(FLANGE)
        atoms = struct.unpack_from("<2I", b, hdr + 13)
        assert atoms[0] == atoms[1]
        geom, = [m.start() for m in
                 re.finditer(re.escape(FRAME), b[hdr:hdr + 1000])]
        p = hdr + geom + len(FRAME) + 4
        assert b[p - 4:p] == bytes(4)
        v = struct.unpack_from("<15d", b, p)
        U, V, A, B, C = [v[i:i + 3] for i in (0, 3, 6, 9, 12)]
        assert abs(math.hypot(*U) - 1) < 1e-12 and abs(math.hypot(*V) - 1) < 1e-12
        assert abs(sum(x*y for x, y in zip(U, V))) < 1e-12
        features = list(candidates(b, features_tag(b)))
        parent, = [f for f in features if f[0] < start and f[3] == "Edge-Flange1"]
        child, = [f for f in features if parent[0] < f[0] < start and f[3] == "EdgeBend1"]
        for match in re.finditer(rb"\xff\xfe\xff\x02D\x001\x00", b[child[0]:start]):
            try:
                rp, r = read_parameter(b, child[0] + match.start() - 2, "D1")
            except (AssertionError, ValueError, struct.error):
                continue
            assert r == .0007366
            break
        else:
            raise AssertionError("No typed EdgeBend D1")
        out.append(dict(file=part["sha"], stream=s["id"], classAt=start,
                        start=p, owner=parent[2], child=child[2], radiusAt=rp,
                        earlierAtom=atoms[0], secondAtom=atoms[1], radius=r,
                        xyz=[U, V, A, B, C]))
    assert {q["file"][:8] for q in out} == TARGETS
    return out


if __name__ == "__main__":
    rows = read_archive(*map(Path, sys.argv[1:]))
    if os.environ.get("NATIVE") != "1":
        rows = [{k: v for k, v in q.items() if k != "xyz"} for q in rows]
    print(json.dumps(sorted(rows, key=lambda q: q["file"])))
