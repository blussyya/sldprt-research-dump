"""Verify versioned parameter offsets against witnessed display projections."""
from bisect import bisect_left
from hashlib import sha256
from collections import Counter,defaultdict
from pathlib import Path
import json,lzma,math,struct,sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,195,203,330)]
from arrays import inputs
from external_document_spans import declaration
from feature_nodes import candidates,features_tag
from parameters import keyword,short

W=defaultdict(list)
root,maps,style,source=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4])
for r in json.loads(lzma.decompress(source.read_bytes()))['rows']:
    if style=='original' and r[14]:
        W[r[0],r[1]].append(r[6])
    elif style=='net' and len(r)>7 and r[7] and r[7][0]:
        W[r[0][:8],r[2]].append(r[3])
assert style in ('original','net')
C=defaultdict(Counter)
rows=[]
P=declaration('ParallelPlaneDistanceDim_c')
spans=[]

def rotation(b,a):
    x=struct.unpack_from('<9d',b,a)
    if not all(math.isfinite(t)for t in x):
        return None
    R=[x[j:j+3]for j in (0,3,6)]
    if any(abs(sum(m*n for m,n in zip(v,w))-(i==j))>1e-12
           for i,v in enumerate(R)for j,w in enumerate(R)):
        return None
    det=x[0]*(x[4]*x[8]-x[5]*x[7])-x[1]*(x[3]*x[8]-x[5]*x[6])+x[2]*(x[3]*x[7]-x[4]*x[6])
    return x if abs(det-1)<=1e-12 else None

for f in inputs(root,maps):
    h,c=f['sha'],f['version']
    if not any(d==h[:8] for d,i in W):
        continue
    ss={s['type']:s for s in f['streams']}
    names,_=keyword(ss.get('KeyWords',ss.get('KeyWords__ZLB')))
    for s in f['streams']:
        b=s['data']
        for q in sorted(W.pop((h[:8],s['id']),[])):
            stats=C[c]
            stats['witnesses']+=1
            value=struct.unpack_from('<d',b,q+274)[0]
            if value<=1e-9:
                continue
            stats['positiveLength']+=1
            if '_sorted' not in s:
                tag=features_tag(b)
                F=sorted((a,j,names[j,k])for a,_,j,k in candidates(b,tag)if (j,k)in names)
                D={v:(a,n)for a,_,v,n in short(b,tag,c)}
                s['_sorted']=[F,[a for a,*_ in F],D]
            F,starts,D=s['_sorted']
            j=bisect_left(starts,q)-1
            old=c<=9000
            anchors=(287,215)if old else (286,214)if c>=18000 else (285,213)
            shift=4 if old else 0
            chosen=[(q-o,*D[q-o])for o in anchors if q-o in D and j>=0 and D[q-o][0]>F[j][0]]
            stats['boundParameter']+=bool(chosen)
            if len(chosen)!=1:
                stats['ambiguousParameters']+=len(chosen)>1
                continue
            v,a,name=chosen[0]
            typedAt=v+shift
            typed=struct.unpack_from('<d',b,typedAt)[0]
            match=math.isfinite(typed) and abs(value-typed)<=1e-9
            failShift=any(abs(value-struct.unpack_from('<d',b,typedAt+off)[0])<=1e-9 for off in (-2,2))
            wrongWidth=struct.unpack_from('<d',b,v if old else v+4)[0]
            lit=b[a-6-len(P):a-6]==P
            stats['projectionMatches']+=match
            stats['exactBits']+=match and b[typedAt:typedAt+8]==b[q+274:q+282]
            stats['shiftMatch']+=failShift
            stats['oppositeLayoutMatches']+=math.isfinite(wrongWidth) and abs(value-wrongWidth)<=1e-9
            stats['literalParallelDistance']+=lit
            longForm=q-v==anchors[0]
            R=rotation(b,q-129)
            rotShift=any(rotation(b,q-129+x)is not None for x in (-4,-2,2,4))
            axis=R is not None and all(abs(t-round(t))<=1e-12 for t in R)
            kind='wide'if longForm else 'narrow'
            stats[kind+'Count']+=1
            stats[kind+'Rotation']+=R is not None
            stats[kind+'RotationShifted']+=rotShift
            stats[kind+'CardinalRotation']+=axis
            stats[kind+'Identity']+=R==(1,0,0,0,1,0,0,0,1)
            spans.append([h,s['id'],a,q+306,sha256(b[a:q+306]).hexdigest()])
            rows.append([h,s['id'],c,q,a,typedAt,F[j][1],F[j][2],name,int(lit),int(match),int(failShift),
                         kind,int(R is not None),int(rotShift),int(axis)])

assert not W
print(json.dumps(dict(style=style,counts=sum(C.values(),Counter()),byCode=C,spanSHA256=sha256(json.dumps(sorted(spans),separators=(',',':')).encode()).hexdigest(),rows=sorted(rows)),indent=1))
