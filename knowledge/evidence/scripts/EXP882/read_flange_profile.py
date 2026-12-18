"""Read the checked profile line slots, dimensions and saved placement."""
from pathlib import Path
import json
import math
import os
import re
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / name) for name in ("EXP183", "EXP192", "EXP195", "EXP790", "EXP880")]
from arrays import arrays
from parameters import candidates, features_tag, inputs, keyword, short
from read_flange_frames import TARGETS, read_archive
from verify_template_radii import read_parameter
from virtual import recover

BAR = 1e-9
HEAD = bytes.fromhex("5d67cece72ef")
SCALARS = {"f6e650c0": (.06, 51461), "49282cec": (.05, 103363), "16cf9b74": (.05, 189234)}


def read_profiles(root, maps):
    out = []
    frame = {r["file"]: r for r in read_archive(root, maps)}
    for f in inputs(root, maps):
        key = f["sha"][:8]
        if key not in TARGETS:
            continue
        q = frame[f["sha"]]
        s, = [s for s in f["streams"] if s["id"] == q["stream"]]
        b, code = s["data"], f["version"]
        tag = features_tag(b)
        F = list(candidates(b, tag))
        n, = [j for j, x in enumerate(F) if x[2] == q["owner"] and x[3] == "Edge-Flange1"]
        sk, end = F[n + 1], F[n + 2]
        assert sk[3].startswith("Sketch") and end[2:] == (q["child"], "EdgeBend1")
        normal = list(arrays(b, code))
        recovered, _ = recover(b, code, normal)
        row, = [r for r in normal + [r[0] for r in recovered] if sk[0] < r[0] < end[0]]
        a, z, ps, ls, arcs, _ = row
        assert not arcs
        points = [struct.unpack_from("<2d", b, r[3] + 2) for r in ps]
        lines = [struct.unpack_from("<3H", b, r[3]) for r in ls]
        assert [l[2] for l in lines] == [0] + [1]*4 + ([0]*2 if key == "f6e650c0" else [])
        assert len(ps) == (10 if key == "f6e650c0" else 4)
        coverage = sorted(j for l in lines[1:5] for j in l[:2])
        assert coverage == [0, 0, 1, 1, 2, 2, 3, 3]
        old, new = [sorted(points[i][0] for i in l[:2]) for l in lines[:2]]
        assert all(abs(points[i][1]) < BAR for l in lines[:2] for i in l[:2])
        assert old[0] <= new[0] and new[1] <= old[1]
        height = points[2][1]
        assert height > 0 and points[3][1] == height
        assert all(abs(x - y) < BAR for x, y in zip(sorted(points[j][0] for j in (2, 3)), new))
        poses = []
        for m in re.finditer(re.escape(HEAD), b[z:end[0]]):
            p = z + m.start() + 8
            v = struct.unpack_from("<13d", b, p)
            R = [v[i:i + 3] for i in (0, 3, 6)]
            if v[-1] != 1 or not all(math.isfinite(q) for q in v) or any(abs(sum(x*y for x, y in zip(R[i], R[j])) - (i == j)) > 1e-12
                                  for i in range(3) for j in range(3)):
                continue
            poses.append(p)
        p, = poses
        assert b[p:p + 104] == b[p + 173:p + 277]
        assert b[p + 165:p + 173] == bytes.fromhex("0000000000000001")
        pose = struct.unpack_from("<12d", b, p)
        terms = [(at, n, struct.unpack_from("<d", b, at)[0])
                 for a0, _, at, n in short(b, tag, code) if sk[0] < a0 < end[0]]
        _, kw = keyword(next(s for s in f["streams"] if s["type"].startswith("KeyWords")))
        d7, d7at = SCALARS[key]
        assert read_parameter(b, d7at - 32, "D7") == (d7at, d7)
        assert end[0] < d7at < q["classAt"]
        assert kw["D7@Edge-Flange1"] == kw["D7@EdgeBend1"] == {str(round(1000*d7))}
        dimensions = []
        if key == "f6e650c0":
            assert len(terms) == 6
            for n, ids, inset in (("D1", (4, 5), old[1]-new[1]), ("D2", (2, 6), new[0]-old[0])):
                oldTerm, active = [(at, v) for at, name, v in terms if name == n and at in (29833,29974,30256,30397)]
                rows = []
                for at, measurement in (oldTerm, active):
                    assert read_parameter(b, at - 32, n) == (at, measurement)
                    hs = [struct.unpack_from("<HHII", b, at + 43 + k*12) for k in range(2)]
                    assert all(tag0 == 0x811B and minus == 0xFFFFFFFF and zero == 0 for tag0, _, minus, zero in hs)
                    assert tuple(h[1] for h in hs) == ids
                    x = [points[lines[j][0]][0] for j in ids]
                    assert all(abs(points[lines[j][0]][0] - points[lines[j][1]][0]) < BAR for j in ids)
                    rows.append([at, measurement, abs(abs(x[0] - x[1]) - measurement)])
                assert rows[0][2] > 1e-6 and rows[1][2] <= BAR
                assert abs(active[1]-inset) < BAR
                assert kw[n+"@"+sk[3]] == {"50"}
                dimensions.append(dict(name=n,slots=ids,field=active[0],distance=active[1],
                                       competingField=oldTerm[0],competingDistance=oldTerm[1],
                                       competingError=rows[0][2]))
        else:
            assert not terms and old == new
        out.append(dict(file=f["sha"],stream=s["id"],profile=sk[2],profileAt=a,
                        parent=q["owner"],child=q["child"],height=height,poseAt=[p,p+173],
                        base=old,new=new,d7=d7,d7At=d7at,dimensions=dimensions,
                        frame=q,pose=pose,baseline=[points[i] for i in lines[0][:2]]))
    return sorted(out,key=lambda x:x["file"])


if __name__ == "__main__":
    rows = read_profiles(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE") != "1":
        rows = [{k:v for k,v in q.items() if k not in ("frame","pose","baseline")} for q in rows]
    print(json.dumps(rows))
