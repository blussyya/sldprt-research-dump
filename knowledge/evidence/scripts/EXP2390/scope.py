import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
rank=R.read_bytes()
assert sha256(rank).hexdigest()==json.loads((S/'EXP2317/ledger.json').read_text())['rankSHA256']
fam=[r for r in json.loads(rank)['rows'] if r[5:7]==['copiedNamingLink.savedSecond','copiedNamingLink.shortTag'] and r[8]=='Config-N-ResolvedFeatures']
assert len(fam)==843 and sum(r[4]-r[3] for r in fam)==34173
W=[r for r in fam if r[4]-r[3]==28]
assert len(W)==138
if mode=='scope':
    print(json.dumps(dict(rows=W)));sys.exit()
G=defaultdict(list)
for h,i,c,a,z,l,t,n,k in W:G[h,i].append((c,a,z,n))
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
C=Counter();rows=[]
def tag(t):return 0x8000<=t<0xffff
def key(b,p):
    if p<0 or p+16>len(b):return
    t,x,f,d,k,s=struct.unpack_from('<4H2I',b,p)
    if tag(t) and x==0 and tag(f) and 0<d<0x7fff and 0<k<65536 and 700000000<=s<=2200000000:
        return f,d,k,s
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=base64.b64decode(data,validate=True);cfg=int(m[1]); C['streams']+=1
        if mode=='original':
            win=G.pop((h,i),[])
        else:
            win=[]
            for v in re.finditer(rb'(?=[\x00-\xff][\x80-\xff]\x00\x00[\x00-\xff][\x80-\xff])',b):
                a=v.start()
                if key(b,a-16) and key(b,a+24):
                    win.append((c,a,a+28,len(b)))
        for code,a,z,n in win:
            assert c==code and n==len(b)
            C['windows']+=1
            left,middle,right=(key(b,p) for p in (a-16,a,z-4))
            if not (left and middle and right and left[:2]==middle[:2]==right[:2]):
                C['anchorRefused']+=1;continue
            if not all(0<v<65536 for v in struct.unpack_from('<2I',b,a+16)):
                C['footerRefused']+=1;continue
            if middle[2:] in (left[2:],right[2:]):
                C['sameMiddleKey']+=1;continue
            if any((v:=key(b,a+d)) and v[:2]==left[:2] for d in (-4,-2,2,4)):
                C['displacedFrameRefused']+=1;continue
            C['shape']+=1
            rows.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,guard=True,digest=sha256(b).hexdigest(),sameSideKey=left[2:]==right[2:]))
assert mode!='original' or not G
if mode=='net':
    by=defaultdict(lambda:defaultdict(list))
    for r in sorted(rows,key=lambda w:(w['h'],w['i'],w['a'])):by[r['c']][r['h']].append(r)
    rows=[r for code,files in sorted(by.items()) for h in sorted(files)[:12] for r in files[h][:2]]
C['nativeSample']=len(rows)
print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
