"""Tie the compact native header spans to the earlier checked chart records."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

original,net,census,root,out=map(Path,sys.argv[1:])
O,N=[json.loads(p.read_bytes()) for p in (original,net)]
assert len(O)==14 and len(N)==180 and json.load(open(census))['complete']==1000
old=json.load(lzma.open(root/'EXP1689/proof.json.xz'))
prev=json.loads((root/'EXP1779/residual-proof.json').read_text())
base={(r['h'],r['stream'],r['frame']):r for r in old['frames']}
delta=[];tot=Counter();byCode=defaultdict(Counter);L=Counter();width=0
for p in O:
    key=p['h'],p['stream'],p['frame']; r=base.pop(key)
    assert all(p[k]==r[k] for k in ('expandedDigest','streamDigest','code','config','bytes'))
    wanted={k['curve']:k for k in r['records']}
    entries=[]
    for s in p['rows']:
        z=wanted.pop(s['curve'])
        assert all(s[k]==z[k] for k in ('chart','data','surfaceOrder','dataRange','uvType'))
        assert s['chartRange']==z['positionRange'] and s['extraWords']==4*z['extraTupleCount'] and s['count']==z['sampleCount']
        assert s['limit']==[next(i[1] for i in z['limitWitnesses'] if i[0]==j) for j in (0,1)]
        sc=next(f[2][2] for f in s['fields'] if f[0]=='sense')
        for slot,_,kind,t,at in z['limitWitnesses']:
            role='first' if at==[0] else 'last' if at==[z['sampleCount']-1] else 'none' if not at else 'other'
            L[sc,slot,kind,role]+=1
        for k,owner,(a,b,value),ctrl in s['fields']:
            assert 0<=a<b<=p['bytes'] and not any(v[-1] for v in ctrl)
            if k=='chart_count':
                typ,kind,label='CHART','d','sampleCount'
            elif k=='uv_type':
                typ,kind,label='INTERSECTION_DATA','u','companionTypeByte'
                assert [a,b]==z['dataTypeRange']
            elif k=='sense':typ,kind,label='INTERSECTION','c','literalSenseCharacter'
            elif k.startswith('surface'):typ,kind,label='INTERSECTION','p','orderedSupportSlot'+k[-1]
            else:typ,kind,label='INTERSECTION','p',k+'Pointer'
            coarse=typ+'.'+('surface' if k.startswith('surface') else k)+'|'+kind
            tot[coarse]+=b-a;byCode[str(p['code'])][coarse]+=b-a
            entries.append([a,b,'localCompactIntersection.'+label,1805,'plain'])
    assert not wanted
    entries.sort();assert all(a[1]<=b[0] for a,b in zip(entries,entries[1:]))
    delta.append([*key,entries]);width+=sum(b-a for a,b,*_ in entries)
assert not base and width==6600 and sum(len(v) for *_,v in delta)==3132
assert all(prev['remainingByDeclaredField'][f]==n for f,n in tot.items())
assert all(prev['remainingBySaveCode'][c][f]==n for c,T in byCode.items() for f,n in T.items())
assert L['-',0,'L','first']==11 and L['-',1,'L','last']==8
raw=(json.dumps(delta,separators=(',',':'))+'\n').encode()
out.write_bytes(raw)
cens={}
ctrl={}
for n,rows in [('original',O),('net',N)]:
    c=Counter(); d=Counter()
    for frame in rows:
        c.update(frame['counts'])
        for s in frame['rows']:
            for k,i,v,cs in s['fields']:
                for _,match,full in cs:d['trials']+=1;d['isolated']+=match;d['compound']+=full
    cens[n]=dict(c);ctrl[n]=dict(d)
assert cens['original']['qualified']==348 and cens['net']['qualified']==905
assert ctrl==dict(original=dict(trials=11526,isolated=32,compound=0),net=dict(trials=29865,isolated=293,compound=0))
print(json.dumps(dict(counts=cens,shiftControls=ctrl,originalLimitStorageOrder=[[*k,v] for k,v in sorted(L.items())],
     originalSlots=3132,originalBytes=6600,deltaSHA256=sha256(raw).hexdigest(),
     rawProofSHA256={f.name:sha256(f.read_bytes()).hexdigest() for f in (original,net,census)}),
     separators=(',',':'),sort_keys=True))

