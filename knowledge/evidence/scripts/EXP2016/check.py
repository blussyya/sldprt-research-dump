from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import base64,hashlib,json,lzma,re,struct,sys

p=Path(sys.argv[1]);mode=sys.argv[2]
sys.path[:0]=[str(p/'EXP1599'),str(p/'EXP191')]
from manager import manager,headers
from _cmgr_history_import import history
from manager import string

sha=lambda v:hashlib.sha256(v).hexdigest()
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
std=struct.pack('<12d',0,0,0,1,0,0,0,1,0,0,0,1)
E=b'\xff\xfe\xff\x00'
q=json.load(lzma.open(p/'EXP1599'/f'{mode}.json.xz'))['rows']
old={(r['h'],r['i'],r['start']):r for r in q}
scope=json.load(open(sys.argv[3]))['rows']
W=defaultdict(list)
for h,i,c,a,z,*_ in scope:
    r=old[h,i,a]
    assert z==a+122 and c==r['c'] and r['vAt']==z
    W[h].append(r)
assert sum(map(len,W.values()))==len(q)==len(scope)

def timestamp(v):
    return datetime.fromtimestamp(v,tz=timezone.utc)

def dos(t):
    if not 1980<=t.year<=2107:return None
    d=((t.year-1980)<<9)|(t.month<<5)|t.day
    hm=(t.hour<<11)|(t.minute<<5)|(t.second//2)
    return (d<<16)|hm

def dos_valid(v):
    year=1980+(v>>25);month=(v>>21)&15;day=(v>>16)&31
    h=(v>>11)&31;m=(v>>5)&63;s=2*(v&31)
    try:datetime(year,month,day,h,m,s)
    except ValueError:return False
    return True

def declarations(b):
    for hit in re.finditer(b'\xff\xff\x01\x00',b):
        a=hit.start()
        if a+6>len(b):continue
        n=H(b,a+4)
        w=b[a+6:a+6+n]
        if len(w)==n and 4<=n<=96 and re.fullmatch(b'[A-Za-z_][A-Za-z0-9_]*',w):
            yield a,w.lower()

C=Counter();A=defaultdict(Counter);proof=[]
for ln in sys.stdin:
    h,c,raw,_=json.loads(ln)
    want=W.pop(h)
    D={s.split('/')[-1]:(i,base64.b64decode(v)) for i,s,v in raw}
    i,b=D['CMgr'];_,hd=D['CMgrHdr2'];_,hi=D['History']
    M=manager(b);T={x[4]:x for x in headers(hd,c)[0]}
    assert {x[3]:x[4] for x in M}=={k:r[6] for k,r in T.items()}
    saved=history(hi)
    dts=[timestamp(t) for _,t,_ in saved if t]
    histDwords={u for v,t,ls in saved for u in (v,t,*ls)}|{v&0xffffff for z,t,ls in saved for v in ls}
    hmeta={'time':{t for v,t,_ in saved}, 'dos UTC':{dos(t) for t in dts},'dword':histDwords,
           'entry count':{len(saved)},'trailer words':{v for a,b,ls in saved for v in ls}}
    typed=[(pos,w) for stream in (b,hd,hi) for pos,w in declarations(stream)]
    transform=[n for _,n in typed if any(t in n for t in (b'transform',b'matrix',b'pose',b'placement'))]
    C['files']+=1;C['filesWithTransformLikeTypedNames']+=bool(transform)
    C['transformLikeTypedDeclarations']+=len(transform);C['typedDeclarations']+=len(typed)
    for r in want:
        a=r['start'];bound=a+122
        assert c==r['c'] and i==r['i'] and b.startswith(E*2,a-8)
        assert all(b.startswith(struct.pack('<d',1),a+o) for o in (28,60,92))
        assert U(b,a+100)==U(b,a+126)==1
        assert U(b,bound)==r['version']
        here=[x for x in M if x[0]<a][-1]
        assert here[3]==r['scope'] and U(b,r['stampAt'])==T[r['scope']][5]
        assert a+130<=next((x[0] for x in M if x[0]>a),len(b))
        co=b[a+4:a+100]
        v0,v1=U(b,a+106),U(b,a+114)
        shifts=sum(b[a+4+t:a+100+t]==std for t in (-4,-2,2,4))
        far=[match for match in re.finditer(re.escape(co),b) if not a-4<=match.start()<=a+8]
        C['rows']+=1;C['fullIdentityBlock']+=co==std;C['identityShiftMatches']+=shifts
        C['rowsWithSameBlockElsewhereInCMgr']+=bool(far)
        C['rowsWithSameBlockInHeaderOrHistory']+=co in hd or co in hi
        C['packedDOSFieldsValid106']+=dos_valid(v0)
        C['packedDOSFieldsValid114']+=dos_valid(v1)
        h106=[k for k,v in hmeta.items() if v0 in v];h114=[k for k,v in hmeta.items() if v1 in v]
        for off,match in [(106,h106),(114,h114)]:
            for name in match:C[f'word{off} match {name}']+=1
        for k,y in [('own stamp',T[r['scope']][5]),('own id',r['scope']),
                   ('manager record count',len(M)),('own activity flag',T[r['scope']][3])]:
            C[f'106 equals {k}']+=v0==y
            C[f'114 equals {k}']+=v1==y
        A['whole'][sha(b[a:bound])]+=1
        A['coefficients'][sha(co)]+=1
        A['word106'][sha(b[a+106:a+110])]+=1
        A['word114'][sha(b[a+114:a+118])]+=1
        A['releaseCode'][c]+=1
        proof.append([h,i,c,r['scope'],a,bound,sha(b),sha(co),h106,h114,bool(far)])
assert not W
print(json.dumps({'counts':C,'histograms':{k:sorted(v.values(),reverse=True) for k,v in A.items()},
 'byCode':sorted(A['releaseCode'].items()),'rows':sorted(proof)},sort_keys=True,separators=(',',':')))
