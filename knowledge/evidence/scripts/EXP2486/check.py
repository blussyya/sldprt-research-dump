from fractions import Fraction as Q
from collections import Counter,defaultdict
from math import isqrt
import json,struct,sys

def num(w):return Q(struct.unpack('>d',bytes.fromhex(w['bits']))[0])
def exact(a,b):return sum((num(x)-num(y))**2 for x,y in zip(a,b,strict=True))
def bound(v):
    M=10**24
    k=isqrt(v.numerator*M*M//v.denominator)
    return [k,k if Q(k,M)**2==v else k+1]
def match(T,V):
    if V['state']!='bound':return dict(state=V['state'],vertex=V['vertex'])
    if not T or not V['xyz'] or any(w['state']!='finite' for w in T+V['xyz']):
        return dict(state='missing or nonfinite endpoint words',vertex=V['vertex'])
    z=exact(T,V['xyz']);w=V['word']
    row=dict(state='compared',vertex=V['vertex'],point=V['point'],word=w,
             bitExact=all(x['bits']==y['bits'] for x,y in zip(T,V['xyz'],strict=True)),
             identicalCoordinates=z==0,distanceIn1eMinus24Metres=bound(z))
    if w is not None and w['state']=='finite' and num(w)>0:
        s=num(w)**2;row['vsPositiveVertexWord']=1 if z>s else -1 if z<s else 0
    return row

prior={(r['h'],e['edge']):(r,e) for r in json.load(open(sys.argv[1])) for e in r['edges']}
assert len(prior)==993
out=[];C=Counter();groups=defaultdict(Counter);types=defaultdict(Counter)
for r in json.load(sys.stdin):
    for e in r['edges']:
        a,b=prior.pop((r['h'],e['edge']))
        assert (r['expandedDigest'],r['cfg'],r['stream'],e['body'])==(a['expandedDigest'],a['cfg'],a['stream'],b['body'])
        assert [(t['fin'],t['face'],t['host'],t['trim']) for t in e['terms']]==[(t['fin'],t['face'],t['host'],t['trim']) for t in b['terms']]
        P,Q0=e['terms'];assert P['sense']!=Q0['sense']
        C['edges']+=1
        vv=[t['vertex'] for t in (P,Q0)]
        if all(v['state']=='literal null vertex' for v in vv):C['both literal null vertices']+=1
        elif all(v['state']=='bound' for v in vv):C['both actual points bound']+=1
        else:C['partially withheld vertex ownership']+=1
        rows=[]
        for t,order in [(P,vv),(Q0,vv[::-1])]:
            f={k:t[k] for k in ('fin','face','host','hostType','savedHost','trim','sense','senseOffset')}
            buckets=[C,groups[r['code']],types[t['hostType']]]
            for c in buckets:c['FIN terms']+=1
            a=[match(x,v) for x,v in zip(t['trimXYZ'],order,strict=True)]
            b=[match(x,v) for x,v in zip(t['trimXYZ'],order[::-1],strict=True)]
            for k,V in [('ownFirst',a),('reciprocalFirst',b)]:
                f[k]=V
                for s in V:
                    for c in buckets:
                        c[k+' '+s['state']]+=1
                        if s.get('bitExact'):c[k+' bitExact']+=1
                        if s.get('identicalCoordinates'):c[k+' exact coordinates']+=1
                        if 'vsPositiveVertexWord' in s:c[k+' word sign '+str(s['vsPositiveVertexWord'])]+=1
                for c in buckets:
                    c[k+' both exact coordinates']+=all(s.get('identicalCoordinates',False) for s in V)
            rows.append(f)
        out.append({k:r[k] for k in ('h','group','cfg','code','expandedDigest','stream')}|dict(edge=e['edge'],body=e['body'],terms=rows))
assert not prior and C['FIN terms']==1986
print(json.dumps(dict(counts=C,bySaveCode=groups,byHost=types,rows=out),sort_keys=True,separators=(',',':')))
