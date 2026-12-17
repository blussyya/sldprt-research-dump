"""Check repeated face names against the native plane from the same configuration."""
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,226,268,302,567,630)]
from feature_nodes import inputs
from face_poses import FACE, dot, pose
from component_face_spans import WRAPPER, width
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from feature_body_lists import ERR

METRE = 1e-9
UNIT = 1e-12


def join_key(b,p):
    row=naming(b,p+38)
    return None if row is None else (*row[1:],struct.unpack_from('<I',b,p+54)[0])


def plane_refs(b,code):
    for m in re.finditer(re.escape(FACE),b):
        try:
            o,n,_,mat,_,v,z=pose(b,m.end())
        except ERR:
            continue
        if (math.dist(tuple(-dot(o,mat[k::3]) for k in range(3)),v)>UNIT or
                math.dist(mat[2::3],n)>UNIT):
            continue
        matches=[]
        # EXP-079 gives two widths for the fields between the pose and the reference.
        for gap in (23,31):
            a=z+gap
            if not b.startswith(WRAPPER,a):
                continue
            p=a+len(WRAPPER)+width(code)+5
            if p+118>len(b) or not prefix(b,p):
                continue
            if k:=join_key(b,p):
                matches.append((p,k,o,n))
        if len(matches)==1:
            yield matches[0]


def main(root,maps,native,ranges):
    surfaces={(d,c):faces for d,c,_,faces in json.loads(native.read_text())}
    wanted={}
    for d,i,spans in json.loads(lzma.decompress(ranges.read_bytes())):
        p=next(a for a,_,kind in spans if kind=='namingShortTag')-38
        wanted.setdefault((d,i),set()).add(p)
    counts=Counter()
    results=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (scoped:=wanted.pop((d,i),None)):
                continue
            poses=list(plane_refs(b,code))
            conf=s['name'].split('/')[-1].split('-')[1]
            planes=surfaces.get((d,conf),[])
            for p in sorted(scoped):
                counts['confirmedScopeSources']+=1
                counts['inStreamWithCheckedPose']+=bool(poses)
                k=join_key(b,p)
                matches=[(a,o,n) for a,j,o,n in poses if j==k]
                counts['matchesByFirstNamedItem']+=bool(matches)
                long=[(a,o,n) for a,o,n in matches if b[a+38:a+118]==b[p+38:p+118] and a!=p]
                counts['sameEightyNamingBytes']+=bool(long)
                if len(long)!=1:
                    continue
                a,o,n=long[0]
                counts['exactNameAgainstOnePose']+=1
                counts['sameTwentyBytePrefix']+=b[a:a+20]==b[p:p+20]
                counts['nativePlaneListPresent']+=bool(planes)
                coplanar=[u for u,w in planes if abs(abs(dot(n,w))-1)<=UNIT
                          and abs(dot(n,tuple(x-y for x,y in zip(o,u))))<=METRE]
                counts['nativeCoplanar']+=bool(coplanar)
                counts['nativeUniqueCoplanar']+=len(coplanar)==1
                counts['nativeAmbiguousCoplanar']+=len(coplanar)>1
                negative=sum(abs(abs(dot(n,w))-1)<=UNIT and
                             abs(dot(n,tuple(x-y for x,y in zip(o,u)))+10*METRE)<=METRE
                             for u,w in planes)
                counts['tenNanometreShiftMatches']+=bool(negative)
                results.append([d[:8],i,code,p,a,len(planes),len(coplanar),negative])
    assert not wanted
    print(json.dumps(dict(counts=counts,results=sorted(results)),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
