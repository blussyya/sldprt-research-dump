"""Test complete independently framed release/build encodings inside the gap."""
import base64,gzip,json,re,struct,sys
from collections import Counter,defaultdict
from pathlib import Path

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/'EXP203'),str(S/'EXP1220')]
from feature_nodes import body,candidates,features_tag
from check_legacy_release_prefixes import history_versions
K=['copiedNamingLink.savedSecond','parameterRelease.savedRelease']
A={(h,c,i,a,z) for h,i,c,a,z,l,r,n,t in json.loads(rank.read_bytes())['rows']
   if [l,r]==K and t=='Config-N-ResolvedFeatures'}
assert A=={tuple(x) for x in json.loads((S/'EXP1930/scope.json').read_bytes())['rows']}
assert len(A)==114 and sum(z-a for _,_,_,a,z in A)==40001
if mode.startswith('scope'):
    prior=defaultdict(list)
    for h,i,j,rr in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
        assert j is None
        prior[h,i].extend((a,z) for a,z,*_ in rr)
    for exp in (2186,2194,2198,2215,2236,2243,2250,2253):
        for h,i,a,z,*_ in json.loads((S/f'EXP{exp}'/'proposal.json').read_bytes()):
            prior[h,i].append((a,z))
    assert all(z<=p or q<=a for h,c,i,a,z in A for p,q in prior[h,i])
    result=sorted(A) if mode=='scope-original' else json.loads((S/'EXP1930/net-scope.json').read_bytes())['rows']
    print(json.dumps(dict(rows=result),separators=(',',':')))
    raise SystemExit
Q=defaultdict(list)
for h,c,i,a,z in json.loads(Path(sys.argv[4]).read_bytes())['rows']:Q[h].append((c,i,a,z))
idx=defaultdict(dict)
if mode=='original':
    for h,i,p,q,j,k,t,e,f,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        idx[h,i][p]=(q,k,e,f)
C=Counter(); out=[]
patterns={'firstAdjacent':(0,4),'lastSeparated':(0,12),'lastAdjacentProjection':(0,4),'lastReversedProjection':(4,0)}
for h,c,rs in map(json.loads,sys.stdin):
    got={i:base64.b64decode(v,validate=True) for i,n,v in rs if n.endswith('-ResolvedFeatures')}
    hs=[base64.b64decode(v,validate=True) for i,n,v in rs if n.split('/')[-1]=='History']
    codes=set().union(*(history_versions(x) for x in hs))
    assert c in codes
    local={}
    for cc,i,a,z in Q.pop(h):
        assert cc==c
        b=got[i]
        if i not in local:
            T=defaultdict(set)
            try:nodes=list(candidates(b,features_tag(b)))
            except (ValueError,AssertionError,IndexError,UnicodeError,struct.error):nodes=[]
            for j,(p,q,f,_) in enumerate(nodes):
                stop=nodes[j+1][0] if j+1<len(nodes) else len(b)
                try:x,_=body(b,q,stop,c)
                except (ValueError,AssertionError,IndexError,UnicodeError,struct.error):continue
                if not x:continue
                _,k,_,e,_=x
                if mode=='original' and idx[h,i].get(p)!=(q,k,e,f):continue
                for role,off in [('firstAdjacent',(21,25)),('lastSeparated',(29,41))]:
                    v,w=(b[k+t:k+t+4] for t in off)
                    r=int.from_bytes(v,'little'); build=int.from_bytes(w,'little')
                    if r in codes and 1000000<=build<4000000:
                        T[role].add((v,w))
                        if role=='lastSeparated':
                            T['lastAdjacentProjection'].add((v,w))
                            T['lastReversedProjection'].add((v,w))
            local[i]=T
        C['windows']+=1
        boundary=struct.unpack_from('<III',b,z)
        if boundary[0] not in codes or boundary[1]!=0 or boundary[2] not in (0,128,524416) or b[z+12:z+48]!=bytes(36):
            C['withheldReleaseFence']+=1
            continue
        C['acceptedReleaseFence']+=1
        S0=struct.pack('<I',boundary[0]); T=local[i]
        C['directFencePositive']+=b[z:z+4]==S0
        C['directFenceShiftedPositive']+=sum(b[z+j:z+j+4]==S0 for j in (-4,-2,2,4))
        hits=[]
        for t in range(a,z-3):
            if b[t:t+4]==S0:
                C['bareFenceReleaseCopies']+=1
                shifted=sum(b[t+k:t+k+4]==S0 for k in (-4,-2,2,4) if a<=t+k<=z-4)
                exact_header=t+48<=z and b[t:t+48]==b[z:z+48]
                valid_header=t+48<=z and struct.unpack_from('<I',b,t+4)[0]==0 and struct.unpack_from('<I',b,t+8)[0] in (0,128,524416) and b[t+12:t+48]==bytes(36)
                C['bareHitShifted']+=shifted
                C['bareHitExactFenceHeader']+=exact_header
                C['bareHitValidFenceHeader']+=valid_header
                hits.append(['bareFenceRelease',t,shifted,exact_header,valid_header])
        for role,(x,y) in patterns.items():
            pairs=T[role]
            width=max(x,y)+4
            if not pairs or z-a<width:continue
            C[role+'EligibleWindows']+=1
            for t in range(a,z-width+1):
                if (b[t+x:t+x+4],b[t+y:t+y+4]) in pairs:
                    C[role+'ExactMatches']+=1
                    hits.append([role,t])
        if hits:out.append([h,i,c,a,z,hits])
assert not Q
print(json.dumps(dict(mode=mode,counts=dict(C),rows=sorted(out)),sort_keys=True,separators=(',',':')))
