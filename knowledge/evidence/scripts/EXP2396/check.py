from fractions import Fraction as Q
from pathlib import Path
import json
import lzma
import struct
import sys
from latent_half import branch_result

S,E=map(Path,sys.argv[1:3])
sys.path.insert(0,str(E))
from box import bounds,cell,clip,into,minus,plus,project,signed_root,square,times

records=json.loads((E/'net.json').read_bytes())
old={(a['h'],a['curve']):a for a in records['rows'] if a['finiteCellArc']['verdict']=='no two strict point witnesses'}
assert len(old)==14
native={r['h']:r for r in json.load(lzma.open(S/'EXP2271/net.json.xz')) if r['h'] in {h for h,_ in old}}
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def val(s):return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(s)))
def sign(q):return 1 if q[0]>0 else -1 if q[1]<0 else 0

def witness(R,B,b,K,L,H,yes):
    X,Y,Z=zip(*yes,strict=True)
    ZA=[plus(z,(H,H)) for z in Z]
    sy=list(map(sign,Y));sz=list(map(sign,ZA))
    if not all(sy+sz):
        return dict(status='point cells cross a signed-axis boundary')
    r2=square(R)
    j=clip(clip(r2,plus(square(X[0]),square(Y[0]))),plus(square(X[1]),square(Y[1])))
    if j is None:
        return dict(status='shared cylinder radius cell excluded',visited=0)

    def clip_pose(k,x,i):
        q=minus(k,square(Y[i]))
        sx=sign(x)
        if q[1]<0:return None,'cylinder'
        if sx and q[0]>0:
            x=clip(x,signed_root(q,sx))
            if x is None:return None,'cylinder'
        y=clip(signed_root(minus(k,square(x)),sy[i]),Y[i])
        if y is None:return None,'cylinder'
        ax=plus((K,K),x)
        rad=signed_root(plus(square(plus(y,(L,L))),square(ZA[i])),1)
        assert rad
        rho=clip(minus(rad,times((b,b),ax)),B)
        if rho is None:return None,'cone'
        return (x,y,rho),None

    def midpoint_test(rr,x,i):
        y=signed_root(minus((rr,rr),square((x,x))),sy[i])
        if not into(y,Y[i]):return None
        yh=square(plus(y,(L,L)))
        a,d=sorted(ZA[i],key=abs)
        e=signed_root(plus(yh,(a*a,a*a)),1)[1]-b*(K+x)
        f=signed_root(plus(yh,(d*d,d*d)),1)[0]-b*(K+x)
        if e>=f:return None
        return e,f,x,y

    todo=[((j,*X),0,'')]
    counts={'cylinder':0,'cone':0,'shared cone':0,'maximum depth':0}
    visited=0
    while todo and visited<2047:
        (r,x,y),d,path=todo.pop()
        visited+=1
        P,p=clip_pose(r,x,0)
        Q0,q=clip_pose(r,y,1)
        if P is None or Q0 is None:
            counts[p or q]+=1
            continue
        rad=clip(P[2],Q0[2])
        if rad is None:
            counts['shared cone']+=1
            continue
        rr=sum(r)/2
        if r2[0]<rr<r2[1]:
            pp,qq=[clip_pose((rr,rr),t[0],i)[0] for i,t in enumerate((P,Q0))]
            if pp and qq:
                def points(u,i):
                    lo,hi=u[0]
                    return [t for k in (1,2,3) if X[i][0]<(a:=lo+Q(k,4)*(hi-lo))<X[i][1] and (t:=midpoint_test(rr,a,i))]
                f=points(pp,0);g=points(qq,1)
                for a0 in f:
                    for b0 in g:
                        joint=clip(clip(a0[:2],b0[:2]),B)
                        if not joint or joint[0]>=joint[1]:continue
                        v=sum(joint)/2
                        assert B[0]<v<B[1]
                        for i,n in enumerate((a0,b0)):
                            xx,yy=n[2:]
                            assert X[i][0]<xx<X[i][1] and into(yy,Y[i])
                            rc=v+b*(K+xx)
                            assert rc>0
                            z=signed_root(minus((rc*rc,rc*rc),square(plus(yy,(L,L)))),sz[i])
                            assert into(z,ZA[i])
                        arc=branch_result(rr,v,b,K,L,sy,sz,(a0,b0),(plus,minus,times,square,signed_root,sign))
                        return dict(status='strict shared-carrier witness',visited=visited,path=path,refusals=counts,arc=arc)
        if d>=27:
            counts['maximum depth']+=1
            continue
        z=[r,P[0],Q0[0]]
        slot=d%3
        a,b0=z[slot]
        t=(a+b0)/2
        for k,m in enumerate(((a,t),(t,b0))):
            q0=z[:];q0[slot]=m
            todo.append((tuple(q0),d+1,path+str(k)))
    return dict(status='strict shared-carrier exclusion' if not todo and not counts['maximum depth'] else 'shared-carrier search withheld',
                visited=visited,remaining=len(todo),refusals=counts)

rows=[]
for r in json.load(sys.stdin):
    pin=native.pop(r['h'])
    assert all(pin[k]==r[k] for k in ('digest','streamDigest','group','code','config','status'))
    for a in r['hit']:
        k=r['h'],a['curve']
        if k not in old:continue
        q=old.pop(k)
        assert a['reason']=='verified pair' and q['surf']==a['ordered'] and q['chart']==a['chart']
        assert q['fin']==[z[:-1] for z in a['fins']]
        C,T=sorted(zip(a['ordered'],a['sv']),key=lambda p:p[0][1]=='CONE')
        O,A,(R,)=map(val,C[1])
        P,D,(B,),(sin,),(cos,)=map(val,T[1])
        V=cross(A,D)
        assert dot(A,D)==0 and all(dot(x,x)==1 and all(t in (-1,0,1) for t in x) for x in (A,D,V))
        K,L,H=[dot(sub(O,P),x) for x in (D,V,A)]
        frame=(D,V,A)
        boxes=[project(f[-1],O,frame) for f in a['fins']]
        m=witness(cell(C[1][2]),cell(T[1][2]),sin/cos,K,L,H,boxes)
        if r['h'].startswith('d9f52d81') and a['curve']==8:
            assert m['status']=='strict shared-carrier witness'
        rows.append(dict(h=r['h'],code=r['code'],frame=r['digest'],curve=a['curve'],edge=a['edge'],fin=q['fin'],
                         state=m))
assert not old and not native and len(rows)==14
print(json.dumps(sorted(rows,key=lambda a:(a['h'],a['curve'])),sort_keys=True,separators=(',',':')))
