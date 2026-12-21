from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,re,struct,sys
S,I=map(Path,sys.argv[1:3]);mode=sys.argv[3]
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import read,declaration as L
G=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,l,k,n in json.load(I.open())['rows']:G[h,i].append((a,z,l,k))
SIG=L('moEndFaceSurfIdRep_c')+bytes(2)+L('moFR_c')
SIDE=L('moFromSktEntSurfIdRep_c')
C=Counter();out=[];anchors=[]
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def high(w):return 0x8000<=w<65535
def source(b,at,c):
    q=at+len(SIG)+2
    start=struct.unpack_from('<I',b)[0]
    if not (0<start<32768 and high(u16(b,q-2)) and u16(b,q-2)&32767<start):return None
    try: hh,text,_,_,_,z,_=read(b,q,c)
    except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):return None
    if text or len(hh)!=2 or any(len(r)!=2 or r[1]-r[0]!=2 or not 0<u16(b,r[0])<start for r in hh):return None
    t=z+28;u=t+len(SIDE)
    if u+38>len(b) or not b.startswith(SIDE,t) or b[z+20:z+28]!=bytes(8):return None
    ctx,fr,doc,owner,stamp=struct.unpack_from('<3H2I',b,u)
    if ctx or not high(fr) or doc!=(fr&32767)+2 or fr+3>=65535:return None
    if not 0<owner<65536 or not 700000000<=stamp<=2200000000:return None
    if struct.unpack_from('<2I',b,z+12)!=(owner,stamp):return None
    if struct.unpack_from('<4H2I',b,u+18)!=(fr+3,0,fr,doc,owner,stamp):return None
    # Literal cap allocates class and object before literal FR. The short EXT then allocates
    # exactly one object. Its two preloaded string references allocate nothing.
    # The next literal side allocates FR+3, and its own child independently repeats that tag.
    return [at,u+18,fr,doc,start,[r[0] for r in hh],t]
for line in sys.stdin:
    h,c,rr=json.loads(line)
    for i,n,v in rr:
        if not n.endswith('-ResolvedFeatures') or mode=='original' and not G[h,i]:continue
        b=base64.b64decode(v);A=[]
        for m in re.finditer(re.escape(SIG),b):
            C['literalLead']+=1
            if (r:=source(b,m.start(),c)) is not None:A.append(r)
        if len(A)!=1:
            C['ambiguousFrame']+=len(A)>1
            continue
        anc,child,fr,doc,start,handles,side=A[0]
        C['anchors']+=1
        anchors.append([h,i,c,*A[0]])
        arr=sorted(G[h,i]);starts=[x[0] for x in arr]
        for off,k,width,name in ((-2,40,2,'moEndFaceSurfIdRep_c'),(3,74,1,'moFromSktEntSurfIdRep_c')):
            for m in re.compile(re.escape(struct.pack('<4H',fr+off,0,fr,doc))).finditer(b,child):
                a=m.start();z=a+4
                if a==child:continue
                if a+16+width*4>len(b):continue
                owner,stamp=struct.unpack_from('<2I',b,a+8)
                if not (0<owner<65536 and 700000000<=stamp<=2200000000):continue
                if mode=='original':
                    j=bisect_right(starts,a)-1
                    if j<0 or not arr[j][0]<=a<z<=arr[j][1]:continue
                    bound=arr[j]
                else:bound=[a,z,'heldout','heldout']
                near=[j for j in (-4,-2,2,4) if b[a+j:a+j+8]==b[a:a+8]]
                assert not near
                C['guardedCandidates']+=1
                out.append(dict(h=h,i=i,c=c,a=a,z=z,width=width,expected=k,name=name,owner=owner,stamp=stamp,dg=sha256(b).hexdigest(),
                                at=a,body=a+2,bound=bound,anchor=A[0],localClass=fr+off))
print(json.dumps(dict(counts=C,anchors=sorted(anchors),rows=sorted(out,key=lambda x:(x['h'],x['i'],x['a']))),separators=(',',':'),sort_keys=True))
