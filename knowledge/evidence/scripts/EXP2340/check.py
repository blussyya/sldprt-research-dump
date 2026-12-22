from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import struct
import sys

S,Q,O,N=map(Path,sys.argv[1:])
sys.path[:0]=[str(S/x) for x in ('EXP210','EXP191')]
from header_logs import read, EPOCH
from manager import headers,manager

sc={r['h']:r for r in json.loads(Q.read_text())['rows']}
fresh={r['h']:r for p in (O,N) for r in json.loads(p.read_text())['rows']}
prior={r['h']:r for k in ('original','net') for r in json.load(lzma.open(S/'EXP1619'/f'{k}.json.xz'))['rows'] if r['h'] in sc}
assert fresh==prior

def typed(b,code):
    end,lim,rr,_=read(b,code)
    allcreated=[(i,nm,row[4]) for i,nm,lst in rr for row in lst if row[-1]=='Created' and row[1]==0 and EPOCH[0]<=row[4]<EPOCH[1]]
    c=Counter(allcreated)
    return lim,end,c

out=[]
for line in sys.stdin:
    r=json.loads(line); h=r['h']; q=sc[h]; f=fresh[h]; c=f['code']
    B={name:(i,b64decode(v)) for i,name,v in r['rows']}
    assert len(B)==len(r['rows'])
    _,b=B['Header2']; _,m=B['CMgr']; _,ch=B['CMgrHdr2']; _,st=B['ModelStamps']
    H,_=headers(ch,c); M=manager(m); stv=struct.unpack_from('<I',st,4)[0]
    flags=[[x[4],x[0],struct.unpack_from('<I',ch,x[0])[0]] for x in H]
    assert [x[2] for x in flags]==[x[3] for x in H]
    active=[x[0] for x in flags if x[2]==1]
    assert active==q['sel']['active']==[f['selected']]
    assert {(x[4],x[6]) for x in H}=={(x[3],x[4]) for x in M}
    assert len(st)==12
    stamps=[x[4] for x in H if x[5]==stv]
    assert stamps==q['sel']['stamps']
    cfgs=r['configs']; assert f['selected'] in cfgs
    gl,ge,G=typed(b,c); assert G
    siblings=[]; parsed_siblings={}
    for id in cfgs:
        x=B.get(f'Config-{id}-ModelHeader')
        if x is None:
            siblings.append(dict(config=id,status='missingModelHeader'))
            continue
        i,other=x
        try:
            lim,end,L=typed(other,c)
        except (AssertionError,IndexError,ValueError,struct.error):
            siblings.append(dict(config=id,slot=i,status='headerLogGuardRejected',digest=sha256(other).hexdigest()))
            continue
        parsed_siblings[id]=L
        full=other==b
        first_diff=next((off for off,(x,y) in enumerate(zip(b,other)) if x!=y),min(len(b),len(other))) if not full else None
        log_prefix=other[:lim]==b[:gl]
        equal=G==L
        match=G&L
        own_names={(k,n) for k,n,s in L}
        wrong_second=sum(v for (k,n,s),v in G.items() if (k,n) in own_names and (k,n,s) not in L)
        siblings.append(dict(config=id,slot=i,status='parsed',digest=sha256(other).hexdigest(),length=len(other),
            logEnd=lim,checkedEnd=end,fullRawHeader=full,firstRawDifference=first_diff,rawPrefixThroughLogs=log_prefix,
            creationMultisetEqual=equal,matches=sum(match.values()),distinctMatches=len(match),
            created=sum(L.values()),distinctCreated=len(L),sharedIdNameWrongSecond=wrong_second))
    assert [p['config'] for p in siblings if p.get('fullRawHeader')]==active
    a0=[p for p in siblings if p['config']==f['selected']]
    assert len(a0)==1 and a0[0]['creationMultisetEqual'] and a0[0]['rawPrefixThroughLogs']
    wrong=[L for i,L in parsed_siblings.items() if i!=active[0]]
    exclusives=sum(v for k,v in G.items() if not any(k in L for L in wrong)) if wrong else None
    model_header_ids=sorted(int(m[1]) for k in B if (m:=re.fullmatch(r'Config-(\d+)-ModelHeader',k,re.I)))
    out.append(dict(h=h,group=f['group'],code=c,config=f['selected'],ordinaryConfigIds=cfgs,
        featuresConfig=f['xml'],cmgrActiveIds=active,cmgrRawFlagSlots=flags,stampMatches=stamps,modelHeaderIds=model_header_ids,
        shared=dict(slot=B['Header2'][0],digest=sha256(b).hexdigest(),length=len(b),logEnd=gl,checkedEnd=ge,
                    created=sum(G.values()),distinctCreated=len(G)),
        creationsExclusiveAmongParsedCopies=exclusives,configHeaders=siblings))
assert len(out)==6
print(json.dumps(dict(rows=sorted(out,key=lambda r:r['h'])),sort_keys=True,separators=(',',':')))
