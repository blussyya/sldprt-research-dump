"""EXP-793. Predict the four-vertex bend trims from the saved profile and gap."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
for e in (792,791,225,183):
    sys.path.insert(0,str(BASE/f'EXP{e}'))
from arrays import arrays
from placements import inputs,planes
from predict_edge_bend_axes import assign,construct
from verify_edge_bend_frames import cross,dot,sub

BAR=1e-9


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def mul(a,s):
    return tuple(x*s for x in a)


def unit(x):
    return mul(x,1/math.hypot(*x))


def order_error(expect,stored):
    return min(max(math.dist(p,q) for p,q in zip(expect,ring[k:]+ring[:k]))
               for ring in (stored,stored[::-1]) for k in range(len(stored)))


def prep(root,maps):
    prior=json.loads((BASE/'EXP791'/'verified-edge-bend-frames.json').read_text())
    templates=json.loads((BASE/'EXP790'/'verified-template-radii.json').read_text())
    d,stream=prior['id'],prior['stream']
    s=next(x for x in inputs(root,maps) if x['sha'][:8]==d)
    rf=next(x for x in s['streams'] if x['id']==stream and x['type']=='Config-N-ResolvedFeatures')
    lw=next(x for x in s['streams'] if x['name']==rf['name'].replace('-ResolvedFeatures','-LWDATA'))
    b=rf['data']
    O,Z,_,_=planes(lw,s['version'])[2]
    template,=[x for x in templates['rows'] if x['id']==d]
    k,=struct.unpack_from('<d',b,template['template'][5])

    # The first six-point profile belongs to the base flange, before the template.
    assert b[97897:97915]==b'moProfileFeature_c'
    p,z,ps,ls,arcs,_=next(a for a in arrays(b,s['version']) if a[0]==98092)
    assert (len(ps),len(ls),len(arcs))==(6,7,0)
    offs=[w[1]+76 for w in ps[1:5]]
    xyz=[struct.unpack_from('<3d',b,x) for x in offs]
    assert len({(X,Y) for X,Y,h in xyz if abs(h)<=BAR})==4

    start=b.index(b'moCornerFeat_c')
    geom=b.index(b'moPlanarFaceGeom_c',start)
    assert geom-start==5137
    gap_at=geom-36
    gap,scale=struct.unpack_from('<2d',b,gap_at)
    assert scale==1 and 0<gap<0.001
    assert b[gap_at+16:geom]==bytes.fromhex('0100000001000000010000000400ffff01001200')
    preds=[]
    for f,r,t,m,_ in prior['rows']:
        Ri,=struct.unpack_from('<d',b,r)
        theta,=struct.unpack_from('<d',b,t)
        n=struct.unpack_from('<9d',b,m)[2::3]
        T=struct.unpack_from('<3d',b,m+72)
        L=struct.unpack_from('<3d',b,r+31)
        ro=abs(dot(sub(L,O),Z))
        sheet=ro-Ri
        model=construct(T,n,O,Z,ro,Ri,theta,k)
        P,V,_,_=model
        v=unit(sub(n,mul(Z,dot(n,Z))))
        axis=unit(cross(v,Z))
        lo,hi=minmax(dot(sub(x,O),axis) for x in xyz)
        midpoint=(lo+hi)/2
        half=(hi-lo)/2
        center=add(P,mul(axis,midpoint-dot(sub(P,O),axis)))

        def rings(g,dtheta=theta,dh=0):
            u=add(mul(Z,math.cos(dtheta)),mul(v,math.sin(dtheta)))
            def ring(radius):
                a=add(center,mul(Z,radius))
                b=add(center,mul(u,radius))
                left=half+dh-ro
                right=half+dh-sheet-g/math.sqrt(2)
                return [sub(a,mul(axis,left)),sub(b,mul(axis,right)),
                        add(b,mul(axis,right)),add(a,mul(axis,left))]
            return [ring(r) for r in (Ri,ro)]

        forms={}
        for key,g in (('earlier',sheet),('afterCorner',gap)):
            wrong=gap if g==sheet else sheet
            forms[key]=rings(g),[rings(wrong),rings(g+1e-6),rings(g,-theta),rings(g,dh=1e-6)]
        preds.append((f,model,forms))
    return d,stream,offs,gap_at,preds


def minmax(values):
    seq=list(values)
    return min(seq),max(seq)


def main(root,maps,native,dest):
    d,stream,offs,gap_at,preds=prep(root,maps)
    # The native states serve only as the comparison, not as an input to prep.
    dd,code,states=json.loads(native.read_text())
    assert d==dd and code==14000
    n=Counter()
    rows=[]
    for f,model,forms in preds:
        tested=[]
        for i,_,state,q in states:
            if not q['trims']:
                continue
            assert i==stream
            key='earlier' if state==16022 else 'afterCorner'
            expect,bug=forms[key]
            groups={}
            for face,p,a,r,loops in q['trims']:
                k=(tuple(p),tuple(a))
                groups.setdefault(k,[]).append((r,face,loops))
            axes=[([0,P,A],sorted(x[0] for x in rs)) for (P,A),rs in groups.items()]
            (j,_,_),=assign(model,axes)
            group=sorted(list(groups.values())[j])
            assert len(group)==2
            metrics=[]
            for ri,((_,_,loops),want) in enumerate(zip(group,expect)):
                loop,=loops
                points=[t[2] for t in loop]
                assert len(points)==4
                error=order_error(want,points)
                assert error<=BAR, (f,state,ri,error)
                for wrong in bug:
                    assert order_error(wrong[ri],points)>BAR
                    n['perturbationMisses']+=1
                metrics.append(error)
                n['trimLoops']+=1
                n['vertices']+=len(points)
            tested.append([state,*metrics])
        assert len(tested)==3
        rows.append([f,tested])
    assert n=={'trimLoops':24,'vertices':96,'perturbationMisses':96}
    fields=[[d,stream,p,p+24,'sheetBaseFlange.profileCorner'] for p in offs]
    fields.append([d,stream,gap_at,gap_at+8,'sheetCorner.checkedGap'])
    dest.write_text(json.dumps(dict(id=d,stream=stream,counts=n,rows=rows,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
