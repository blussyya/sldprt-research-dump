"""Read the checked repeated radius bodies without exporting their path or coordinates."""
from pathlib import Path
import hashlib
import json
import math
import os
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / k) for k in ("EXP183", "EXP192", "EXP195", "EXP790")]
from parameters import candidates, features_tag, inputs
from verify_template_radii import favorite, read_parameter

STARTS = (69559, 84726, 99939, 114926)
OWNERS = (69, 132, 149, 170)
WIDTH = 1798
STRUCTURE = (
    (0, 8, "radiusMetres"), (8, 31, "nameTailUnknown"),
    (31, 55, "axisOriginMetres"), (55, 79, "axisOriginCopyMetres"),
    (79, 108, "originTailUnknown"), (108, 180, "rotation"),
    (180, 204, "translationMetres"), (204, 212, "unitScale"),
    (212, 221, "placementTailUnknown"), (221, 227, "radiusPrefix"),
    (227, 279, "displayTextTailUnknown"), (279, 287, "radiusBitCopy"),
    (287, 513, "displayUnknownA"), (513, 521, "radiusBitCopy"),
    (521, 537, "displayUnknownB"), (537, 545, "radiusBitCopy"),
    (545, 1070, "displayUnknownC"), (1070, 1074, "countedPathHeader"),
    (1074, 1278, "utf16WorkbookPath"), (1278, 1322, "pathTailUnknown"),
    (1322, 1326, "signed21Unknown"), (1326, WIDTH, "dimensionTailUnknown"),
)


def read_case(root, maps):
    f, = [f for f in inputs(root, maps) if f["sha"].startswith("636b653d")]
    assert f["version"] == 12000
    s = f["streams"][8]
    assert s["type"] == "Config-N-ResolvedFeatures"
    b = s["data"]
    features = list(candidates(b, features_tag(b)))
    original = 11482
    _, r = read_parameter(b, original - 32, "D1")
    assert r == .0019049999999999998
    def path(off):
        assert b[off:off + 4] == bytes.fromhex("fffeff66")
        v = b[off+4:off+208]
        text = v.decode("utf-16le")
        assert len(text) == 102 and text.endswith(".xls") and chr(92) in text
        return v
    original_path = path(original + 964)
    rows, src, coordinates = [], [], None
    for j, (a, owner) in enumerate(zip(STARTS, OWNERS)):
        f0 = next(f for f in reversed(features) if f[0] < a)
        assert f0[2:] == (owner, f"Sheet-Metal{j+2}")
        assert b[a-42:a-34] == bytes.fromhex("0000768201000000")
        assert read_parameter(b, a-32, "D1") == (a, r)
        assert read_parameter(b, a+WIDTH, "D2") == (a+WIDTH+32, .5)
        assert b[a:a+8] == b[original:original+8]
        assert all(b[a+k:a+k+8] == b[a:a+8] for k in (279, 513, 537))
        assert favorite(b,a+549)
        assert b[a+31:a+55] == b[a+55:a+79]
        point = struct.unpack_from("<3d", b, a+31)
        rot = struct.unpack_from("<9d", b, a+108)
        tr = struct.unpack_from("<3d", b, a+180)
        assert struct.unpack_from("<d", b, a+204) == (1,)
        matrix = [rot[k:k+3] for k in (0, 3, 6)]
        assert all(abs(sum(x*y for x, y in zip(matrix[i], matrix[j])) - (i == j)) < 1e-12
                   for i in range(3) for j in range(3))
        local = [sum(x*y for x, y in zip(v,point))+u for v,u in zip(zip(*matrix),tr)]
        origin_error = math.hypot(*local)
        assert origin_error < 1e-15
        assert b[a+221:a+227] == bytes.fromhex("fffeff015200")
        assert path(a+1070) == original_path
        sign, = struct.unpack_from("<i", b, a+1322)
        assert sign == (21 if j != 1 else -21)
        data = b[a:a+WIDTH]
        src.append(data[:1322] + data[1326:])
        coords = dict(point=point, matrix=matrix, translation=tr)
        assert coordinates is None or coordinates == coords
        coordinates = coords
        fields = [[a+x,a+y,k] for x,y,k in STRUCTURE]
        assert fields[0][0] == a and fields[-1][1] == a+WIDTH
        assert all(l[1] == m[0] for l,m in zip(fields,fields[1:]))
        rows.append(dict(start=a,owner=owner,extent=WIDTH,radius=r,placementOriginError=origin_error,
                         alternateWord=sign,wordOffset=a+1322,copyOffsets=[a+k for k in (279,513,537)],
                         pathOffset=a+1070,fields=fields))
    assert len(set(src)) == 1
    assert b[STARTS[0]:STARTS[0]+WIDTH] != b[STARTS[1]:STARTS[1]+WIDTH]
    return dict(file=f["sha"],version=f["version"],stream=s["id"],original=original,
                originalPath=original+964,pathCodeUnits=102,extension=".xls",pathSHA256=hashlib.sha256(original_path).hexdigest(),
                stableBytesPerRepeat=len(src[0]),rows=rows,geometry=coordinates)


if __name__ == "__main__":
    data=read_case(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE") != "1":
        del data["geometry"]
    print(json.dumps(data,indent=2))
