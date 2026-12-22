from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import lzma
import struct
import sys
from triple import check_plane

S,E=map(Path,sys.argv[1:3])
sys.path.insert(0,str(E))
from box import cell,clip,into,minus,plus,project,square,times
catalog=json.loads((E/'net.json').read_bytes())
prior={(x['h'],x['curve']):x for x in catalog['rows'] if x['finiteCellArc']['verdict']=='simple arc through one radical join'}
assert len(prior)==14
files={k for k,_ in prior}
pin={r['h']:r for r in json.load(lzma.open(S/'EXP2271/net.json.xz')) if r['h'] in files}

def decode(bits):return tuple(Q(z[0]) for z in struct.iter_unpack('>d',bytes.fromhex(bits)))
def enclose(bits):return tuple(cell(bits[i:i+16]) for i in range(0,len(bits),16))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def s(a):return (a>0)-(a<0)
def m(x,n):return times(x,(n,n))
def total(a):
    q=(Q(0),Q(0))
    for r in a:q=plus(q,r)
    return q
def plane_cell(box,origin,normal):
    assert any(normal)
    D=total(m(minus(u,(o,o)),v) for u,o,v in zip(box,origin,normal,strict=True))
    return 1 if D[0]>0 else -1 if D[1]<0 else 0
def line_cell(box,anchor,U):
    assert any(U)
    t=None
    for a,b,d in zip(box,anchor,U,strict=True):
        l,h=minus(a,(b,b))
        if not d:
            if l>0 or h<0:return False
            continue
        J=tuple(sorted((l/d,h/d)))
        t=J if t is None else clip(t,J)
        if t is None:return False
    return True
assert plane_cell([(Q(1),Q(2)),(Q(0),Q(0)),(Q(0),Q(0))],(0,0,0),(1,0,0))==1
assert not line_cell([(Q(1),Q(2)),(Q(0),Q(0)),(Q(0),Q(0))],(0,0,0),(0,0,1))
result=[]
count=Counter()
for R in json.load(sys.stdin):
    q=pin.pop(R['h'])
    assert all(R[k]==q[k] for k in ('digest','streamDigest','code','config','group','status'))
    for n in R.get('hit',[]):
        k=R['h'],n['curve']
        if k not in prior:continue
        q=prior.pop(k)
        assert q['fin']==[z[:-1] for z in n['fins']] and n['reason']=='verified pair'
        C,T=sorted(zip(n['ordered'],n['sv']),key=lambda p:p[0][1]=='CONE')
        O,A,(Rc,)=map(decode,C[1])
        CO,D,(Base,),(sin,),(cos,)=map(decode,T[1])
        V=tuple(A[i-2]*D[i-1]-A[i-1]*D[i-2] for i in range(3))
        axes=D,V,A
        assert all(dot(a,a)==1 and all(x in (-1,0,1) for x in a) for a in axes)
        Kc,Lc,Hc=[dot(tuple(x-y for x,y in zip(O,CO,strict=True)),a) for a in axes]
        vals=[]
        for u,raw in zip(n['fins'],n['incident'],strict=True):
            count['actual FIN vertices']+=1
            if raw['refusal']:
                count['vertex custody withheld']+=1
                vals.append(dict(id=u[4],state=raw['refusal'],chain=raw['seen']))
                continue
            count['complete vertex chains']+=1
            L=[];P=[];triples=[]
            b=enclose(u[-1])
            r=decode(u[-1])
            for e,c,p,d in raw['edge']:
                q0,n0=decode(p),decode(d)
                X=[z-o for z,o in zip(r,q0,strict=True)]
                C=[X[i-2]*n0[i-1]-X[i-1]*n0[i-2] for i in range(3)]
                L.append([e,c,not any(C),line_cell(b,q0,n0)])
                count['third direct LINE incidences']+=1
            for z in raw['surface']:
                if z[2]!='PLANE':continue
                f,p,ti,o,n0=z
                P0,N=decode(o),decode(n0)
                d=s(dot([x-y for x,y in zip(r,P0,strict=True)],N))
                side=plane_cell(b,P0,N)
                assert not side or side==d
                P.append([f,p,d,side])
                count['third plane incidences']+=1
                if dot(N,D)==dot(N,V)==0 and dot(N,axes[2]):
                    off=-dot(N,tuple(x-y for x,y in zip(O,P0,strict=True)))/dot(N,axes[2])
                    tri=check_plane(Rc,Base,sin/cos,Kc,Lc,Hc,off,project(u[-1],O,axes),(clip,into,plus,minus,times,square))
                    triples.append(tri)
                    count['three support '+tri['status']]+=1
            fail=any(not z[-1] for z in L) or any(z[-1] for z in P) or any(z['status']=='no triple-support point in closed cell' for z in triples)
            count['strict additional source exclusion']+=fail
            count['one or more checked additional sources']+=bool(L or P)
            vals.append(dict(id=u[4],state='complete',chain=raw['seen'],additionalFaceTypes=[z[:3] for z in raw['surface']],
                             held=raw['hold'],line=L,plane=P,triple=triples,strictExclusion=fail))
        result.append(dict(h=R['h'],code=R['code'],digest=R['digest'],edge=n['edge'],curve=n['curve'],vertices=vals))
assert not pin and not prior and len(result)==14
print(json.dumps(dict(counts=count,rows=sorted(result,key=lambda q:(q['h'],q['curve']))),sort_keys=True,separators=(',',':')))
