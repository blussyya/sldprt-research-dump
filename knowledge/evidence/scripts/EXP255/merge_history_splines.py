"""EXP-255. Add the History items and declared spline copy to the atlas."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
def annotations():
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp,*replace):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',*replace)])

    for sha,i,code,_,start,end,w,count,rows in checked(252):
        assert len(rows)==count and rows[0][0]==start and rows[-1][-1]==end
        for a,p,r,s,q,z in rows:
            assert q-s==w and z-q==8
            add(sha,i,a,p,'featureHistory.itemClassTag',252)
            add(sha,i,p,p+18,'featureHistory.itemPrefixUnknown',252)
            add(sha,i,p+18,r,'featureHistory.itemString',252)
            add(sha,i,r,s-2,'featureHistory.featureClassTag',252)
            add(sha,i,s-2,s,'featureHistory.compClassTag',252)
            add(sha,i,s,s+2,'featureHistory.compMarker',252)
            add(sha,i,s+2,s+6,'featureHistory.compWordUnknown',252)
            add(sha,i,s+6,s+43,'featureHistory.compBodyUnknown',252)
            if w>43:
                add(sha,i,s+43,s+59,'featureHistory.compFF',252)
                add(sha,i,s+59,q,'featureHistory.compTailUnknown',252)
            add(sha,i,q,q+4,'featureHistory.featureId',252)
            add(sha,i,q+4,z,'featureHistory.featureWordUnknown',252)

    for sha,i,code,*planes in checked(253):
        for _,at,p,z,has,w,proof in planes:
            assert p-at==73+72*has and z-p==w
            add(sha,i,at,at+24,'defaultPlane.origin',253,'plane')
            add(sha,i,at+24,at+48,'defaultPlane.normal',253,'plane')
            add(sha,i,at+48,at+49,'defaultPlane.hasMatrix',253,'plane')
            add(sha,i,at+49,p-24,'defaultPlane.matrix',253,'plane')
            add(sha,i,p-24,p,'defaultPlane.zeroVectorUnknown',253,'plane')
            add(sha,i,p,p+9,'defaultPlane.rectanglePrefixUnknown',253,'plane')
            add(sha,i,p+9,p+41,'defaultPlane.rectangleLimits',253,'plane')
            add(sha,i,p+41,p+56,'defaultPlane.rectangleWordsUnknown',253,'plane')
            add(sha,i,p+56,p+80,'defaultPlane.rectangleOffset',253,'plane')
            add(sha,i,p+80,z,'defaultPlane.rectangleTailUnknown',253,'plane')

    for sha,i,code,a,p,h,k,*rest in checked(254):
        add(sha,i,a,p,'declaredSpline.declaration',254)
        add(sha,i,p,p+2,'declaredSpline.handleCount',254)
        add(sha,i,p+2,h,'declaredSpline.handles',254)
        add(sha,i,h,k,'declaredSpline.prefixUnknown',254)
        add(sha,i,k,k+4,'declaredSpline.knotCount',254)
        if len(rest)==1:
            assert rest[0]==k+4
            continue
        c,e,q,z,degree,mode=rest
        add(sha,i,k+4,c,'declaredSpline.knots',254)
        add(sha,i,c,c+4,'declaredSpline.controlCount',254)
        add(sha,i,c+4,e,'declaredSpline.controlXYZ',254)
        add(sha,i,e,q,'declaredSpline.arrayPrefixUnknown',254)
        add(sha,i,q,q+4,'declaredSpline.paramMarker',254)
        add(sha,i,q+4,q+20,'declaredSpline.parameterLimits',254)
        add(sha,i,q+20,z,'declaredSpline.weights' if mode==0xffffffff else
            'declaredSpline.extraValuesUnknown',254)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251)]
    wanted=annotations()
    conflicts=defaultdict(Counter)
    result=[]
    left=defaultdict(Counter)
    named=Counter()
    added=defaultdict(Counter)
    totals=Counter(files=len(atlas),streams=len(ledger))

    def layer(sha,i,j,k,n,initial):
        key=(sha[:8],i,j)
        prior=initial
        for old in stack:
            prior=merge(prior,old.pop(key,[]),n)
        edit=plan(prior,wanted.pop(key,[]),conflicts)
        if edit:
            result.append([*key,edit])
        kind='extracted' if j is None else 'expanded'
        for a,z,label,exp,old_label in edit:
            added[exp][kind if old_label=='outside' else old_label]+=z-a
        for a,z,label,*_ in merge(prior,edit,n):
            if label=='outside':
                left[kind][k]+=z-a
            if label.lower().endswith('unknown') or label=='sketch.object':
                named[label]+=z-a
        totals[kind]+=n

    for sha,(_,_,size,_,streams) in atlas.items():
        totals['physical']+=size
        for i,(kind,n,parts) in enumerate(streams):
            layer(sha,i,None,kind,n,ledger[sha[:8],i])
            for j,part in enumerate(parts):
                layer(sha,i,j,kind,part[4],part[-1])
    assert not wanted and all(not old for old in stack)
    result.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
