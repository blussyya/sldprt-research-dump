"""Compare each study reference with its native-only export."""
from pathlib import Path
import json,sys
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
from step_reference import read

def extent(A,B):
    if not len(A) or not len(B):
        return None
    return float(max(cKDTree(A).query(B)[0].max(),cKDTree(B).query(A)[0].max()))

def values(A,B):
    idx=list(zip(A['bbox'],B['bbox']))
    fv=defaultdict(list)
    fr=defaultdict(list)
    for t,a,c in A['faceProperties']:
        fr[t].append(c)
    for t,a,c in B['faceProperties']:
        fv[t].append(c)
    u=[]
    for t in fr.keys()&fv.keys():
        d=extent(np.asarray(fr[t]),np.asarray(fv[t]))
        if d is not None:u.append(d)
    return dict(valid=[A['valid'],B['valid']],solids=[A['solids'],B['solids']],faces=[A['faces'],B['faces']],
                vertices=[len(A['vertexCoordinates']),len(B['vertexCoordinates'])],
                types=[{k:len(v) for k,v in fr.items()},{k:len(v) for k,v in fv.items()}],
                vertexErrorMm=extent(np.asarray(A['vertexCoordinates']),np.asarray(B['vertexCoordinates'])),
                faceCentreErrorMm=max(u,default=None),
                volumeRelative=abs(A['volume']-B['volume'])/max(abs(A['volume']),1e-12),
                areaRelative=abs(A['area']-B['area'])/max(abs(A['area']),1e-12),
                bboxErrorMm=max(abs(a-b) for a,b in idx))
def check(gold,converted):
    try:
        ref=read(gold)
    except (Exception,SystemError):
        return {'reference':False,'converted':False}
    if ref is None or not converted.is_file():
        return {'reference':ref is not None,'referenceValid':bool(ref and ref['valid']),'converted':False}
    try:
        output=read(converted)
    except (Exception,SystemError):
        return {'reference':True,'referenceValid':ref['valid'],'converted':False,'outputException':True}
    if output is None:
        return {'reference':True,'referenceValid':ref['valid'],'converted':False}
    return {'reference':True,'converted':True,**values(ref,output)}

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    shard,mod=map(int,sys.argv[2:4])
    refs=sorted((root/'step').glob('*.step'))
    for q in refs[shard::mod]:
        f=root/'native'/q.name
        try:
            r=check(q,f)
        except (Exception,SystemError):
            r={'statsException':True}
        print(json.dumps(dict(id=q.stem,**r),allow_nan=False,sort_keys=True),flush=True)
