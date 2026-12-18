"""Read the support face envelopes and paired cut-reference points."""
from pathlib import Path
import json
import math
import os
import struct
import sys
import zlib

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / k) for k in ("EXP183", "EXP192", "EXP195", "EXP790")]
from parameters import candidates, features_tag, inputs, keyword
from verify_template_radii import read_parameter, tag

F = "636b653d020890e544423e36604f432298235b56415ade5a3f1a0cef02f5f71e"
ROWS = (
    (119, 131, (49260, 52643), 49593, (51812, 52461), 54003, 54564, (54930, 54954, 55092, 55116), 56105),
    (133, 148, (57109, 61177), 57444, (60297, 60934), 62451, 63012, (63306, 63330, 63468, 63492), 64481),
)
GUID = bytes.fromhex("231dd571da8148a2a85898b21b89ef99")
T = 1e-9


def read(root, maps):
    f, = [f for f in inputs(root,maps) if f["sha"] == F]
    assert f["version"] == 12000
    s = f["streams"][8]
    assert s["type"] == "Config-N-ResolvedFeatures"
    cfg = f["streams"][3]["data"]
    assert cfg[50081:50099] == "Thickness".encode("utf-16le")
    stock, = struct.unpack_from("<d",cfg,50121)
    assert stock == .0012192
    b = s["data"]
    names = list(candidates(b,features_tag(b)))
    _, keys = keyword(next(s for s in f["streams"] if s["type"].startswith("KeyWords")))
    literal = tag("moEndSpec_c")
    o = []
    for j,(sk,owner,(a,z),w,poses,e,q,values,d2) in enumerate(ROWS,1):
        assert (a,sk,f"Sketch{j+8}") in [(p,k,n) for p,_,k,n in names]
        assert b[a:w].find(GUID)<0
        assert (z,owner,f"Cut-Extrude{j}") in [(p,k,n) for p,_,k,n in names]
        assert b[w+4:w+20] == GUID
        compressed, = struct.unpack_from("<I",b,w+24)
        data = b[w+28:w+28+compressed]
        dec = zlib.decompressobj()
        expanded = dec.decompress(data)
        assert dec.eof and not dec.unused_data and expanded.startswith(b"PS")
        assert len(expanded) == 2138
        frame_end = w+28+compressed
        assert frame_end < min(poses) < max(poses) < z
        if j==1:
            assert b[e-len(literal):e] == literal
        else:
            assert b[e-2:e] == bytes.fromhex("ba83")
            assert b[e:e+26] == b[54003:54029]
        mode, direction = struct.unpack_from("<I",b,e+16)[0], struct.unpack_from("<I",b,e+10)[0]
        assert (mode,direction)==(0,0)
        A,B = struct.unpack_from("<3d",b,q),struct.unpack_from("<3d",b,q+24)
        assert 0 < math.dist(A,B) < .01
        assert abs(math.dist(A,B)-stock) < T
        t = [struct.unpack_from("<d",b,i)[0] for i in values]
        assert abs(t[0])==abs(t[1]) and all(abs(abs(x)-stock)<1e-15 for x in t)
        assert read_parameter(b,d2-32,"D2") == (d2,.00254)
        assert abs(.00254-stock)>1e-6
        placements=[struct.unpack_from("<12d",b,p) for p in poses]
        assert all(struct.unpack_from("<d",b,p+96)==(1.,) for p in poses)
        assert keys[f"D1@Sketch{j+8}"] == {"<MOD-DIAM>0.17"}
        dimension_labels = [[n, float(next(iter(keys[f"{n}@Sketch{j+8}"]))) ] for n in ("D2","D3")]
        assert dimension_labels == [["D2", 1.0], ["D3", 1.0]]
        fields = [[q,q+24,"outerReferenceMetres"],[q+24,q+48,"innerReferenceMetres"]]
        fields += [[k,k+8,"signedStockThicknessMetres"] for k in values]
        o.append(dict(file=F,stream=s["id"],sketch=sk,owner=owner,support=w,
                      compressed=compressed,expanded=len(expanded),poseOffsets=poses,
                      referencePoints=q,stockOffsets=values,stock=stock,d2At=d2,d2=.00254,mode=mode,
                      direction=direction,endAt=e,fields=fields,dimensionLabels=dimension_labels,
                      native=dict(A=A,B=B,poses=placements)))
    return o


if __name__ == "__main__":
    r=read(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE")!="1":
        for x in r:
            x.pop("native")
    print(json.dumps(r,indent=2))
