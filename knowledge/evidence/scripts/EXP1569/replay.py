"""Read the adjacent saved unit rays in the scoped angular-topology records."""
from collections import Counter, defaultdict
from pathlib import Path
import base64
import json
import lzma
import math
import struct
import sys

scripts, scope = map(Path, sys.argv[1:3])
mode = sys.argv[3]
empty = bytes.fromhex("fffeff00")
old = {(h, i, a): b for row in json.loads(scope.read_text()) for h, i, _, a, b in row["rows"]}
pending = defaultdict(list)
for row in json.load(lzma.open(scripts / "EXP1208" / (mode + "-angular-rays.json.xz")))["rows"]:
    h, i, r = row["file"], row["stream"], row["start"]
    if mode == "net" or (h, i, r + 306) in old:
        pending[h, i].append((r, row))
rows = []
counts = Counter()
for line in sys.stdin:
    h, i, code, raw, _ = json.loads(line)
    selected = pending.pop((h, i), ())
    if not selected:
        continue
    b = base64.b64decode(raw)
    def xyz(at):
        return struct.unpack_from("<3d", b, at)
    def scalar(at):
        return struct.unpack_from("<d", b, at)[0]
    for r, typed in selected:
        a = r + 306
        counts["anchorsRead"] += 1
        end = old.get((h, i, a), len(b))
        anchors = (b[a:a+4] == empty and b[a+212:a+228] == empty*4
                   and b[a+78:a+84] == bytes.fromhex("010000000000") and scalar(a+70) == -25
                   and b[a+320:a+328] == empty*2 and b[a+340:a+344] == empty)
        if not anchors:
            counts["framingRefused"] += 1
            continue
        p = a + (389 if code == 10000 else 393)
        if p + 48 > end or b[p-3:p] != bytes.fromhex("010001"):
            counts["tailFramingRefused"] += 1
            continue
        angle = scalar(r + 298)
        def check(p):
            u, v = xyz(p), xyz(p+24)
            if not all(map(math.isfinite, u + v)):
                return None
            unit = max(abs(math.hypot(*w)-1) for w in (u,v))
            residual = abs(math.remainder(math.atan2(u[0]*v[1]-u[1]*v[0], sum(x*y for x,y in zip(u,v)))-angle, math.tau))
            return unit,residual
        def passes(k):
            return k is not None and max(k)<=1e-9
        result = check(p)
        shifts = [check(p+d) for d in (-8,-4,-2,2,4,8)]
        counts["framed"] += 1
        counts["angleAndUnitPassed"] += passes(result)
        counts["shiftedMatches"] += sum(passes(v) for v in shifts)
        prior = []
        measured = []
        for delta in (56,104):
            w = tuple(x-y for x,y in zip(xyz(r+delta),xyz(r+delta+24)))
            measured.append(w)
            prior.append(tuple(x/math.hypot(*w) for x in w) if math.hypot(*w)>0 else None)
        errors = []
        if None not in prior:
            pair = [xyz(p), xyz(p+24)]
            for sign in (1,-1):
                for v in (pair, pair[::-1]):
                    errors.append(max(math.dist(tuple(sign*x for x in w),z) for w,z in zip(v,prior)))
        counts["earlierOrderDirect"] += bool(errors) and errors[0]<=1e-9
        counts["earlierOrderReverse"] += bool(errors) and errors[1]<=1e-9
        counts["earlierNegatedDirect"] += bool(errors) and errors[2]<=1e-9
        counts["earlierNegatedReverse"] += bool(errors) and errors[3]<=1e-9
        flag = struct.unpack_from("<H", b, p-5)[0]
        slot = {0:48, 1:56}.get(flag)
        def scaled(offset):
            uv = [xyz(p), xyz(p+24)]
            w = [tuple(x*scalar(p+offset+16*j) for x in u) for j,u in enumerate(uv)]
            def difference(v):
                e = max(math.dist(a,z) for a,z in zip(v,measured))
                return e if math.isfinite(e) else None
            return [difference(w), difference(w[::-1])]
        def matching(v):
            return sum(x is not None and x <= 1e-9 for x in v)
        magnitudes = None
        if slot is not None and p+80 <= end:
            exact = scaled(slot)
            wrong = scaled(104-slot)
            nearby = [scaled(slot+d) for d in (-4,-2,2,4)]
            counts["coefficientComparison"] += 1
            counts["coefficientPass"] += matching(exact)==1
            counts["otherSlotMatches"] += matching(wrong)
            counts["shiftedCoefficientMatches"] += sum(matching(v) for v in nearby)
            magnitudes = dict(flagAt=p-5, flag=flag, offsets=[p+slot,p+slot+16],
                              errorsMetres=exact, otherSlotErrorsMetres=wrong, shiftedErrorsMetres=nearby)
        rows.append(dict(file=h, stream=i, code=code, start=a, directionsAt=p,
                         angleAt=r+298, checkedChord=bool(typed.get("rayChord")),
                         passed=passes(result), pairResiduals=result, shiftedResiduals=shifts,
                         earlierDirectionResiduals=errors, magnitudes=magnitudes))
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda z:(z["file"],z["stream"],z["start"]))),allow_nan=False,sort_keys=True,separators=(",",":")))
