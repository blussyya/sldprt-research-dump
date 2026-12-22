from fractions import Fraction as Q
from hashlib import sha256
from functools import cache
import json
import struct
import sys

def word(s):
    return Q(struct.unpack('>d',bytes.fromhex(s))[0])

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,v): return tuple(a*x for x in v)
def dot(a,b): return sum(x*y for x,y in zip(a,b))

def bore(C,K,p,i,t):
    d=list(C[i-p:i+1])
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            k=i-p+j
            alpha=(t-K[k])/(K[k+p-r+1]-K[k])
            d[j]=add(mul(1-alpha,d[j-1]),mul(alpha,d[j]))
    return d[p]

def at(C,K,p,i,t):
    @cache
    def basis(j,h):
        if h==0:return Q(j==i),Q(0)
        l,d=basis(j,h-1)
        r,e=basis(j+1,h-1)
        a=K[j+h]-K[j];b=K[j+h+1]-K[j+1]
        return ((l*(t-K[j])/a if a else 0)+(r*(K[j+h+1]-t)/b if b else 0),
                ((l+d*(t-K[j]))/a if a else 0)+((-r+e*(K[j+h+1]-t))/b if b else 0))
    b=[basis(j,p) for j in range(i-p,i+1)]
    assert sum(x[0] for x in b)==1 and not sum(x[1] for x in b)
    point,tangent=(tuple(sum(C[i-p+j][k]*v[h] for j,v in enumerate(b)) for k in range(2)) for h in (0,1))
    D=[mul(p/(K[j+p+1]-K[j+1]),sub(C[j+1],C[j])) if K[j+p+1]!=K[j+1] else (Q(0),Q(0)) for j in range(len(C)-1)]
    assert point==bore(C,K,p,i,t)
    assert tangent==bore(D,K[1:-1],p-1,i-1,t)
    return point,tangent

from collections import Counter

def band(q):
    q=abs(q)
    n=q.numerator.bit_length()-q.denominator.bit_length()
    n-=q<Q(2)**n
    return [n,n+1]

def compare(t,l,h):
    assert l<h
    if t<l:return ['below',band(t-l)]
    if t>h:return ['above',band(t-h)]
    return ['low' if t==l else 'high' if t==h else 'interior',None]

def axis(a,ts):
    if 'refused' in a:return a
    p,n,k=a['degree'],a['nVerts'],a['nKnots']
    m=a['mults']; K=a['knots']['words']
    out={x:a[x] for x in ('periodic','closed','degree','nVerts','nKnots')}
    bounds={}
    null='c2bc928f996e0000'
    if k<=len(K)==len(m) and n>p>0 and all(0<x<=p+1 for x in m[:k]) and all(x==0 for x in m[k:]) and null not in K[:k]:
        T=list(map(word,K[:k]))
        J=[x for x,c in zip(T,m[:k]) for _ in range(c)]
        if all(x<y for x,y in zip(T,T[1:])) and len(J)==n+p+1 and J[p]<J[n]:
            bounds['canonical']=[J[p],J[n]]
    for q in ('original','extended'):
        r=a[q]
        if r and len(r['words'])==2 and null not in r['words']:
            lo,hi=map(word,r['words'])
            if lo<hi:bounds[q]=[lo,hi]
    out['missing']=[x for x in ('canonical','original','extended') if x not in bounds]
    out['extendedDiffers']=bounds.get('original')!=bounds.get('extended') if all(x in bounds for x in ('original','extended')) else None
    out['positions']={q:[compare(t,*b) for t in ts] for q,b in bounds.items()}
    return out

prior=json.load(open(sys.argv[1]))
want={(r['h'],e['edge'],v['fin']):(r,e,v) for r in prior for e in r['edges'] for v in e['terms'] if v['hostType']=='B_SURFACE' and v['periodic']==0}
out=[]
for f in json.load(sys.stdin):
    for e in f['edges']:
        for v in e['terms']:
            r,g,h=want.pop((f['h'],e['edge'],v['fin']))
            assert all(f[k]==r[k] for k in ('group','cfg','code','stream','expandedDigest'))
            assert all(e[k]==g[k] for k in ('body','literalPrimary'))
            assert h=={k:x for k,x in v.items() if k not in ('checkInput','surfaceInput')}
            row=dict(h=f['h'],group=f['group'],edge=e['edge'],fin=v['fin'],host=v['host'])
            out.append(row)
            a=v.get('surfaceInput',{})
            if not v['actualHostIdentity']:
                row['state']='host identity withheld';continue
            if not a or 'refused' in a:
                row['state']=a.get('refused','missing surface evidence');continue
            if any(p!=0 for p in a['special']):
                row['state']='surface companion override withheld';continue
            q=v['checkInput'];p=v['degree'];n=v['controls']
            K=[word(k) for k,m in zip(q['knots'],q['multiplicity']) for _ in range(m)]
            X=list(map(word,q['controls']));C=list(zip(X[::2],X[1::2]))
            assert not v['rational'] and len(K)==n+p+1 and len(C)==n
            z=[]
            for a0 in v['parameters']:
                t=word(a0['word'])
                s=[i for i in range(p,n) if K[i]<=t<=K[i+1] and K[i]<K[i+1]]
                assert s
                alternatives=[at(C,K,p,i,t)[0] for i in s]
                if len(set(alternatives))!=1:break
                z.append(alternatives[0])
            if len(z)!=2:
                row['state']='unequal one-sided UV at stored trim parameter';continue
            row['state']='compared'
            row['axes']=[axis(b,t) for b,t in zip(a['axes'],zip(*z))]
            row['uvDigest']=sha256(repr(z).encode()).hexdigest()
assert not want
out.sort(key=lambda a:(a['h'],a['edge'],a['fin']))
count={g:Counter() for g in ('original','net')}
for r in out:
    c=count[r['group']];c[r['state']]+=1
    for k,a in zip(('U','V'),r.get('axes',[])):
        f=k+('/periodic' if a.get('periodic') else '/nonperiodic')
        if 'refused' in a:c[f+'/missing axes']+=1;continue
        c[f+'/axis uses']+=1
        if a['extendedDiffers']:c[f+'/original vs extended differ']+=1
        for name in a['missing']:c[f+'/'+name+'/missing']+=1
        for name,pair in a['positions'].items():
            for status,_ in pair:c[f+'/'+name+'/'+status]+=1
print(json.dumps(dict(count=count,rows=out),sort_keys=True,separators=(',',':')))
