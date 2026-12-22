import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
S,R=map(Path,sys.argv[1:3]);mode,step=sys.argv[3:5]
xz=lambda p:json.loads(lzma.decompress(p.read_bytes()))
sys.path.insert(0,str(S/'EXP191'))
from manager import headers,manager,string
F='cmgrHeaderCopy.configurationStamp';T='cmgrClockGraph.firstEmptyCString'
rank=R.read_bytes()
assert sha256(rank).hexdigest()=='27469de9363c281317d6b6b1a37e7c56ca165a1958e75d83c81a0fd9f755922f'
rows=[q for q in json.loads(rank) if q[5:7]==[F,T]]
assert len(rows)==107 and sum(q[4]-q[3] for q in rows)==15408
O=set(xz(S/'EXP186/atlas.json.xz'))
A=defaultdict(list)
for q in xz(S/f'EXP1240/{mode}-clock-prefix.json.xz')['rows']:
    if q['stampMatches'] and q['detailMatches'] and (mode=='original' or q['file'] not in O):
        A[q['file']].append(q)
G={(h,i,a):[c,z,n] for h,i,c,a,z,l,r,n in rows} if mode=='original' else {}
assert mode!='original' or {h for h,i,a in G}<=set(A)
if mode=='original':
    windows=defaultdict(list)
    for h,i,c,a,z,*_ in rows:windows[h[:8],i].append((a,z))
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363):
        ledger=json.loads((S/f'EXP{n}/ledger.json').read_bytes())
        for h,i,j,ww in ledger.get('extractedDelta',[]):
            assert j is None
            assert all(z<=p or q<=a for a,z in windows[h[:8],i] for p,q,*_ in ww)
if step=='scope':
    print(json.dumps(dict(rows=sorted([h] for h in A))));exit()
native={r['h']:r for r in xz(S/'EXP1448/checked.json.xz')['rows'] if r['group']==mode}
typed={r['h']:r for r in xz(S/f'EXP1619/{mode}.json.xz')['rows'] if r['status']=='agrees'}
EMPTY=b'\xff\xfe\xff\0'
K=(-4,-2,0,2,4)
P=(100,104,108,128)
C=Counter()
records=[];pairProof=[]
for h,c,ss,ids in map(json.loads,sys.stdin):
    source=A.pop(h)
    streams={n.lower().removeprefix('contents/'):(i,base64.b64decode(v,validate=True)) for i,n,v in ss}
    i,b=streams['cmgr'];_,H=streams['cmgrhdr2']
    names=manager(b);head={r[4]:r for r in headers(H,c)[0]}
    data={}
    for s in source:
        a=s['stampAt']+4; z=a+144
        indexed=(h,i,a) in G
        if indexed:
            cc,finish,n=G.pop((h,i,a))
            assert c==cc and z==finish and n==len(b) and s['code']==c and i==s['stream']
            C['indexedOutsideWindows']+=1
        past=[r for r in names if r[2]<=s['detailStart']]
        if not past: C['noScopeOwner']+=1;continue
        u=past[-1];cfg=u[3];H0=head.get(cfg)
        stop=next((r[0] for r in names if r[0]>u[0]),len(b))
        if H0 is None or H0[6]!=u[4] or z+8>stop or cfg in data:
            C['boundaryOwnerRefusal']+=1;continue
        end,txt=string(b,s['detailStart'])
        ts,_=string(H,H0[0]+4)
        ts,_=string(H,ts+8)
        ts,_=string(H,ts+8)
        te,detail=string(H,ts)
        assert te==H0[1] and end==s['detailEnd'] and a==end+8
        if txt!=detail or struct.unpack_from('<I',b,a-4)[0]!=H0[5] or b[z:z+8]!=EMPTY*2:
            C['rawAnchorRefusal']+=1;continue
        v=b[a:z]
        C['guarded']+=1
        C['indexedGuarded']+=indexed
        C['shiftedPacketStarts']+=sum(b[z+d:z+d+8]==EMPTY*2 for d in K if d)
        C['zeroExcept100']+=v==bytes(100)+b'\x01'+bytes(43)
        C['indexedZeroExcept100']+=indexed and v==bytes(100)+b'\x01'+bytes(43)
        data[cfg]=(a,v,H0)
        records.append([h,i,c,cfg,a,sha256(v).hexdigest(),H0[3],cfg in ids])
    r=native.get(h,{}).get('sel',{}); ty=typed.get(h,{})
    selected=r.get('selected')
    trueFlags=sorted(k for k,row in head.items() if row[3]==1)
    presentIds=sorted(set(ids))
    if len(presentIds)<2:
        C['noCompetingNativeDirectory']+=1;continue
    if selected is None or trueFlags!=[selected] or ty.get('xml')!=selected or ty.get('flag')!=[selected] or sorted(r.get('ids',[]))!=presentIds:
        C['noIndependentSelection']+=1;continue
    header=streams.get('header2')
    sameFull=[k for k in presentIds if header and f'config-{k}-modelheader' in streams and header[1]==streams[f'config-{k}-modelheader'][1]]
    if selected not in data:
        C['noSelectedPacket']+=1;continue
    a,x,H1=data[selected]
    for sib in presentIds:
        if sib==selected:continue
        if sib not in data:
            C['noSiblingPacket']+=1;continue
        b0,y,H2=data[sib]
        C['pairs']+=1; C['sameFullPacket']+=x==y;C['uniqueFullModelHeader']+=sameFull==[selected]
        C['pairDistinctStamp']+=H1[5]!=H2[5]
        control=[]
        for p in P:
            V=[(struct.unpack_from('<I',x,p+d)[0],struct.unpack_from('<I',y,p+d)[0]) for d in K]
            control.append([[v==(1,0),v==(selected,sib),v==(H1[5],H2[5]),v[0]==v[1]] for v in V])
        # A matching pair is required at a common offset, not separate values found by scanning.
        allOffsets=[]
        for p in range(0,141,4):
            v=struct.unpack_from('<I',x,p)[0],struct.unpack_from('<I',y,p)[0]
            if v in ((1,0),(selected,sib),(H1[5],H2[5])):allOffsets.append([p,v==(1,0),v==(selected,sib),v==(H1[5],H2[5])])
        pairProof.append([h,i,c,selected,sib,a,b0,x==y,sameFull==[selected],H1[5]!=H2[5],control,allOffsets])
assert not G
C['missingInputFiles']=len(A)
print(json.dumps(dict(counts=C,rows=sorted(records),pairs=sorted(pairProof),missing=sorted(A)),separators=(',',':'),sort_keys=True))
