"""EXP-794. Check how the corner operation changes the interior bend trims."""
from collections import Counter
import json
import math
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP793'))
from predict_bend_trims import prep,add,mul,sub,dot,cross,assign

ONE_NM=1e-9
VERTICAL=(0,0,1)


def angles_and_axial(P,A,N,points):
    offsets=[sub(q,P) for q in points]
    return [(math.atan2(dot(q,N),dot(q,VERTICAL)),dot(q,A)) for q in offsets]


def read_curves(choice):
    (edge,main,other,_),(on_cylinder,on_adjacent)=choice
    if edge and edge[1]==38:
        yield 'earlyChart',edge[0],[x[:3] for x in edge[3][0][2]['hvec']],None
    elif edge and edge[1]==133 and edge[3][0][1]==38:
        c=edge[3][0]
        yield 'lateChart',edge[0],[x[:3] for x in c[3][0][2]['hvec']],None
    if on_cylinder:
        assert main[1]==133 and main[3][0][1]==137 and on_cylinder[0]==51
        b=main[3][0][3][0][3][0]
        assert (b[2]['degree'],b[2]['n_vertices'],b[2]['vertex_dim'])==(2,5,2)
        assert b[3][1][2]['mult']==[3,2,3] and b[3][2][2]['knots']==[0,0.5,1]
        yield 'cylinderFin',main[0],on_cylinder[1],b[3][0][2]['vertices']
    if on_adjacent:
        assert other[1]==133 and other[3][0][1]==137 and on_adjacent[0]==124
        yield 'adjacentFin',other[0],on_adjacent[1],None


def main(root,maps,native,dest):
    d,stream,_,_,preds=prep(root,maps)
    dd,code,states=json.loads(native.read_text())
    assert d==dd and code==14000
    measurements=[]
    for i,_,state,q in states:
        if not q['trims']:
            continue
        assert i==stream
        group={}
        for face,p,a,r,loops in q['trims']:
            group.setdefault((tuple(p),tuple(a)),[]).append((r,face,loops))
        bank=[([0,P,A],sorted(t[0] for t in v)) for (P,A),v in group.items()]
        errors=Counter()
        all_errors={}
        copied={}
        key='earlier' if state==16022 else 'afterCorner'
        for f,model,forms in preds:
            P,A,*_=model
            N=cross(VERTICAL,A)
            (j,_,_),=assign(model,bank)
            rings=sorted(list(group.values())[j])
            local={}
            for ri,((radius,_,(loop,)),corners) in enumerate(zip(rings,forms[key][0])):
                root,tip=corners[:2]
                theta=angles_and_axial(P,A,N,[tip])[0][0]
                for v in loop:
                    for kind,cid,xyz,controls in read_curves(v[9:11]):
                        angle=angles_and_axial(P,A,N,xyz)
                        side=angle[0][1]
                        a,b=corners[:2] if abs(side-dot(sub(root,P),A))<abs(side-dot(sub(corners[3],P),A)) else corners[:1:-1]
                        l,h=(dot(sub(x,P),A) for x in (a,b))
                        yy=[]
                        for point,(phi,_) in zip(xyz,angle):
                            if not 1e-6<phi<theta-1e-6:
                                continue
                            radial=add(mul(VERTICAL,radius*math.cos(phi)),mul(N,radius*math.sin(phi)))
                            pred=add(P,add(radial,mul(A,l+(h-l)*phi/theta)))
                            wrong=add(P,add(radial,mul(A,l+(h-l)*math.sin(phi))))
                            err=math.dist(point,pred)
                            yy.append(err)
                            if kind=='earlyChart':
                                assert math.dist(wrong,point)>50e-6
                                errors['sinusoidalControlsRejected']+=1
                        assert yy
                        errors[kind+'Samples']+=len(yy)
                        errors[kind+'Curves']+=1
                        errors[kind+'WithinOneNm']+=sum(x<=ONE_NM for x in yy)
                        all_errors.setdefault(kind,[]).extend(yy)
                        if controls is not None:
                            k=f, a==root
                            local.setdefault(k,[]).append((ri,tuple(controls),angle))
            for k,v in local.items():
                (a,U,X),(b,V,Y)=sorted(v)
                assert (a,b)==(0,1) and U==V
                assert len(X)==len(Y)==17
                # A shared UV curve can run in opposite FIN directions.
                if abs(X[0][0]-Y[-1][0])<abs(X[0][0]-Y[0][0]):
                    Y=Y[::-1]
                angle_error=max(abs(u[0]-v[0]) for u,v in zip(X,Y))
                axial_error=max(abs(u[1]-v[1]) for u,v in zip(X,Y))
                assert angle_error<=1e-11 and axial_error<=1e-12
                copied[k]=(angle_error,axial_error)
        if state==16022:
            assert errors['earlyChartSamples']==64 and errors['sinusoidalControlsRejected']==64
            assert max(all_errors['earlyChart'])<2.14e-9
            assert errors['earlyChartWithinOneNm']==16
            assert not copied
        else:
            assert len(copied)==4 and errors['cylinderFinSamples']==errors['adjacentFinSamples']==120
            assert errors['lateChartSamples']==32
            assert max(all_errors['cylinderFin'])>0.4e-3
            assert errors['cylinderFinWithinOneNm']==errors['lateChartWithinOneNm']==0
        measurements.append(dict(state=state,counts=errors,exactSharedControlPairs=len(copied),
                                 sharedPairAngularError=max((x[0] for x in copied.values()),default=None),
                                 sharedPairAxialError=max((x[1] for x in copied.values()),default=None),
                                 residuals={k:[min(v),max(v)] for k,v in all_errors.items()}))
    assert len(measurements)==3
    dest.write_text(json.dumps(dict(id=d,stream=stream,measurements=measurements),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
