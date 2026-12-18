"""EXP-859. Read the point and line records in saved flat-pattern rectangles."""
from pathlib import Path
import collections
import json
import math
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203,226)]
from arrays import inputs
from feature_nodes import candidates,features_tag

PAIR=re.compile(rb'\x04\0{9}\x01\0{3}\xff\xff\x1f\0\x03')
ATTR=bytes.fromhex('ffff1f0003')
FOOT=bytes.fromhex('0000feffffff')
SLICE=[(0,1,0),(2,3,0),(0,2,0),(1,3,0)]
NAMES={'Bounding-Box4','Bounding-Box2','Граничная рамка2'}
FRAME={12000:1870,14000:1872,18000:1884}


def read(f,s,count):
    b=s['data'];occ=[]
    for m in PAIR.finditer(b):
        a=m.start()-2
        points=[a+6+186*j for j in range(4)]
        lines=[a+756+92*j for j in range(4)]
        end=lines[-1]+92
        count['prefixes']+=1
        if end>len(b) or a<0 or not 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff:
            continue
        if b[a+750:a+754]!=b'\x04\0\0\0' or struct.unpack_from('<H',b,a+754)[0] not in (0,2):
            continue
        if any(b[p+10:p+15]!=ATTR or struct.unpack_from('<I',b,p+6)[0]!=j+1 or
               b[p+128:p+134]!=FOOT for j,p in enumerate(points)):
            continue
        if any(b[p+8:p+13]!=ATTR or struct.unpack_from('<I',b,p+4)[0]!=j+1 for j,p in enumerate(lines)):
            continue
        V=[struct.unpack_from('<3d',b,p+76) for p in points]
        L=[struct.unpack_from('<3H',b,p+72) for p in lines]
        if not all(math.isfinite(x) for v in V for x in v) or L!=SLICE:
            continue
        G=[[struct.unpack_from('<H',b,p+k+2)[0] for k in (104,116)] for p in points]
        X=[[j for j,(l,r,_) in enumerate(L) if i in (l,r)] for i in range(4)]
        q0=[V[0][k]-V[1][k] for k in range(3)]
        q1=[V[0][k]-V[2][k] for k in range(3)]
        shape=(math.hypot(*q0),math.hypot(*q1))
        corner=math.dist([V[0][k]+V[3][k] for k in range(3)],[V[1][k]+V[2][k] for k in range(3)])
        perp=abs(sum(v*w for v,w in zip(q0,q1))/(shape[0]*shape[1])) if min(shape)>1e-9 else math.inf
        if corner>1e-9 or perp>1e-12 or G!=X:
            continue
        prior=[v for v in candidates(b,features_tag(b)) if v[0]<a][-1:]
        if not prior or prior[0][3] not in NAMES:
            count['otherRectangleOwners']+=1
            continue
        for shift in (-2,2):
            assert [[struct.unpack_from('<H',b,p+k+2+shift)[0] for k in (104,116)]
                    for p in points]!=X
        f0=a+FRAME[f['version']]
        f1=f0+173
        matrix,base,frames=None,None,[]
        if b[f0-1]==b[f1-1]==1 and b[f0:f0+96]==b[f1:f1+96]:
            matrix=struct.unpack_from('<9d',b,f0)
            base=struct.unpack_from('<3d',b,f0+72)
            R=[matrix[k:k+3] for k in (0,3,6)]
            assert all(abs(math.hypot(*v)-1)<1e-12 for v in R)
            assert max(abs(sum(q*r for q,r in zip(R[i],R[j]))) for i,j in ((0,1),(0,2),(1,2)))<1e-12
            assert all(math.isfinite(v) for v in base)
            frames=[f0,f1]
        else:
            assert f['sha'].startswith('86514282') and a in (493109,510161)
        fields=[]
        def emit(p,q,role):
            fields.append([f['sha'][:8],s['id'],p,q,'flatBoxSketch.'+role])
        emit(a+2,a+4,'pointCount')
        emit(a+4,a+6,'unknownPointCountTrailer')
        for p in points:
            emit(p,p+6,'unknownPointHead')
            emit(p+6,p+10,'pointOrdinal')
            emit(p+10,p+76,'unknownPointAttributes')
            emit(p+76,p+100,'pointXYZMetres')
            emit(p+100,p+104,'unknownPointUsePrefix')
            for k in (104,116):
                emit(p+k,p+k+4,'lineSlotReference')
                emit(p+k+4,p+k+12,'unknownPointUseTail')
            emit(p+128,p+186,'unknownPointTrailer')
        emit(a+750,a+752,'lineCount')
        emit(a+752,a+756,'unknownLineCountTrailer')
        for q in lines:
            emit(q,q+4,'unknownLineHead')
            emit(q+4,q+8,'lineKey')
            emit(q+8,q+72,'unknownLineAttributes')
            emit(q+72,q+76,'lineEndpointSlots')
            emit(q+76,q+92,'unknownLineTrailer')
        for q in frames:
            emit(q,q+72,'repeatedRotation')
            emit(q+72,q+96,'repeatedTranslation')
        occ.append(dict(a=a,end=end,owner=prior[0][2],ownerName=prior[0][3],corner=corner,perp=perp,
                        shape=shape,extent=[(min(v[j] for v in V),max(v[j] for v in V)) for j in range(3)],
                        matrix=matrix,base=base,frame=frames,fields=fields))
    return occ


def main(root,maps):
    counts=collections.Counter()
    results=[]
    for f in inputs(root,maps):
        counts['parts']+=1
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            counts['streams']+=1
            o=read(f,s,counts)
            if o:
                counts['rectangles']+=len(o)
                results.append(dict(file=f['sha'],save=f['version'],stream=s['id'],boxes=o))
    print(json.dumps(dict(counts=counts,rows=sorted(results,key=lambda q:q['file'])),separators=(',',':')))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
