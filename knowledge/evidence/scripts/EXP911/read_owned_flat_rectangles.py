"""EXP-911. Read old and new bounding-box sketch arrays from their known owners."""
from pathlib import Path
import collections
import json
import math
import os
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,909):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import candidates,features_tag,inputs
from read_flat_body_links import read as read_links

CASE={7000:(195,178,84,68,96,108,120,64,1),
      16000:(189,186,92,76,104,116,128,72,3)}
ENDS=[(0,1,0),(2,3,0),(0,2,0),(1,3,0)]
USES=[[0,2],[0,3],[1,2],[1,3]]
T=1e-9


def frame(b,q,limit):
    p=q+1872
    w=p+173
    if w+104 > limit or b[p-1] != 1 or b[w-1] != 1:
        return None
    if b[p:p+104] != b[w:w+104]:
        return None
    x=struct.unpack_from('<13d',b,p)
    assert x[12]==1
    R=[x[j:j+3]for j in (0,3,6)]
    assert all(abs(math.hypot(*v)-1)<=1e-12 for v in R)
    assert max(abs(sum(k*l for k,l in zip(R[i],R[j])))for i,j in ((0,1),(0,2),(1,2)))<=1e-12
    return p,w,R,x[9:12]


def read(root,maps,details=False):
    scopes=collections.defaultdict(list)
    for r in read_links(root,maps):
        if r['save'] in CASE:
            scopes[r['file']].append(r)
    found=[]
    for f in inputs(root,maps):
        for r in scopes.pop(f['sha'],[]):
            s=f['streams'][r['stream']]
            b=s['data']
            hits,misses=[],[]
            nodes=list(candidates(b,features_tag(b)))
            shift,pw,lw,coord,ref1,ref2,stop,lineTerm,ver=CASE[f['version']]
            for owner in r['rows']:
                a=owner['boxAt']+shift
                end=next((q[0]for q in nodes if q[0]>owner['boxAt']),len(b))
                pointList=a+6
                pt=[pointList+j*pw for j in range(4)]
                lineCount=pointList+4*pw
                lines=[lineCount+6+j*lw for j in range(4)]
                laneEnd=lines[-1]+lw
                tag=bytes((255,255,31,0,ver))
                if b[a+2:a+6]!=bytes.fromhex('04000000') or laneEnd>end or b[pt[0]+10:pt[0]+15]!=tag:
                    misses.append(dict(atom=owner['atom'],sketch=owner['boxAt'],windowBytes=end-owner['boxAt']))
                    continue
                assert 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff
                assert struct.unpack_from('<3H',b,lineCount)[0]==4
                assert all(b[x+10:x+15]==tag and b[x+stop:x+stop+6]==bytes.fromhex('0000feffffff')
                           and struct.unpack_from('<I',b,x+6)[0]==j+1 for j,x in enumerate(pt))
                assert all(b[x+8:x+13]==tag and struct.unpack_from('<I',b,x+4)[0]==j+1 for j,x in enumerate(lines))
                V=[struct.unpack_from('<3d',b,x+coord)for x in pt]
                assert all(math.isfinite(c)for v in V for c in v)
                assert [struct.unpack_from('<3H',b,x+lineTerm)for x in lines]==ENDS
                choices=[]
                for sh in (-2,0,2):
                    got=[[struct.unpack_from('<H',b,x+t+2+sh)[0]for t in (ref1,ref2)]for x in pt]
                    if got==USES:
                        choices.append(sh)
                assert choices==[0]
                side=[tuple(x-y for x,y in zip(V[j],V[0]))for j in (1,2)]
                dims=list(map(lambda v:math.hypot(*v),side))
                corner=math.dist([x+y for x,y in zip(V[0],V[3])],[x+y for x,y in zip(V[1],V[2])])
                perp=abs(sum(x*y for x,y in zip(*side)))/(dims[0]*dims[1])
                plane=max(abs(v[2]-V[0][2])for v in V)
                assert min(dims)>T and corner<T and perp<1e-12 and plane<T
                ff=frame(b,a,end) if r['save']==16000 else None
                fields=[]
                def emit(x,y,name):
                    if x<y:
                        fields.append([x,y,'ownedFlatBox.'+name])
                emit(a+2,a+4,'pointCount')
                emit(a+4,a+6,'pointCountTailUnknown')
                for p in pt:
                    emit(p,p+6,'pointHeaderUnknown')
                    emit(p+6,p+10,'pointOrdinal')
                    emit(p+10,p+coord,'pointAttributesUnknown')
                    emit(p+coord,p+coord+24,'pointXYZMetres')
                    emit(p+coord+24,p+ref1,'pointUsePrefixUnknown')
                    for k in (ref1,ref2):
                        emit(p+k,p+k+4,'lineSlotReference')
                        emit(p+k+4,p+k+12,'pointUseTailUnknown')
                    emit(p+stop,p+pw,'pointTrailerUnknown')
                emit(lineCount,lineCount+2,'lineCount')
                emit(lineCount+2,lineCount+6,'lineCountTailUnknown')
                for p in lines:
                    emit(p,p+4,'lineHeaderUnknown')
                    emit(p+4,p+8,'lineOrdinal')
                    emit(p+8,p+lineTerm,'lineAttributesUnknown')
                    emit(p+lineTerm,p+lineTerm+4,'lineEndpoints')
                    emit(p+lineTerm+4,p+lw,'lineTrailerUnknown')
                assert fields[0][0]==a+2 and fields[-1][1]==laneEnd
                assert all(l[1]==n[0]for l,n in zip(fields,fields[1:]))
                if ff:
                    for x in ff[:2]:
                        emit(x,x+72,'rotation')
                        emit(x+72,x+96,'translationMetres')
                        emit(x+96,x+104,'unitScale')
                result=dict(atom=owner['atom'],modifier=owner['modifier'],source=owner['boxAt'],
                            body=a,bodyEnd=laneEnd,pointBytes=pw,lineBytes=lw,widthsMetres=dims,
                            orderClosureMetres=corner,planeVariationMetres=plane,axisCosine=perp,
                            frameAt=ff[:2] if ff else [],fields=fields)
                if details:
                    result['referenceCorners']=V
                    result['frameParameters']=ff[2:] if ff else None
                hits.append(result)
            found.append(dict(file=f['sha'],save=r['save'],stream=r['stream'],resolved=hits,noCheckedRectangle=misses))
    assert not scopes
    return sorted(found,key=lambda x:(x['file'],x['stream']))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:]),details=os.environ.get('NATIVE')=='1'),indent=2))
