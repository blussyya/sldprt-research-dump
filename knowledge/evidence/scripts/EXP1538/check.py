"""Match SWIFT bytes to the bounded configuration manager appearance tail."""
import base64
from collections import Counter
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP191'))
from manager import headers, manager, string

u=lambda b,p:struct.unpack_from('<I',b,p)[0]
def literal_or_short(b,p):
    if b[p:p+2]==b'\xff\xff':
        n=struct.unpack_from('<H',b,p+4)[0]
        return p+6+n
    assert b[p+1]&128
    return p+2

def history(b):
    assert b[6:24]==b'moVersionHistory_c'
    p=literal_or_short(b,0)
    n=u(b,p)
    assert 0<n<1000
    p+=4
    rows=[]
    for _ in range(n):
        t=u(b,p+6)
        p+=10
        if b[p]==255:
            assert b[p:p+3]==b'\xff\xfe\xff'
            p+=4+2*b[p+3]
        else:
            p+=1+b[p]
        v=u(b,p)
        p=literal_or_short(b,p+4)
        k=u(b,p)
        assert k<100
        words=[u(b,p+4+4*j) for j in range(k)]
        p+=4+4*k
        rows.append((v,t,words))
    return rows


Q={q['h']:(k,q) for k,f in zip(('original','net'),sys.argv[2:]) for q in json.load(open(f))['rows']}
src={(r['file'],r['config']):r for r in json.load(lzma.open(S/'EXP1113/checked-build-pairs.json.xz'))['rows']}
C={k:Counter() for k in ('original','net')}
rows=[]
for line in sys.stdin:
    h,c,rr=json.loads(line)
    if h not in Q:continue
    k,q=Q.pop(h)
    n=C[k]
    if not q['folder']:
        n['untypedFolder']+=1
        continue
    d={name.split('/')[-1]:(i,base64.b64decode(v)) for i,name,v in rr}
    _,b=next((i,base64.b64decode(v)) for i,name,v in rr if i==q['s'] and name.startswith('SWIFT/'))
    assert hashlib.sha256(b).hexdigest()==q['digest']
    i,m=d['CMgr']
    assert hashlib.sha256(m).hexdigest()==q['managerDigest']
    a=q['folder'][-1]+32
    s=src[h,q['config']]
    p=s['at']
    config=[r for r in manager(m) if r[0]<p][-1]
    hh,=[r for r in headers(d['CMgrHdr2'][1],c)[0] if r[4]==q['config']]
    assert s['stream']==i and config[3]==q['config'] and config[4]==hh[6]
    assert [u(m,p+25),u(m,p+37)]==s['stored']
    assert m[p:p+20]==b[a:a+20]==bytes.fromhex('0000000000000000650000000000000000000000')
    n['scoped']+=1
    length=next((j for j in range(101) if b[a+j]!=m[p+j]),101)
    n['prefix25']+=length>=25
    n['prefix93']+=length>=93
    n['noClockBits']+=b[a+93:a+101]!=m[p+93:p+101]
    x,_=string(b,a+43)
    y,_=string(m,p+43)
    n['emptyCString']+=b[a+43:x]==m[p+43:y]==b'\xff\xfe\xff\0'
    n['clockBounds']+=x+46==a+93 and y+46==p+93
    z=x+46
    hi,lo=struct.unpack_from('<II',b,z)
    sec=(hi*2**32+lo)/10_000_000-11644473600
    assert b[z-4:z]==m[y+42:y+46]==b'\xff'*4
    assert b[z+8:z+10]==m[y+54:y+56]==b'\x02\0'
    n['sameClockPrefix18']+=b[x:x+18]==m[y:y+18]
    assert b[x:x+18] in (bytes.fromhex('00ffff000001ffffffffffffffff000080bf'), bytes.fromhex('00ffff000003ffffffffffffffff000080bf'))
    n['swiftFiletimeInRange']+=946684800<=sec<=2000000000
    H=history(d['History'][1])
    clock_sec=(hi*2**32+lo)//10_000_000-11644473600
    n['swiftClockExactHistorySecond']+=any(t==clock_sec for v,t,w in H)
    n['swiftClockExactLastHistorySecond']+=clock_sec==H[-1][1]
    for shift in (-4,-2,2,4):
        sh,sl=struct.unpack_from('<II',b,z+shift)
        n['shiftedPlausibleFiletime']+=946684800<=(sh*2**32+sl)/10_000_000-11644473600<=2000000000
    n['swappedPlausibleFiletime']+=946684800<=(lo*2**32+hi)/10_000_000-11644473600<=2000000000
    if length>=93:
        n['sameFiletimeAmongCopiedPrefix']+=b[z:z+8]==m[y+46:y+54]
    shifted=[]
    for delta in (-4,-2,2,4):
        v=b[a+delta:a+delta+25]==m[p:p+25]
        w=b[a:a+25]==m[p+delta:p+delta+25]
        shifted.append([delta,v,w])
        n['shiftedPrefix25']+=v+w
    sibling=[r for (f,j),r in src.items() if f==h and j!=q['config']]
    sib=[r['config'] for r in sibling if b[a:a+93]==m[r['at']:r['at']+93]]
    n['siblingComparisons']+=len(sibling)
    n['siblingPrefix93']+=len(sib)
    rows.append([k,h,q['s'],c,a,i,p,length,z,shifted,sib])
assert not Q
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
