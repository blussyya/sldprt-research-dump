from collections import Counter,defaultdict
from fractions import Fraction as Q
from pathlib import Path
import json,sys
S=Path(sys.argv[1]); p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
sys.path.insert(0,str(S/'EXP2389'))
from box import cell,minus,plus,square,times
from math import floor

def sgn(v):return (v>0)-(v<0)
def strict(iv):return iv[0]>0 or iv[1]<0
def add(terms):
    return tuple(sum(a) for a in zip(*terms,strict=True))
def bins(x):
    k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-int(x<Q(2)**k)
def plane(B,P,N):
    if not dot(N,N):return None
    d=dot(P,N)
    t=add(times(a,(k,k)) for a,k in zip(B,N,strict=True))
    return dict(literalSign=sgn(d),cellExcludes=strict(t),
                squaredMetresExponent=bins(d*d/dot(N,N)) if d else None)
def rel(bits,O):
    P=[Q(struct.unpack('>d',bytes.fromhex(w))[0]) for w in bits]
    return [minus(cell(w),(x,x)) for w,x in zip(bits,O,strict=True)],sub(P,O)
def peer(s,bits):
    if s['type']=='PLANE':
        O,N=[v(s,k) for k in ('pvec','normal')]
        return plane(*rel(bits,O),N)
    if s['type']=='CYLINDER':
        O,A=[v(s,k) for k in ('pvec','axis')]
        r,=v(s,'radius'); a2=dot(A,A)
        if a2!=1 or r<=0:return None
        B,P=rel(bits,O)
        X=[minus(times(B[i-2],(A[i-1],A[i-1])),times(B[i-1],(A[i-2],A[i-2]))) for i in range(3)]
        q=minus(add(square(a) for a in X),(r*r,r*r))
        d=dot(cross(P,A),cross(P,A))-r*r
        return dict(literalSign=sgn(d),cellExcludes=strict(q))
    return None

old=json.loads((S/'EXP2172/proof.json').read_bytes())
want={(z['h'],e['edge']):(z,e) for z in old['sources'] for e in z['rows'] if e['status']=='ellipseFrameWithheld'}
assert len(want)==177
C=defaultdict(Counter); rows=[]
for z in json.load(sys.stdin):
    for e in z.get('rims',[]):
        j=want.pop((z['h'],e['edge']),None)
        if j is None:continue
        a,b=j
        assert e['status']=='joined' and a['frame']==z['expanded'] and a['stream']==z['stream'] and a['body']==z['body'] and e['ellipse']==b['ellipse']
        c=C[z['group']]
        if z['h'].startswith('a96f26c4') or b['e2148Source']:
            c['prior edge excluded']+=1
            continue
        o=e['source']; M,N,X=(v(o,k) for k in ('centre','normal','x_axis'))
        c['edges']+=1
        entry=dict(h=z['h'],config=z['config'],code=z['code'],frame=z['expanded'],stream=z['stream'],edge=e['edge'],ellipse=e['ellipse'],endpoints=[])
        c['sameRawAffinePlaneEdges']+=bool(dot(N,N) and dot(X,X) and not dot(N,X))
        entry['sameRawAffinePlane']=bool(dot(N,N) and dot(X,X) and not dot(N,X))
        for f in e['uses']:
            B,P=rel(f['point'],M)
            q=plane(B,P,N)
            g=peer(f['surface'],f['point'])
            c['endpoint uses']+=1
            for k,t in [('ellipse',q),('incident',g)]:
                if t is None:continue
                c[k+' tested']+=1
                c[k+' literal miss']+=bool(t['literalSign'])
                c[k+' cell excludes']+=t['cellExcludes']
            entry['endpoints'].append(dict(fin=f['fin'],vertex=f['vertex'],face=f['face'],support=f['surface']['id'],kind=f['surface']['type'],ellipsePlane=q,actualIncidentSupport=g))
        if any(x['ellipsePlane'] and x['ellipsePlane']['cellExcludes'] for x in entry['endpoints']):c['edges with ellipse-plane cell exclusion']+=1
        if entry['sameRawAffinePlane'] and any(x['ellipsePlane']['cellExcludes'] for x in entry['endpoints']):c['both models ellipse-plane cell exclusion edges']+=1
        rows.append(entry)
assert not want
print(json.dumps(dict(counts=C,rows=rows),sort_keys=True,separators=(',',':')))
