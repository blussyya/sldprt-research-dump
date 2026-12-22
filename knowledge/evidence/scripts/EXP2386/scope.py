import base64,gzip,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
rank=R.read_bytes()
assert sha256(rank).hexdigest()==json.loads((S/'EXP2317/ledger.json').read_text())['rankSHA256']
W=[r for r in json.loads(rank)['rows'] if r[5:7]==['copiedNamingLink.savedSecond','feature.name'] and r[8]=='Config-N-ResolvedFeatures']
assert len(W)==200 and sum(r[4]-r[3] for r in W)==39303
W=[r for r in W if r[4]-r[3] in (14,107,111)]
if mode=='scope':
    print(json.dumps(dict(rows=W)));sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (203,268)]
from feature_nodes import body,candidates,features_tag,clock
from topology_naming_rows import naming
keysrc=(S/'EXP2354/check.py').read_text()
exec(keysrc[keysrc.index('def keywords('):keysrc.index('\ndef left(')].replace("assert b.startswith(G)","assert b.startswith(bytes.fromhex('231dd571da8148a2a85898b21b89ef99'))"))
G=defaultdict(list)
for h,i,c,a,z,l,t,n,k in W:G[h,i].append((c,a,z,n))
I={(h,i,a):[z,q,p,t,end,k] for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz'))} if mode=='original' else {}
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
ERR=(AssertionError,ValueError,UnicodeError,IndexError,struct.error,ET.ParseError,zlib.error)
C=Counter();rows=[];longRows=[]
sig=bytes.fromhex('06000000000030520000')
def u(b,p):return struct.unpack_from('<I',b,p)[0]
def left(b,a):
    if a<16:return
    k=naming(b,a-16)
    if k and 0<k[2]<65536 and 700000000<=k[3]<=2200000000:return k
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    K=defaultdict(set)
    for i,n,data in ss:
        if 'keywords' not in n.lower():continue
        try:
            for k,name,t in keywords(n,base64.b64decode(data,validate=True)):K[k,name].add(t)
        except ERR:pass
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        if not m:continue
        cfg=int(m[1]); intervals=G.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not intervals:continue
        b=base64.b64decode(data,validate=True); C['streams']+=1
        names={}
        try: ns=list(candidates(b,features_tag(b)))
        except ERR:ns=[]
        for p,z,k,name in ns:
            if mode=='original' and len(K[k,name])!=1:continue
            try:f,_=body(b,z,len(b),c)
            except ERR:continue
            if f and (mode=='net' or [z,*f[:4],k]==I.get((h,i,p))):
                q,t,r,end,child=f
                names[p]=(k,clock(b,r+46),child,len(K[k,name])==1,u(b,t+21),u(b,t+25),u(b,t+29),u(b,t+41))
        def marker(z):
            p=z-37
            if p<0 or not b.startswith(sig,p):return
            return p
        if mode=='net':
            for z in names:
                if z>=14 and b[z-10:z-2]==bytes(8) and left(b,z-14):
                    intervals.append((c,z-14,z,len(b)))
                if marker(z):
                    keep=[z-w for w in (107,111) if left(b,z-w)]
                    if len(keep)==1:intervals.append((c,keep[0],z,len(b)))
        for code,a,z,n in intervals:
            assert c==code and n==len(b)
            C['width:'+str(z-a)]+=1
            k=left(b,a)
            if k is None or z not in names:
                C['unbound:'+str(z-a)]+=1
                C['leftUnbound:'+str(z-a)]+=k is None
                C['rightUnbound:'+str(z-a)]+=z not in names
                continue
            node,stamp,child,kw,*release=names[z]
            C['keywordBound:'+str(z-a)]+=kw
            if z-a==14:
                if b[a+4:z-2]!=bytes(8) or not 0<u(b,a)<65536:
                    C['shapeRefused14']+=1;continue
                C['shortGuarded']+=1
                if sum((t:=names.get(z+d)) is not None for d in (-4,-2,2,4)):
                    C['shiftedRightName']+=1;continue
                rows.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,p=a,guard=True,digest=sha256(b).hexdigest(),rightId=node,rightStamp=stamp))
            else:
                p=marker(z)
                if p is None or not 0x8000<=struct.unpack_from('<H',b,z-2)[0]<0xffff:
                    C['longTailRefused']+=1;continue
                C['longTailGuarded']+=1
                fields=[u(b,p+j) for j in (0,6,10,14,18,22)]
                for j,x in enumerate(fields):
                    C[f'rightId{j}']+=x==node
                    C[f'rightChildCount{j}']+=x==child
                    C[f'leftId{j}']+=x==k[2]
                    C[f'releaseOrBuild{j}']+=x in release
                shifts=[marker(z+d) is not None for d in (-4,-2,2,4)]
                C['longShift']+=sum(shifts)
                longRows.append([h,i,c,cfg,a,z,p,sha256(b).hexdigest(),kw,
                                 [x==node for x in fields],[x==child for x in fields],
                                 [x==k[2] for x in fields],[x in release for x in fields],shifts])
assert mode!='original' or not G
print(json.dumps(dict(counts=C,longRows=sorted(longRows),rows=sorted(rows,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
