"""Check the version field between the scoped empty strings and compact atom roster."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP191'))
from manager import manager, headers
from _cmgr_history_import import history

mode=sys.argv[2]
original=set(json.load(open(sys.argv[4])))
W=defaultdict(list)
if mode=='original':
    for h,c,i,a,z in json.load(open(sys.argv[3]))['rows']:W[h,i].append((c,a,z,a-156))
else:
    for r in json.load(lzma.open(S/'EXP1240/net-clock-prefix.json.xz'))['rows']:
        if r['file'] not in original and r['stampMatches'] and r['detailMatches']:
            k=r['stampAt']
            W[r['file'],r['stream']].append((r['code'],k+156,None,k))
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
E=b'\xff\xfe\xff\0'
ONE=struct.pack('<d',1)
C=Counter()
rows=[]
wordTests=Counter()
for ln in sys.stdin:
    h,c,rr,dirent=json.loads(ln)
    D={name.split('/')[-1]:(i,base64.b64decode(v)) for i,name,v in rr}
    i,b=D['CMgr']
    plan=W.pop((h,i),None)
    if not plan:continue
    a0=D.get('CMgrHdr2')
    if not a0:continue
    M=manager(b)
    H={x[4]:x for x in headers(a0[1],c)[0]}
    assert {x[3]:x[4]for x in M}=={k:r[6]for k,r in H.items()}
    saved=history(D['History'][1])
    for cc,a,z,k in plan:
        assert c==cc
        C['candidates']+=1
        if not b.startswith(E*2,a-8) or any(not b.startswith(ONE,a+o) for o in (28,60,92)):
            C['badEnvelope']+=1
            continue
        if U(b,a+100)!=1 or U(b,a+126)!=1:
            C['badVariant']+=1
            continue
        prior=[x for x in M if x[0]<a][-1]
        scope=prior[3]
        stamp=H[scope][5]
        if k is not None:assert U(b,k)==stamp
        nxt=next((x[0]for x in M if x[0]>a),len(b))
        if a+130>nxt or (z is not None and a+130>z):continue
        v=U(b,a+122)
        hit=[ix for ix,(release,_,_) in enumerate(saved) if release==v]
        earlier=any(ix<len(saved)-1 for ix in hit)
        tail=v==c
        compared=[d for d in (-4,-2,2,4) if U(b,a+122+d) in {r[0]for r in saved}]
        hasNames={k:sorted({ty for n,ty in dirent if n==k}) for k in H}
        variable=U(b,a+106)
        C['parsed']+=1
        C['matchesHistory']+=bool(hit)
        C['matchesLastCode']+=tail
        C['matchesEarlierOnly']+=earlier and not tail
        C['shiftedHistory']+=len(compared)
        C['hasOwnNativeDirectory']+=bool(hasNames[scope])
        C['competingConfigurations']+=len(H)>1
        C['notActive']+=not H[scope][3]
        C['nearWord106MatchesHistoryTime']+=any(t==variable for _,t,_ in saved)
        C['nearWord106MatchesBuildStamp']+=any(variable==d or variable==d&0xffffff for _,_,ww in saved for d in ww)
        for q in (100,106,114,122,126,136,148,168,200,212):
            if a+q+4>nxt or (z is not None and a+q+4>z):continue
            w=U(b,a+q)
            for l,y in [('activeFlag',H[scope][3]),('setStamp',stamp),('scopeID',scope)]:
                if l=='scopeID' and not y:continue
                if l=='activeFlag' and len(H)<2:continue
                wordTests[q,l,y==w]+=1
        rows.append(dict(h=h,i=i,c=c,scope=scope,start=a,stampAt=k,vAt=a+122,version=v,
                         hit=hit,current=tail,active=bool(H[scope][3]),siblings=sorted(set(H)-{scope}),
                         ownSource=hasNames[scope],shifted=compared))
by=defaultdict(list)
for r in rows:
    by[r['h']].append(r)
ties=[]
for h,rr in by.items():
    for r in rr:
        sid=[s['scope'] for s in rr if s['scope']!=r['scope'] and s['version']==r['version']]
        if sid:ties.append([h,r['scope'],sid])
print(json.dumps(dict(counts=C,absent=len(W),rows=sorted(rows,key=lambda r:(r['h'],r['start'])),
                      siblingTies=sorted(ties),controls=sorted([*k,v] for k,v in wordTests.items())),
                 sort_keys=True,separators=(',',':')))
