from collections import Counter
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
old={r['h']:r for r in json.loads(lzma.decompress((S/'EXP2166/proof.json.xz').read_bytes()))['sources']}
def sense(x):
    assert x in ('+','-')
    return 1 if x=='+' else -1

def decode(w):
    return [F(struct.unpack('>d',bytes.fromhex(x))[0]) for x in w]

def arc(i,q,l,O,N0,known,reread):
    g=known[i['edge']];r=reread[i['edge']]
    assert g['circle']==r['circle']
    j,=[k for k,u in enumerate(r['uses']) if u['fin']==i['id']]
    u,h=r['uses'][j],g['uses'][j]
    peer=r['uses'][1-j]
    assert u['face']==h['face']==q['id'] and u['loop']==l['id'] and u['surface']==q['plane']
    assert h['status']=='exactCompleteRing' and u['vertex']==i['end'] and peer['vertex']==i['start']
    assert u['fin']==i['id'] and peer['fin']==i['opposite'] and u['faceSense']==q['faceSense']
    a=r['source'];M,N,X=[v(a,k)for k in ('centre','normal','x_axis')]
    R,=v(a,'radius')
    P,T=[decode(k['point']) for k in (peer,u)]
    assert ortho(N,X) and R>0
    assert not dot(sub(M,O),N0) and not sq(cross(N,N0))
    assert sq(sub(P,M))==sq(sub(T,M))==R*R and add(P,T)==mul(M,2)
    assert not dot(sub(P,M),N) and not dot(sub(T,M),N)
    k=sense(r['curveSense'])*sense(u['finSense'])
    assert k==g['directionInSavedFrame']*(1-2*j)
    return (M,R,P,T,mul(cross(N,sub(P,M)),k),sign(dot(N,N0))*k)

def line(i,O,N):
    a=i.get('line')
    if not a:return None
    P,T=map(decode,a['points']);A,D=[decode(a[v]) for v in ('org','dir')]
    if not sq(D) or P==T:return None
    if any(dot(sub(p,O),N) or sq(cross(sub(p,A),D)) for p in [P,T]):return None
    k=sense(a['curveSense'])*sense(a['finSense'])
    if dot(sub(T,P),D)*k<=0:return None
    return P,T

def pd2(p,a,b):
    d=sub(b,a)
    if not sq(d):return sq(sub(p,a))
    k=min(1,max(0,dot(sub(p,a),d)/sq(d)))
    return sq(sub(p,add(a,mul(d,k))))

def segd2(a,b,c,d):
    u,v=sub(b,a),sub(d,c);p=cross(u,v)
    if sq(p):
        j,k=[dot(cross(sub(c,a),w),p)/sq(p) for w in (v,u)]
        if 0<=j<=1 and 0<=k<=1:
            assert add(a,mul(u,j))==add(c,mul(v,k))
            return F(0)
    return min(pd2(a,c,d),pd2(b,c,d),pd2(c,a,b),pd2(d,a,b))

