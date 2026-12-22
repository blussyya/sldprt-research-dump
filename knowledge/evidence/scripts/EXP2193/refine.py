from pathlib import Path
import sys

p=Path(sys.argv[1]);s=p.read_text()
x='def whole_affine_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,tEdge):'
y='''def point_lower(B,X,Y,J,mode):
    v=[]
    for k,(x,y,j) in enumerate(zip(X,Y,J)):
        if mode=='normalizedGeometric':
            dx=sqrt_iv(inner(J,J));dy=sqrt_iv(inner(Y,Y))
            xi=sorted((B[1]*j/dx[0],B[1]*j/dx[1]));yi=sorted((B[2]*y/dy[0],B[2]*y/dy[1]))
        else:
            z=x if mode=='rawAffine' else j
            xi=(B[1]*z,B[1]*z);yi=(B[2]*y,B[2]*y)
        l,h=interval_add((B[3+k],B[3+k]),interval_add(xi,yi))
        v.append(Q(0) if l<=0<=h else min(l*l,h*h))
    assert B[0]>0
    return sum(v)/(B[0]**2)

'''
assert s.count(x)==1;s=s.replace(x,y+x)
a="            st=[(C,0)];o=summaries[mode]\n            while st:\n                P,k=st.pop(); rr=strip_bound(P,O,X,Y,J,mode)"
b="""            st=[(C,0,f,g)];o=summaries[mode]
            if o.get('pointExcludesThisPairing'): continue
            while st:
                P,k,lo,hi=st.pop(); rr=strip_bound(P,O,X,Y,J,mode)
                for B,u in ((P[0],lo),(P[-1],hi)):
                    lower=point_lower(B,X,Y,J,mode)
                    if lower>tEdge**2:
                        o['pointExcludesThisPairing']={'fraction':str(u),'distanceLowerPicometres':isqrt(lower.numerator*10**24//lower.denominator)}
                        break
                if o.get('pointExcludesThisPairing'):break"""
assert s.count(a)==1;s=s.replace(a,b)
a="                else:\n                    st.extend((v,k+1) for v in split(P))"
b="""                else:
                    mid=(lo+hi)/2
                    left,right=split(P)
                    st.extend(((right,k+1,mid,hi),(left,k+1,lo,mid)))"""
assert s.count(a)==1;s=s.replace(a,b)
a="C['allStrictlyBelowEdgeWord']=C['tooWide']==0 and hi<tEdge**2";b="C['allStrictlyBelowEdgeWord']=not C.get('pointExcludesThisPairing') and C['tooWide']==0 and hi<tEdge**2";assert s.count(a)==1;s=s.replace(a,b)
print(s,end='')
