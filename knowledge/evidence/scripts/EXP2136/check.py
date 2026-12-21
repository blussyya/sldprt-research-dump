from collections import Counter
from pathlib import Path
import json
import math
import sys

S=Path(sys.argv[1])
f=S/'EXP2130/check.py'
exec(compile(f.read_text().split('source=json.load(sys.stdin)',1)[0],str(f),'exec'),globals())
source=json.load(sys.stdin)
counts=Counter();groups={}; tests=[];codes=Counter();controls=Counter();deviation=[]
for s in source:
    c0=groups.setdefault(s['group'],Counter())
    c0[s['status']]+=1;counts[s['status']]+=1
    for a in s.get('rings',[]):
        R0=a['geom'];CR=a['ring']
        o=words(R0['pvec']);axis=words(R0['axis']);xAxis=words(R0['x_axis'])
        r,=words(R0['radius']);sin,=words(R0['sin_half_angle']);cos,=words(R0['cos_half_angle'])
        p=words(CR['centre']);n=words(CR['normal']);x=words(CR['x_axis']); saved,=words(CR['radius'])
        old={k:v for k,v in a.items() if k not in ('geom','ring')}
        base=dict(old,source=[s['h'],s['code'],s['config'],s['stream'],s['expanded']],group=s['group'],control=s['control'])
        if not (dot(axis,axis)==dot(xAxis,xAxis)==dot(n,n)==dot(x,x)==1 and dot(axis,xAxis)==dot(n,x)==0 and cos>0 and r>=0 and saved>0):
            status='storedFrameRefused'
        elif any(cross(axis,n)):
            status='circleNormalNotParallel'
        elif any(cross(axis,sub(p,o))):
            status='circleCentreOffAxis'
        else:
            h=dot(axis,sub(p,o))
            assert add(o,scale(axis,h))==p
            expected=r+h*sin/cos
            status='positiveCoaxialCircleRadius' if expected>0 else 'wrongConeBranch'
            if status=='positiveCoaxialCircleRadius':
                d=saved-expected; a0,a1,k=enc(expected)
                near=F(float(expected));dn=abs(near-expected)
                assert abs(d)>=dn
                for q in ('exactRingRadius' if not d else 'differentRingRadius',
                          'expectedBinary64' if a1 else 'expectedDyadicNotBinary64' if a0 else 'expectedNonDyadic'):
                    c0[q]+=1;counts[q]+=1
                if d:
                    deviation.append(to_bin(abs(d)))
                    v='differentButAtBinary64Floor' if abs(d)==dn else 'differentBeyondBinary64Floor'
                    c0[v]+=1;counts[v]+=1
                if h:
                    counts['nonzeroHeight']+=1;counts['wrongSlopeMatchesAtNonzeroHeight']+=saved==r-h*sin/cos
                for sign in (-1,1):
                    trial=add(p,scale(x,sign*saved)); dis=sub(trial,o)
                    axial=dot(dis,axis); transverse=cross(dis,axis)
                    assert axial==h and dot(transverse,transverse)==saved*saved
                    expr=cos*cos*dot(transverse,transverse)-(r*cos+axial*sin)**2
                    assert (expr==0)==(d==0)
                if s['control']:
                    controls[s['control']+('_exact' if not d else '_differs')]+=1
                base.update(heightNonzero=bool(h),expectedDyadic=a0,expectedBinary64=a1,
                            denominatorBits=k,exactSavedRadius=d==0,signedDifference=(d>0)-(d<0),
                            radiusErrorBinMetres=to_bin(abs(d)),minimumBinary64ErrorBinMetres=to_bin(dn),
                            savedNearest=abs(d)==dn)
                codes[(s['group'],s['code'])]+=1
        counts[status]+=1;c0[status]+=1
        tests.append(dict(base,status=status))
assert controls['priorExactCone_exact']==3 and controls['priorExactJoinControl_exact']==3
print(json.dumps(dict(counts=counts,groups=groups,controls=controls,codes=[[k,n,v]for(k,n),v in sorted(codes.items())],
                      distanceBinsMetres=[min(deviation),max(deviation)],rows=tests),
                 sort_keys=True,separators=(',',':')))
