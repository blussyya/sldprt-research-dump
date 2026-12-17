"""EXP-612. Check repeated strip starts after legacy display-face bounds."""
import argparse
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from itertools import accumulate
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,190,340)]
from arrays import inputs
from expanded_face_arrays import check_bounds, expansion, legacy_start
from prefixes import arr, classify

BAD = (AssertionError, IndexError, ValueError, struct.error)


def starts(b,a,z,expected):
    if a+30 > z:
        return None
    one,flag,width,family,mode,n = struct.unpack_from('<6I', b, a)
    if (one,width,family,mode)!=(1,4,8,1) or flag not in (0,1) or n!=len(expected):
        return None
    p = a+24
    q = p+4*n
    e = q+6
    if e > z or b[q:e] != b'\x01\0\0\0\0\0':
        return None
    if struct.unpack_from(f'<{n}I',b,p)!=expected:
        return None
    return p,q,e,flag


def run(root,maps,reader,out):
    metrics = Counter()
    rate = defaultdict(Counter)
    rows = []
    for f in inputs(root,maps):
        digest,code = f['sha'],f['version']
        for s in f['streams']:
            if s['type']!='DisplayLists__Zip':
                continue
            for j,part in enumerate(s['parts']):
                metrics['sectionsChecked'] += 1
                b = expansion(s,part,reader)
                geom = [(a,z) for a,z,label,*_ in part['spans'] if label=='displayGeometry']
                faces = [classify(b,a,z) for a,z in geom]
                for k,((a,z),face) in enumerate(zip(geom,faces)):
                    bound = faces[k+1][1] if k+1<len(faces) else len(b)
                    rate[code]['facesChecked'] += 1
                    try:
                        p = legacy_start(b,z,bound)
                        box = check_bounds(b,p,bound,face)
                    except BAD:
                        continue
                    if not box:
                        continue
                    rate[code]['independentlyCheckedBounds'] += 1
                    _,high,_,_ = box
                    t = high+8
                    if t>bound:
                        continue
                    n = face[3]
                    lens = struct.unpack_from(f'<{n}I',b,a+16)
                    expected = (0,*accumulate(lens[:-1]))
                    fields = starts(b,t,bound,expected)
                    if fields is None:
                        continue
                    x,y,end,flag = fields
                    rate[code]['matchedStripStartTables'] += 1
                    rate[code]['endsAtNextFace'] += end==bound and k+1<len(faces)
                    rate[code]['endsBeforeSectionTail'] += end<bound and k+1==len(faces)
                    rate[code]['stripStartValues'] += n
                    radius,diameter = struct.unpack_from('<2d',b,t-16)
                    rate[code]['diameterMatches2Radius'] += abs(diameter-2*radius)<=1e-12
                    rate[code]['shiftedTableMatches'] += sum(
                        starts(b,t+h,bound,expected) is not None for h in (-2,-1,1,2))
                    token_starts = (0,*accumulate(2*m-2 for m in lens[:-1]))
                    rate[code]['alsoMatchesEdgeTokenStarts'] += expected==token_starts
                    tri_starts = (0,*accumulate(m-2 for m in lens[:-1]))
                    rate[code]['alsoMatchesTriangleStarts'] += expected==tri_starts
                    p0,_ = arr(b,a,z,4,8)
                    p1,_ = arr(b,p0,z,12,100)
                    p2,_ = arr(b,p1,z,12,100)
                    normals = list(struct.iter_unpack('<3f',b[p1+16:p2]))
                    assert len(normals)==face[5]
                    varying = any(math.dist(v,normals[0])>1e-6 for v in normals)
                    rate[code]['secondFlagOne'] += flag==1
                    rate[code]['normalVariation'] += varying
                    rate[code]['flagMatchesConstantNormals'] += flag==int(not varying)
                    rate[code]['flagMatchesNormalVariation'] += flag==int(varying)
                    xyz = list(struct.iter_unpack('<3f',b[p0+16:p1]))
                    q0 = xyz[0]
                    direction = normals[0]
                    within = all(abs(sum((a-c)*n for a,c,n in zip(v,q0,direction)))<=1e-6
                                 for v in xyz)
                    rate[code]['flagMatchesMeshPlane1um'] += flag==int(within)
                    rate[code]['constantNormalsAndMeshPlane1um'] += not varying and within
                    rate[code]['varyingNormalsAndMeshPlane1um'] += varying and within
                    rows.append([digest,s['id'],j,code,t,x,y,end,bound])
    rows.sort(key=lambda r:(r[0],r[1],r[2],r[4]))
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(checks=metrics,byRelease=rate,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for key in ('root','maps','reader'):
        ap.add_argument(key,type=Path)
    ap.add_argument('--out',type=Path)
    args = ap.parse_args()
    run(args.root,args.maps,args.reader,args.out)
