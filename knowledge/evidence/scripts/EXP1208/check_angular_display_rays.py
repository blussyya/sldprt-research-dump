from collections import Counter, defaultdict
import gzip
import json
from math import atan2, dist, hypot, isfinite, tau
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parent
for parent in BASE.parents:
    if (parent / "EXP183" / "arrays.py").is_file():
        sys.path.insert(0, str(parent / "EXP183"))
        break
else:
    sys.path.insert(0, str(BASE / "research" / "knowledge" / "evidence" / "scripts" / "EXP183"))
from arrays import inputs

LENGTH = 1e-9
ANGLE = 1e-9
UNIT = 1e-12
TYPE = "Config-N-ResolvedFeatures"


def subtract(a, b):
    return tuple(x-y for x, y in zip(a, b))


def between(a, b):
    x, y, z = a
    u, v, w = b
    return atan2(hypot(y*w-z*v, z*u-x*w, x*v-y*u), x*u+y*v+z*w)


def frames(paths):
    out = defaultdict(set)
    for path in paths:
        for r in json.loads(gzip.decompress(path.read_bytes())):
            if r[-1] is None:
                continue
            offsets, copy = r[-1]
            start = offsets[-1]
            assert copy-start == 298
            out[r[0], r[1]].add((r[2], start, copy))
    return out


def fields(b, start, copy):
    def point(j):
        return struct.unpack_from("<3d", b, start+j)

    def scalar(j):
        return struct.unpack_from("<d", b, start+j)[0]

    U = point(0)
    mode = scalar(24)
    A, C, B, D = (point(j) for j in (56, 80, 104, 128))
    a, d = scalar(298), scalar(274)
    if not all(map(isfinite, (*U, mode, *A, *C, *B, *D, a, d))):
        return {"notFinite": True}
    axis = abs(hypot(*U)-1)
    M, N = subtract(A, C), subtract(B, D)
    pair = dist(C, D)
    zero = hypot(*M) == 0 or hypot(*N) == 0
    norm_error = None if zero else abs(between(M, N)-min(a%tau, (-a)%tau))
    chord = dist(A, B)
    def equal_at(j, expected, tol):
        v = scalar(j)
        return isfinite(v) and abs(v-expected)<=tol
    first = {
        "unit": axis <= UNIT, "axisInXY": U[2] == 0, "axisError": axis,
        "mode": mode if mode in (-1.5,-0.5,0.5,1.5,2.5,3.5) else "other",
        "minusOne": scalar(48) == -1, "centreCopiesByBits": b[start+80:start+104] == b[start+128:start+152],
        "centresEqualWithin1Nm": pair <= LENGTH, "zeroRay": zero,
        "rayAngleMatches": norm_error is not None and norm_error <= ANGLE,
        "chordMatches": abs(chord-d)<=LENGTH, "nonzeroChord": chord > LENGTH,
        "angleCopyBits": b[start+274:start+282] == b[copy:copy+8],
        "fullTurn": abs(a-tau)<=ANGLE, "zeroPoints": not any((*A,*C,*B,*D)),
        "otherZeroFields": all(v==0 for v in (scalar(8),scalar(16),scalar(40))),
    }
    if first["centresEqualWithin1Nm"] and first["rayAngleMatches"] and first["nonzeroChord"] and first["chordMatches"] and not first["angleCopyBits"]:
        first["rayChord"] = True
        first["angleResidualRad"] = norm_error
        first["lengthResidualMetres"] = abs(chord-d)
        first["chordShifted2"] = sum(equal_at(j,chord,LENGTH) for j in (272,276))
        first["halfChordMatches"] = abs(chord/2-d)<=LENGTH
        first["shiftedChordMatches"] = abs(chord+1e-6-d)<=LENGTH
    return first


def main(root, maps, dest, frame_paths):
    pending = frames(frame_paths)
    result = []
    counts = Counter()
    by_code = defaultdict(Counter)
    for f in inputs(root, maps):
        for s in f["streams"]:
            for code, start, copy in sorted(pending.pop((f["sha"], s["id"]), ())):
                assert s["type"] == TYPE and code == f["version"]
                assert copy+8 <= len(s["data"])
                record = fields(s["data"], start, copy)
                result.append(dict(file=f["sha"], stream=s["id"], code=code, start=start, end=copy, **record))
                counts["records"] += 1
                by_code[code]["records"] += 1
                for k, v in record.items():
                    if isinstance(v,bool) and v:
                        counts[k] += 1
                        by_code[code][k] += 1
                if record.get("rayChord"):
                    counts["chordShifted2"] += record["chordShifted2"]
    assert not pending, len(pending)
    result.sort(key=lambda r:(r["file"],r["stream"],r["start"]))
    output=dict(counts=counts, byCode=by_code, rows=result)
    dest.write_text(json.dumps(output,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps({"counts":counts,"max":{k:max((r[k] for r in result if k in r),default=0)
                                                 for k in ("axisError","angleResidualRad","lengthResidualMetres")},
                      "byCode":{k:c["records"] for k,c in by_code.items()}},sort_keys=True))


if __name__ == "__main__":
    a,b,c,*p = map(Path,sys.argv[1:])
    main(a,b,c,p)
