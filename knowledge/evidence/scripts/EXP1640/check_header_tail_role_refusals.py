"""Test header-tail words against typed logs, clocks and native counts."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'EXP210'))
from header_logs import read

with Path(sys.argv[2]).open() as f:
    known={(r['h'],r['cfg']):r for r in json.load(f)['rows']}
with Path(sys.argv[3]).open() as f:
    features=json.load(f)
native_siblings={r['h']:r for path in sys.argv[4:] for r in json.load(lzma.open(path))}
u=struct.Struct('<I').unpack_from
counts=defaultdict(Counter)
pairs=defaultdict(Counter)
rows=[]
for line in sys.stdin:
    src=json.loads(line)
    h,mode,c=src['h'],src['group'],src['code']
    current=src['sel']['selected']
    comparisons={}
    for cfg,text in [[-1,src.get('head')],*src['models']]:
        e=known.get((h,cfg))
        if not text or e is None:
            continue
        b=base64.b64decode(text)
        assert hashlib.sha256(b).hexdigest()==e['digest']
        t=b[e['after']:]
        kind='Header2' if cfg<0 else 'ModelHeader'
        match=counts[mode,kind]
        scope=cfg if cfg>=0 else current
        row=dict(h=h,code=c,cfg=cfg,current=current,length=len(t),stampEnd=e['after'],kind=kind,mode=mode)
        if len(t)>=26:
            clock=u(t,22)[0]
            logs=read(b,c)[2]
            event=[v[4] for _,_,stamps in logs for v in stamps if v[4]]
            ht=[x for x in src['history'] if x]
            own=features.get(h,{}).get(str(scope),[None,None])
            cmp=dict(anyLog=clock in event,lastPrintedLog=bool(event) and clock==event[-1],
                     latestLog=bool(event) and clock==max(event),firstHistory=bool(ht) and clock==ht[0],
                     latestHistory=bool(ht) and clock==ht[-1],ownFileCreation=clock==own[0],
                     ownModelStamp=clock==own[1],matchesLogEvents=sum(x==clock for x in event),
                     ownFeaturesAvailable=own[0] is not None,logsAvailable=bool(event),
                     shiftOwnCreation=sum(own[0] is not None and 0<=22+d<=len(t)-4 and
                                          u(t,22+d)[0]==own[0] for d in (-4,-2,2,4)))
            row['time']=cmp
            for k,v in cmp.items():
                if isinstance(v,bool):
                    match[k]+=v
        if len(e['boxes'])==1:
            at=e['boxes'][0][0]-4
            if at in (36,38):
                native=src['measures'][0] if src['measures'] is not None and scope==current else None
                siblings=native_siblings.get(h,{}).get('geometry',[])
                if native is None:
                    native=next((q['N'][0] for q in siblings if q['cfg']==scope and 'N'in q),None)
                if native is not None:
                    v=u(t,at)[0]
                    row['beforeBounds']=[at,v,native]
                    match['bodyCompared']+=1
                    match['bodyMatches']+=v==native
                    match['bodyAboveOne']+=native>1
                    match['bodyAboveOneMatches']+=native>1 and v==native
                    match['bodyZero']+=native==0
                    match['bodyZeroMatches']+=native==0 and v==native
        comparisons[cfg]=(row,t,b)
        rows.append(row)
    if -1 not in comparisons:
        continue
    hdr,t0,b0=comparisons[-1]
    for cfg,(row,t,b) in comparisons.items():
        if cfg<0:
            continue
        k=pairs[mode,'own' if cfg==current else 'sibling']
        k['pair']+=1
        k['sameTail']+=t==t0
        k['sameFull']+=b==b0
        k['sameTailOtherHeader']+=t==t0 and b!=b0
        k['sameCountWord']+=row.get('beforeBounds',[None,None])[1]==hdr.get('beforeBounds',[None,-1])[1]
        row['pair']=[t==t0,b==b0]
print(json.dumps(dict(counts=[[*k,v]for k,v in sorted(counts.items())],
                      pairs=[[*k,v]for k,v in sorted(pairs.items())],
                      rows=sorted(rows,key=lambda r:(r['h'],r['cfg']))),sort_keys=True,separators=(',',':')))
