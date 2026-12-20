"""Frame candidate body fields before a stamped topology name."""
import base64,hashlib,json,re,struct,sys
from collections import Counter,defaultdict

M=defaultdict(list);mode=sys.argv[1]
if mode=='original':
    for h,i,c,a,z,l,r in json.load(open(sys.argv[2]))['rows']:
        if l=='componentBody.markerU16' and z-a==41:
            M[h,i].append(a-2)
I=struct.Struct('<I')
B=struct.Struct('<HHHHII')
KEY=struct.pack('<2d',1e100,1e100)
FF=bytes([255])*16
U=lambda b,p:I.unpack_from(b,p)[0]
H=lambda b,p:int.from_bytes(b[p:p+2],'little')
short=lambda t:0x8000<=t<65535
C=Counter()
def width(c):return 43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
for line in sys.stdin:
    h,i,c,bb,_=json.loads(line)
    K=width(c)
    b=base64.b64decode(bb)
    candidates=M.pop((h,i),[])if mode=='original' else [m.start()-23-K for m in re.finditer(re.escape(KEY),b)]
    if not candidates:continue
    digest=hashlib.sha256(b).hexdigest()
    rows=[]
    for x in candidates:
        q=x+K+3
        n=q+38
        if x<2 or n+20>len(b)or H(b,x)!=2 or not short(H(b,x-2))or not short(H(b,q-2)) or b[q-3]:continue
        if K>=67 and b[x+43:x+59]!=FF:continue
        if b[q+20:q+36]!=KEY or H(b,q+36) or U(b,q+8)>4096:continue
        if (U(b,q),U(b,q+4))not in ((1,0),(4294967295,4294967295)):continue
        tag,context,type_slot,doc,f,g=B.unpack_from(b,n)
        if not(short(tag)and context==0 and short(type_slot)and 0<=doc<32767 and 0<f<100000 and 700000000<g<2200000000):continue
        v=U(b,n+16)
        atom=U(b,x+11)
        if not(0<atom<32768 and v<=65535):continue
        rows.append([x+11,f,g,v,atom,[U(b,x+11+d)for d in (-4,-2,2,4)],U(b,x+7)])
    if rows:
        print(json.dumps(dict(file=h,stream=i,code=c,digest=digest,rows=rows),separators=(',',':')))
assert not M
