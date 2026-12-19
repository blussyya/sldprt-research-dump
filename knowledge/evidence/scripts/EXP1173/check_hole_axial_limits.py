"""Compare named depths with independently closed axial spans."""
from collections import Counter,defaultdict
import json,sys
from pathlib import Path

LABELS={
 'counterbore':{'柱形沉头孔深度','柱孔深度',"C'Bore Depth"},
 'tapDrill':{'通孔螺纹孔钻头深度','螺纹孔钻头深度','螺孔鑽深度','Tap Drill Depth','Thru Tap Drill Depth'},
 'through':{'通孔孔深度','孔深度','貫穿孔深度','Thru Hole Depth','Hole Depth'},
}
ROLE={name:role for role,names in LABELS.items()for name in names}


def check(dims,native):
    inp={(r['file'],r['stream'],r['owner']):r['values']for r in json.loads(dims.read_text())['rows']}
    counts=defaultdict(Counter); R=[]; joined=[]
    for f in json.loads(native.read_text()):
        h,i,c=f['file'],f['stream'],f['code']
        dx=4 if 6000<=c<=9000 else 0
        for q in f['rows']:
            o=q['owner']; params=defaultdict(list)
            for d in inp.get((h,i,o),[]):
                if d['dim'] not in ROLE or d['role']!='child':continue
                for shift,value in d['candidates']:
                    if shift==dx and value>0:
                        values={a:b for a,b in d['candidates']if a!=shift}
                        params[ROLE[d['dim']]].append((d['feature'],d['at'],d['valueAt']+shift,value,values))
            stageGroups=defaultdict(list)
            for span in q['spans']:
                name=span['role'];v=span['spanMetres']
                c0=counts[name];c0['axialSpans']+=1
                V=params[name]
                if len(V)!=1:continue
                child,dim,valueAt,p,H=V[0]
                c0['hasExactNamedSource']+=1
                err=abs(p-v)
                c0['within1nm']+=err<=1e-9
                c0['exactBits']+=p==v
                c0['otherOffsetMatches']+=any(abs(z-v)<=1e-9 for z in H.values())
                c0['shift1umMatches']+=abs(p+1e-6-v)<=1e-9 or abs(p-1e-6-v)<=1e-9
                preview=params['counterbore']
                cb=preview[0][3] if name!='counterbore' and len(preview)==1 else None
                if cb is not None:
                    c0['counterboreSubtractionsTested']+=1
                    c0['afterCounterboreDepth']+=abs(p-cb-v)<=1e-9
                P=sorted((-p,-cb if cb is not None else 0))
                Q=sorted((p,cb if cb is not None else 0))
                pair=lambda a,b:max(abs(x-y)for x,y in zip(a,b))
                observed=[x['limitsMetres']for x in span['sources']]
                e=min((pair(P,t)for t in observed),default=None)
                eOpposite=min((pair(Q,t)for t in observed),default=None)
                c0['signedCompared']+=e is not None
                c0['signedLimitsMatch']+=e is not None and e<=1e-9
                c0['oppositeSignedLimitsMatch']+=eOpposite is not None and eOpposite<=1e-9
                c0['shiftedPlaneMatches']+=any(pair([x+1e-6 for x in P],t)<=1e-9 for t in observed)
                c0['signedWithCounterboreCompared']+=e is not None and cb is not None
                c0['signedWithCounterboreMatch']+=e is not None and e<=1e-9 and cb is not None
                for stage in span.get('stages',[]):
                    for x in span['sources']:
                        k=tuple(stage),name,x['child'],x['slot'],x['flipped']
                        stageGroups[k].append((span['body'],span['face'],x['limitsMetres'],P))
                R.append(dict(file=h,stream=i,code=c,owner=o,nameAt=q['at'],face=span['face'],role=name,
                              child=child,dimensionAt=dim,valueAt=valueAt,declaredDepthMetres=p,
                              nativeLengthMetres=v,earlierBoreDepthMetres=cb,deviationMetres=err,
                              closedCapPlaneLevels=span['capPlaneLevels'],closedCircleLevels=span['circleLevels'],
                              vertexCount=span['vertexCount'],predictedLimitsMetres=P,observedLimitsMetres=observed,
                              maximumLimitErrorMetres=e,oppositeDirectionErrorMetres=eOpposite))
            for (stage,name,child,slot,flipped),F in stageGroups.items():
                F=sorted({(b,f,tuple(lim),tuple(pred)) for b,f,lim,pred in F},key=lambda j:j[2])
                if len(F)<2:continue
                C=counts[name]
                C['stagesWithTwoOrMoreFaceSpans']+=1
                lo,hi=F[0][2]
                gap=0.
                for _,_,(a,b),_ in F[1:]:
                    gap=max(gap,a-hi)
                    hi=max(hi,b)
                expect=F[0][3]
                assert all(p==expect for _,_,_,p in F)
                contiguous=gap<=1e-9
                distance=max(abs(lo-expect[0]),abs(hi-expect[1]))
                oneFits=any(max(abs(a-expect[0]),abs(b-expect[1]))<=1e-9 for _,_,(a,b),_ in F)
                C['coexistingContiguous']+=contiguous
                C['coexistingUnionMatches']+=contiguous and distance<=1e-9
                C['onlyCoexistingUnionMatches']+=contiguous and distance<=1e-9 and not oneFits
                joined.append(dict(file=h,stream=i,code=c,owner=o,nameAt=q['at'],stage=stage,
                    role=name,child=child,slot=slot,flipped=flipped,expected=expect,
                    maximumGapMetres=gap,maximumLimitErrorMetres=distance,
                    directFaceMatches=oneFits,coexistingFaces=F))
    return dict(counts=counts,unions=sorted(joined,key=lambda r:(r['file'],r['stream'],r['nameAt'],r['stage'][0],r['stage'][1] or -1)),rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['nameAt'],r['face'],r['nativeLengthMetres'])))


if __name__=='__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=1,sort_keys=True))
