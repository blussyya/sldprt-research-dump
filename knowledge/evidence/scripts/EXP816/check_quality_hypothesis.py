"""EXP-816. Compare the minimum chord-count hypothesis with the cylinder grids."""
import gzip
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_VERTEX
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

KINDS={'Definition','CMgr','Header2','CMgrHdr2','Config-N','Config-N-ModelHeader',
       'ISolidWorksInformation','DLUpdateStamp','ModelStamps','Config-N-LWDATA'}


def read_bounds(step):
    rd=STEPControl_Reader()
    if rd.ReadFile(str(step))!=IFSelect_RetDone or rd.TransferRoots()<1:
        raise ValueError('No native solid in checked STEP')
    sh=rd.OneShape()
    b=Bnd_Box()
    BRepBndLib.AddOptimal_s(sh,b,False,False)
    q=b.Get()
    V=set()
    e=TopExp_Explorer(sh,TopAbs_VERTEX)
    while e.More():
        t=BRep_Tool.Pnt_s(TopoDS.Vertex_s(e.Current()))
        V.add((t.X(),t.Y(),t.Z()))
        e.Next()
    V=sorted(V)
    span=max((math.dist(a,b) for i,a in enumerate(V) for b in V[:i]), default=0)/1000
    return math.hypot(*(q[i+3]-q[i] for i in range(3)))/1000, span


def quality_model(folder):
    groups=defaultdict(list)
    for n in ('legacy','modern'):
        with gzip.open(BASE/'EXP441'/f'{n}-ranges.json.gz','rt') as fp:
            for v in json.load(fp):
                groups[v[0]].append(v)
    evidence={}
    for d,U in sorted(groups.items()):
        size,span=read_bounds(folder/(d+'.step'))
        lo=max(v[-2] for v in U)
        hi=min((v[-1] for v in U if v[-1] is not None),default=None)
        poss=[v for v in range(1,106) if lo<=.05*size/(6+1.6*v) and
              (hi is None or .05*size/(6+1.6*v)<hi)]
        alternate=[v for v in range(1,106) if lo<=.025*size/(6+1.6*v) and
                   (hi is None or .025*size/(6+1.6*v)<hi)]
        evidence[d]=dict(indicesForOlderFormulaTightBox=alternate,save=U[0][3],diagMetres=size,lowerDeviationMetres=lo,upperDeviationMetres=hi,
                         indicesForTightBox=poss,samples=len(U),sectors=sorted(v[6] for v in U),
                         smallestAllowedMetres=.05*size/(6+1.6*105),
                         vertexPairSpanMetres=span,
                         minimumDeviationAtMaxQualityFromPairMetres=.05*span/(6+1.6*105),
                         requiredIndexAboveAtTightBox=(.05*size/hi-6)/1.6 if hi else None,
                         minCountAtHighestSetting=[max(24, math.ceil(math.pi/math.acos(1-.05*size/(6+1.6*105)/v[5])))
                                                   for v in U])
    return evidence


def metadata_scan(model,roots):
    floats,indices=defaultdict(set),defaultdict(set)
    by_code,entries=defaultdict(set),{}
    for root,maps in roots:
        for f in inputs(root,maps):
            d,c=f['sha'],f['version']
            if d not in model or model[d]['upperDeviationMetres'] is None:
                continue
            assert d not in entries
            test=model[d]
            lo,hi=test['lowerDeviationMetres'],test['upperDeviationMetres']
            possible=set(test['indicesForTightBox'])
            if possible:
                by_code[c].add(d[:8])
            output=Counter()
            for s in f['streams']:
                name=s['type']
                if name not in KINDS:
                    continue
                b=s['data']
                for enc,w in (('<H',2),('<I',4),('<f',4),('<d',8)):
                    for p in range(len(b)-w+1):
                        v=struct.unpack_from(enc,b,p)[0]
                        if v in possible:
                            indices[c,name,enc,p].add(d[:8])
                        if enc in ('<H','<I'):
                            continue
                        for scale in (1,1000):
                            if lo<=v/scale<hi:
                                output[name]+=1
                                floats[c,name,enc,scale,p].add(d[:8])
            entries[d]=output
    assert len(entries)==sum(q['upperDeviationMetres'] is not None for q in model.values())
    repeated=[[list(k),sorted(v)] for k,v in sorted(floats.items()) if len(v)>1]
    index_candidates=[[list(k),sorted(v)] for k,v in sorted(indices.items()) if v==by_code[k[0]]]
    return dict(candidateCounts={d[:8]:v for d,v in entries.items()},sharedFloatOffsets=repeated,
                sharedIndexOffsets=index_candidates,scannedFamilies=sorted(KINDS),
                comparedIndicesByCode={k:sorted(v) for k,v in by_code.items()})


def main(folder,dest,args):
    model=quality_model(folder)
    roots=list(zip(args[::2],args[1::2]))
    matches=metadata_scan(model,roots)
    report=dict(models={d[:8]:q for d,q in model.items()},scan=matches)
    dest.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    a,b,*r=map(Path,sys.argv[1:])
    main(a,b,r)