out=[]
C=Counter()
for z in json.load(sys.stdin):
    assert z['status']=='boundedNativeRoster'
    prev=old[z['h']]
    for k,new in [('body','body'),('config','config'),('code','code'),('frame','expanded'),('stream','stream')]:
        assert z[new]==prev[k]
    known={r['edge']:r for r in prev['results'] if r['arc']=='halfTurn'}
    reread={r['edge']:r for r in z['rims'] if r['status']=='joined'}
    faces=[]
    for q in z['planar']:
        N0=v(q['plane'],'normal');O=v(q['plane'],'pvec')
        assert sq(N0)>0
        row=dict(id=q['id'],surface=q['plane']['id'],faceSense=q['faceSense'],loops=[],
            allLoopBacklinks=q['allLoopBacklinks'],literalLoopEnd=q['literalLoopEnd'],
            optionalPreviousLinksAgree=q['optionalPreviousLinksAgree'],shellBodyRoutesAgree=q['shellBodyRoutesAgree'])
        faces.append(row)
        checked=[]
        for l in q['loops']:
            f=l['fins'];types=[a['typedCurve'] for a in f]
            tag={'id':l['id'],'count':len(f),'edgeTypes':sorted(map(str,types))}
            row['loops'].append(tag)
            tag['allFinBacklinks']=l['allFinBacklinks']
            if not l['allFinBacklinks']:
                tag['result']='finBacklinkRosterDiffers';continue
            if len(f)==1 and f[0].get('closedCircle'):
                c=f[0]['closedCircle'];g=c['curve'];M,N,X=[v(g,k) for k in ('centre','normal','x_axis')];R,=v(g,'radius')
                if not ortho(N,X) or R<=0 or dot(sub(M,O),N0) or sq(cross(N,N0)):
                    tag['result']='literalSingletonCircleNotAdmitted';continue
                k=sense(c['curveSense'])*sense(c['finSense'])*sign(dot(N,N0))
                tag.update(result='completeSingletonCircleLoop',orientation=k,wholeCircleEdge=f[0]['edge'])
                checked.append((l['id'],M,M,R,k))
                continue
            if len(f)!=4 or types.count('LINE')!=2 or types.count('CIRCLE')!=2:
                tag['result']='otherFinShape';continue
            j=types.index('CIRCLE');f=f[j:]+f[:j];a,x,b,y=f
            if [g['typedCurve'] for g in f]!=['CIRCLE','LINE','CIRCLE','LINE']:
                tag['result']='notAlternating';continue
            if any(g['edge'] not in known for g in (a,b)):
                tag['result']='uncheckedHalfTurn';continue
            if len({g['edge'] for g in f})!=4 or len({g['start'] for g in f})!=4 or any(
                g['start'] is None or g['end']!=n['start'] for g,n in zip(f,f[1:]+f[:1])):
                tag['result']='uncorroboratedFourVertexLoop';continue
            A=arc(a,q,l,O,N0,known,reread);B=arc(b,q,l,O,N0,known,reread)
            X=line(x,O,N0);Y=line(y,O,N0)
            if X is None or Y is None:
                tag['result']='literalLineNotAdmitted';continue
            M,R,P,T,K,ori=A;M1,R1,P1,T1,K1,ori1=B
            assert X==(T,P1) and Y==(T1,P)
            D=sub(M1,M)
            if R!=R1 or not sq(D) or dot(sub(P,M),D) or sub(T,M)!=sub(P1,M1) or sub(P,M)!=sub(T1,M1):
                tag['result']='centresOrGeneratorsDiffer';continue
            if ori!=ori1 or dot(K,D)>=0 or dot(K1,D)<=0:
                tag['result']='arcsDoNotSelectOppositeOutsideHalves';continue
            assert dot(mul(K,-1),D)>0 and dot(mul(K1,-1),D)<0
            assert sub(P1,T)==D and sub(P,T1)==mul(D,-1)
            assert not sq(cross(K,D)) and not sq(cross(K1,D))
            tag.update(result='completeStadiumLoop',orientation=ori,
                       halfTurnEdges=[a['edge'],b['edge']],lineEdges=[x['edge'],y['edge']],
                       orderedVertices=[i['start'] for i in f],reversedArcControlRejects=True)
            checked.append((l['id'],M,M1,R,ori))
        C.update(j['result'] for j in row['loops'])
        if not checked or len(checked)!=len(row['loops']):
            row['result']='notAllLoopsAdmitted';continue
        if not all(q[k] for k in ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree')):
            row['result']='faceRosterNotIndependentlyClosed';continue
        candidates=[]
        for o,A,B,R,k in checked:
            ins=[(i,a,b,r,k0) for i,a,b,r,k0 in checked if i!=o]
            if all(R>r and pd2(a,A,B)<(R-r)**2 and pd2(b,A,B)<(R-r)**2 for i,a,b,r,k0 in ins):
                candidates.append((o,k,ins))
        if len(candidates)!=1:
            row['result']='noUniqueStrictlyContainingOutline';continue
        o,k,ins=candidates[0]
        if any(segd2(a,b,c,d)<=(r+t)**2 for j,(_,a,b,r,_) in enumerate(ins) for _,c,d,t,_ in ins[j+1:]):
            row['result']='innerBoundariesNotDisjoint';continue
        if any(k0==k for i,a,b,r,k0 in ins):
            row['result']='innerBoundaryOrientationNotOpposite';continue
        row.update(result='completeRoundFaceBoundary',outerLoop=o,innerLoops=[i for i,*k in ins])
    C.update(f['result'] for f in faces)
    out.append(dict(h=z['h'],frame=z['expanded'],body=z['body'],code=z['code'],config=z['config'],group=z['group'],faces=faces))
assert sum(len(z['faces']) for z in out)==34
print(json.dumps(dict(counts=C,sources=out),sort_keys=True,separators=(',',':')))
