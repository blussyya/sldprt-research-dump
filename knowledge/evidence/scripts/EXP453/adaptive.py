"""Compare STEP mass properties after tightening integration."""
from pathlib import Path
import json,math,sys
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

EPS=(1e-8,1e-10)
def read(path):
    rd=STEPControl_Reader()
    if rd.ReadFile(str(path))!=IFSelect_RetDone or rd.TransferRoots()<1:return None
    shape=rd.OneShape()
    if shape.IsNull():return None
    out=[]
    for eps in EPS:
        vp,ap=GProp_GProps(),GProp_GProps()
        ev=BRepGProp.VolumeProperties_s(shape,vp,eps,True,False)
        ea=BRepGProp.SurfaceProperties_s(shape,ap,eps,False)
        out.append([vp.Mass(),ap.Mass(),ev,ea])
    return out

def relative(a,b):
    return abs(a-b)/max(abs(a),1e-12)
def check(root,r):
    id=r['id']
    fn=id+'.step'
    if not r.get('converted') or r.get('valid')!=[True,True] or r['solids'][0]<=0 or r['solids'][0]!=r['solids'][1]:
        return
    try:
        ga=read(root/'step'/fn)
        gc=read(root/'native'/fn)
        g=[[relative(a[0],b[0]),relative(a[1],b[1]),a[2:],b[2:]] for a,b in zip(ga,gc)]
        stability=[[relative(q[0][j],q[1][j]) for j in (0,1)] for q in (ga,gc)]
        return [id,r['bboxErrorMm'],r['volumeRelative'],r['areaRelative'],g,stability]
    except (TypeError,ValueError,ArithmeticError,RuntimeError):
        return [id,None]

if __name__=='__main__':
    root=Path(sys.argv[1]);s,m=map(int,sys.argv[2:4])
    rows=sorted((r for p in (root/'logs').glob('validation-?.jsonl') for r in map(json.loads,p.open())),
                key=lambda r:(not r.get('converted'),max(r.get('volumeRelative',0),r.get('areaRelative',0))<1e-8,r['id']))
    for r in rows[s::m]:
        j=check(root,r)
        if j is not None:
            print(json.dumps(j,allow_nan=False,separators=(',',':')),flush=True)
