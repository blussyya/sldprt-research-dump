from collections import Counter,defaultdict
from hashlib import sha256
import base64,gzip,json,struct,sys,lzma,re
from pathlib import Path

S,rank=map(Path,sys.argv[1:3]);mode=sys.argv[3];rf='Config-N-ResolvedFeatures'
assert mode in ('original','net')
roles=('parameterDisplayTail.emptyCString','feature.name')
want=defaultdict(list)
for h,i,c,a,b,l,r,n,ty in json.loads(rank.read_bytes())['rows']:
    if ty==rf and (l,r)==roles:
        want[h,i].append((a,b,c,n))
if mode=='net':want.clear()
ix=defaultdict(dict)
for h,i,a,z,_,_,_,e,ident,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    ix[h,i][a]=(z,e,ident)
exclude=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body,candidates,features_tag,string

EMPTY=bytes.fromhex('fffeff00')
SHIFT=(-4,-2,2,4)
X=Counter();out=[]
def empty_slot(b,a,c):
    if a<4 or b[a-4:a]!=EMPTY:return None
    p=a
    if 7000<=c<10000:
        if b[p:p+4]!=b'\xff'*4:return None
        p+=4
        choices=(24,)
    elif c>=11000:
        choices=(0,56)
    else:return None
    if p+110>len(b) or b[p:p+2]!=b'\x86\0' or b[p+4:p+106]!=bytes(102):return None
    w,=struct.unpack_from('<H',b,p+2)
    if w not in choices or b[p+106:p+110]!=EMPTY:return None
    e,s=string(b,p+106)
    assert s=='' and e==p+110
    return p+106

def finish(b,z,tag,c):
    if tag is None or z<0:return None
    try:
        t=next(candidates(b[z:z+32768],tag),None)
        if not t or t[0]!=0:return None
        a,w,i,_=t
        B,_=body(b,z+w,len(b),c)
        if not B:return None
        return z+w,B[-2],i
    except (AssertionError,UnicodeError,struct.error,IndexError,ValueError):
        return None

files=set()
for h,c,rows in map(json.loads,sys.stdin):
    if mode=='net' and h in exclude:continue
    for i,_,v in rows:
        b=base64.b64decode(v)
        W=want.pop((h,i),[])
        if mode=='original' and not W:continue
        X['rfStreams']+=1;files.add(h)
        try:tag=features_tag(b)
        except (AssertionError,struct.error,IndexError):tag=None
        if mode=='net':
            # A held-out prefix must start at a physical counted empty CString;
            # don't reuse any Original local short feature-tag number.
            P=EMPTY+(b'\xff'*4 if 7000<=c<10000 else b'')+b'\x86\0'
            W=[(m.start()+4,None,c,len(b)) for m in re.finditer(re.escape(P),b)]
        for a,z,cc,n in W:
            assert cc==c and n==len(b)
            X['outerCandidates']+=1
            q=empty_slot(b,a,c)
            if q is None:continue
            X['secondCountedEmptyGrammar']+=1
            if z is not None:
                if q+4>=z:continue
                ctr=[z]
            else:
                # The held-out grammar need not have the Original right-gap width.
                # Keep the fixed-width comparison separate from this name search.
                X['sameOriginalRightDistance']+=sum(
                    finish(b,q+4+j,tag,c) is not None for j in (20,24,30,176,190))
                key=struct.pack('<H',tag)+bytes.fromhex('fffeff') if tag is not None else None
                ctr=[] if key is None else [m.start() for m in re.compile(re.escape(key)).finditer(
                    b,q+4,min(len(b),q+4+512)) if finish(b,m.start(),tag,c)]
                X['oneTypedFollowingNameIn512']+=int(len(ctr)==1)
            if len(ctr)!=1:continue
            right,=ctr
            data=finish(b,right,tag,c)
            if not data:continue
            if mode=='original' and ix[h,i].get(right)!=data:continue
            g=sum(empty_slot(b,a+j,c) is not None for j in SHIFT)
            k=sum(finish(b,right+j,tag,c) is not None for j in SHIFT)
            if g or k:
                X['displacedControlRefused']+=1
                continue
            X['admitted']+=1
            out.append(dict(h=h,i=i,code=c,a=a,z=right,q=q,end=q+4,
                countedOffset=q-a,rightGap=right-q-4,rightFeature=data[-1],streamSHA256=sha256(b).hexdigest(),
                originalRightIndex=mode=='original',leftShiftHits=g,rightShiftHits=k))
assert not want
if mode=='original':
    prior={(h,i):(n,d) for h,i,n,d in json.loads((S/'EXP1901/direct-streams.json').read_bytes())}
    assert all(prior[x['h'],x['i']][1]==x['streamSHA256'] for x in out)
print(json.dumps(dict(counts=X,filesScanned=len(files),acceptedFiles=len({x['h'] for x in out}),
    acceptedSaveCodes=sorted({x['code'] for x in out}),rows=sorted(out,key=lambda x:(x['h'],x['i'],x['a']))),
    sort_keys=True,separators=(',',':')))
