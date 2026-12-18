"""Check datum IDs and the copied Move/Copy translation."""
from pathlib import Path
import json
import math
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}')for i in (183,203,225,226)]
from arrays import inputs
from placements import planes
from face_poses import pose,FACE

CASES={
 '0132519a':(8,164031,108,122),
 'ca465363':(8,164035,39,50),
 '88bb2b2e':(7,53100,None,49),
}
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
MOVE=b'\xff\xff\x01\x00\x14\x00moMoveCopyBodyData_c'

def triple(b,a):return struct.unpack_from('<3d',b,a)

def apply(m,v):
    return tuple(sum(m[3*i+j]*v[j]for j in range(3))for i in range(3))

def subtract(a,b):return tuple(x-y for x,y in zip(a,b))

def read(root,maps):
    out=[]
    for f in inputs(Path(root),Path(maps)):
        h=f['sha'][:8]
        if h not in CASES:
            continue
        i,start,idx,owner=CASES[h]
        s=f['streams'][i];b=s['data'];prefix=s['name'].rsplit('-',1)[0]
        if idx is None:
            assert f['version']==10000
            a=start-49-len(FACE)
            assert b.startswith(FACE,a)
            O,N,flag,M,w,t,end=pose(b,a+len(FACE))
            predicted=apply(M,tuple(-x for x in t))
            assert flag==1 and w==start+72 and end==53237
            assert O==predicted and N==M[2::3]
            assert math.dist(O,apply(M,t))>=.044
            out.append(dict(file=f['sha'],stream=i,version=f['version'],feature=owner,role='facePlane',
                            planeAt=a,rotationAt=start,signedOriginError=math.dist(O,predicted),
                            wrongSignError=math.dist(O,apply(M,t)),fields=[]))
            continue
        assert f['version']==11000
        a=b.index(MOVE,start-2100,start)
        assert a==162464
        t0=a+122
        v=triple(b,t0)
        m=struct.unpack_from('<9d',b,t0-80)
        assert m==I and struct.unpack_from('<d',b,t0+24)==(1.,)
        P=planes(next(x for x in f['streams']if x['name']==prefix+'-LWDATA'),f['version'])
        rows=[];fields=[[t0-80,t0-8,'moveRotation'],[t0,t0+24,'moveTranslationMetres'],
                        [t0+24,t0+32,'moveOneScalar']]
        for j in range(5):
            w=start+433*j;k=idx+j
            U=struct.unpack_from('<I',b,w-63)[0]
            assert U==k and all(struct.unpack_from('<I',b,w-63+p)[0]not in P for p in (-1,1))
            o,n,M,Q=P[k]
            R=struct.unpack_from('<9d',b,w)
            assert R==M and R[2::3]==n
            q=triple(b,w+72)
            assert struct.unpack_from('<d',b,w+96)==(1.,)
            current=apply(M,tuple(-x for x in q))
            prediction=subtract(o,v)
            wrong=tuple(x+y for x,y in zip(o,v))
            adjustedError=math.dist(current,prediction)
            assert adjustedError<=1e-12
            if h=='0132519a':
                assert q==Q and current==o and v==(0,0,0)
            else:
                assert math.dist(current,o)>.046 and math.dist(current,wrong)>.093
                for d in (-1,1):
                    ctrl=triple(b,t0+d)
                    assert math.dist(current,subtract(o,ctrl))>1e-6
            fields.extend([[w-63,w-59,'indexedDatumId'],[w,w+72,'savedRotation'],
                           [w+72,w+96,'savedPlaneParameterMetres'],[w+96,w+104,'planeOneScalar']])
            rows.append(dict(id=k,rotationAt=w,adjustedErrorMetres=adjustedError,
                             unadjustedErrorMetres=math.dist(current,o),wrongSignErrorMetres=math.dist(current,wrong)))
        out.append(dict(file=f['sha'],stream=i,version=f['version'],feature=owner,role='moveCopyDatums',
                        moveData=a,moveTranslationAt=t0,moveTranslationNormMetres=math.hypot(*v),
                        records=rows,fields=sorted(fields)))
    return sorted(out,key=lambda x:x['file'])

if __name__=='__main__':
    records=read(*sys.argv[1:])
    print(json.dumps(records,indent=2))
