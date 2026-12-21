import base64,json,math,struct,sys
from collections import Counter
from hashlib import sha256

forms={308:52,480:220,364:104,488:84,344:84,310:84,309:84}
M=struct.pack('<4d',-1,1,1,-1)
R=b'\xff\xfe\xff'
H=struct.Struct('<4H2I')
C=Counter(); out=[]
def right(b,z):
    if z<2 or z+6>=len(b)or not all(0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff for p in (z-2,z))or not b.startswith(R,z+2):
        return False
    k=b[z+5];x=b[z+6:z+6+2*k]
    if not 0<k<255 or len(x)!=2*k:return False
    try:return all(z.isprintable()for z in x.decode('utf-16le'))
    except UnicodeDecodeError:return False
wanted={h for h,_ in json.load(open(sys.argv[1]))['rows']}
seen=set()
for l in sys.stdin:
    h,c,ss=json.loads(l); assert h in wanted and h not in seen
    seen.add(h)
    for i,n,raw in ss:
        b=base64.b64decode(raw); dg=sha256(b).hexdigest(); cfg=int(n.split('Config-')[-1].split('-')[0])
        C['streams']+=1
        k=-1
        while (k:=b.find(M,k+1))>=0:
            C['markers']+=1
            for w,off in forms.items():
                a=k-off;z=a+w;t=k+32
                if a<28 or t+48>z or not right(b,z):continue
                C['rightCountedName']+=1
                p=a-12
                q=H.unpack_from(b,p-16)
                tag,ctx,fr,doc,feature,stamp=q
                if not(0x8000<=tag<0xffff and ctx==0 and 0x8000<=fr<0xffff and 0<doc<0x7fff and 0<feature<65536 and 600000000<=stamp<=2300000000):continue
                C['leftFrame']+=1
                candidate=struct.unpack_from('<6d',b,t)
                if not all(math.isfinite(x)and abs(x)<100 for x in candidate) or not math.hypot(*candidate[:3])>1e-8 or not abs(math.hypot(*candidate[3:])-1)<1e-12:continue
                if any(right(b,z+j)or b.startswith(M,k+j)for j in (-4,-2,2,4)):
                    C['shiftRefused']+=1;continue
                out.append([h,i,c,cfg,a,z,t,dg,p,None])
C['parsedScopeFiles']=len(seen)
print(json.dumps(dict(counts=C,rows=sorted(out)),separators=(',',':'),sort_keys=True))
