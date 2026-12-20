"""Check whether both saved ray tuples survive without their operand order."""
from collections import Counter, defaultdict
import base64
import json
import math
import struct
import sys

LENGTH = 1e-9
ANGLE = 1e-9
pending = defaultdict(list)
for row in json.load(open(sys.argv[1]))["rows"]:
    if not row["fullTurn"] and row["flag"] == 0:
        pending[row["file"], row["stream"]].append(row)
rows = []
counts = Counter()
for line in sys.stdin:
    file_id, stream, code, raw, _ = json.loads(line)
    selected = pending.pop((file_id, stream), [])
    if not selected:
        continue
    data = base64.b64decode(raw)
    def xyz(offset):
        return struct.unpack_from("<3d", data, offset)
    def scalar(offset):
        return struct.unpack_from("<d", data, offset)[0]
    for row in selected:
        r = row["earlier"]
        p = row["firstAt"][0] - 48
        directions = (xyz(p), xyz(p + 24))
        expected = [tuple(a-b for a, b in zip(xyz(r+j), xyz(r+j+24))) for j in (56, 104)]
        def rays(shift):
            return [tuple(v*scalar(p+48+16*k+shift) for v in u)
                    for k, u in enumerate(directions)]
        def error(values):
            return [max(math.dist(a, b) for a, b in zip(v, expected))
                    for v in (values, values[::-1])]
        pred = rays(0)
        errors = error(pred)
        assert (errors[0] <= LENGTH) == (row["reconstructedErrorMetres"] <= LENGTH)
        shifts = [error(rays(d)) for d in (-4, -2, 2, 4, 8)]
        flipped = error([tuple(-v for v in u) for u in pred])
        a, b = pred
        turn = math.atan2(a[0]*b[1] - a[1]*b[0], sum(v*w for v, w in zip(a, b)))
        angle = scalar(r + 298)
        plus = abs(math.remainder(turn - angle, math.tau))
        minus = abs(math.remainder(turn + angle, math.tau))
        assert all(math.isfinite(v) for v in errors + flipped + [plus, minus])
        result = [j for j, v in enumerate(errors) if v <= LENGTH]
        bits = [all(struct.pack("<3d", *a) == struct.pack("<3d", *b)
                    for a, b in zip(values, expected)) for values in (pred, pred[::-1])]
        for j in result:
            key = ("direct", "reverse")[j]
            counts[key + "BitExact"] += bits[j]
            counts[key + "NumericalZero"] += errors[j] == 0
        counts["seen"] += 1
        counts["direct"] += result == [0]
        counts["reverse"] += result == [1]
        counts["both"] += result == [0, 1]
        counts["neither"] += not result
        counts["positiveTurn"] += plus <= ANGLE
        counts["negativeTurn"] += minus <= ANGLE
        counts["shiftedReadMatches"] += sum(v <= LENGTH for pair in shifts[:4] for v in pair)
        counts["secondSlotMatches"] += sum(v <= LENGTH for v in shifts[4])
        counts["negatedMatches"] += sum(v <= LENGTH for v in flipped)
        rows.append(dict(file=file_id, stream=stream, code=code, start=row["start"],                          directionsAt=[p, p+24], coefficientsAt=[p+48, p+64], angleAt=r+298,
                         unorderedPairPass=bool(result), errorsMetres=errors, exactBits=bits,
                         shiftedErrorsMetres=[[v if math.isfinite(v) else None for v in pair] for pair in shifts], negatedErrorsMetres=flipped,
                         positiveTurnErrorRadians=plus, negativeTurnErrorRadians=minus))
assert not pending
print(json.dumps(dict(counts=counts, rows=sorted(rows,key=lambda z:(z["file"],z["stream"],z["start"]))),
                 sort_keys=True,separators=(",",":")))
