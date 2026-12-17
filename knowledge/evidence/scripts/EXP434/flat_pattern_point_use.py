"""EXP-434. Locate the flat-pattern context of the unexplained point-use words."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,187)]
from arrays import arrays, inputs, u16, u32

FLAT=b'\xff\xff\x01\x00\x0f\x00moFlatPattern_c'
FOLD=b'\xff\xff\x01\x00\x16\x00moBendSketchLineData_c'
BEND=re.compile(r'(?:Bend-Lines|Lignes de pliage|Сгиб-Линии)\d+',re.I)
PARENTS=re.compile(r'(?:Flat-Pattern|Etat déplié|Развертка)\d+',re.I)


def literal(b, at):
    if at<0 or b[at:at+3]!=b'\xff\xfe\xff':
        return None
    n=b[at+3]
    try:
        return b[at+4:at+4+2*n].decode('utf-16le')
    except UnicodeDecodeError:
        return None


def has_parent(b,a):
    for rel in (241,247):
        s=literal(b,a-rel)
        if s and PARENTS.fullmatch(s):
            return rel
    return None


def run(root, maps, outfile):
    flag=Counter()
    rows,seen=[],set()
    original=json.loads((BASE/'EXP187/counts.json').read_text())['excessUses']
    known={(d,i,a) for d,i,a,_ in original}
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        for s in f['streams']:
            i,b=s['id'],s['data']
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            for a,z,pts,L,A,_ in arrays(b,c):
                n=literal(b,a-185)
                parent=has_parent(b,a)
                bend=bool(n and BEND.fullmatch(n))
                control=bool(n and not bend)
                key=(d[:8],i,a)
                flag['arrays']+=1
                flag['bendLineArrays']+=bend
                flag['controlNamedAt185']+=control
                flag['bendWithParent']+=bend and parent is not None
                flag['bendWithClassInStream']+=bend and (FLAT in b or FOLD in b)
                if key in known:
                    flag['knownExcessArrays']+=1
                    flag['knownInBendLines']+=bend
                    flag['knownWithParent']+=parent is not None
                    flag['knownWithClassInStream']+=FLAT in b or FOLD in b
                if L and not A and b[z:z+30]==bytes(30):
                    uses=Counter()
                    for r in L:
                        if u32(b,r[4])&1:
                            continue
                        x,y=struct.unpack_from('<HH',b,r[3])
                        uses.update((x,y))
                    group='bendLine' if bend else 'otherLine'
                    excess=sum(u16(b,r[3]+20)>uses[j] for j,r in enumerate(pts))
                    deficit=sum(u16(b,r[3]+20)<uses[j] for j,r in enumerate(pts))
                    flag[group+'ArraysWithoutLaterSegments']+=1
                    flag[group+'CheckedPointUses']+=len(pts)
                    flag[group+'ExcessPoints']+=excess
                    flag[group+'DeficitPoints']+=deficit
                    flag[group+'ArraysWithExcess']+=excess>0
                if bend or key in known:
                    rows.append([d,i,c,a,z,a-185 if n is not None else None,parent,
                                 len(pts),key in known,bend,FLAT in b,FOLD in b])
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    outfile.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=flag,rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
