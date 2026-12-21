import base64

import hashlib
import json
from pathlib import Path
import re
import struct
import sys

S = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(S / 'EXP221'))
from config_headers import declare, embedded, read
from manager import headers, manager, string

ERROR = (AssertionError, IndexError, ValueError, struct.error, TypeError)
WIDTH = (-4, -2, 2, 4)

def safe(f, *a, **kw):
    try:
        return f(*a, **kw)
    except ERROR:
        return None

def digest(b):
    return hashlib.sha256(b).hexdigest()

def header_logs(b,c):
    return [tuple((w,n,tuple(tuple(t[1:]) for t in s))) for w,n,s in read(b,c)[2]]

def shifted(b,a,v):
    return [d for d in WIDTH if 0 <= a+d <= len(b)-4 and struct.unpack_from('<I',b,a+d)[0] == v]

def property_set(b):
    assert len(b) >= 68 and b[:4] == bytes.fromhex('feff0000')
    count, = struct.unpack_from('<I', b, 24)
    assert count == 2
    tail = 28 + 20*count
    response = []
    for j in range(count):
        entry = 28 + 20*j
        a, = struct.unpack_from('<I', b, entry+16)
        assert a == tail and a%4 == 0
        size,n = struct.unpack_from('<II', b, a)
        tail = a+size
        assert tail <= len(b) and n == 2
        pairs = list(struct.iter_unpack('<II', b[a+8:a+8+8*n]))
        assert [i for i,_ in pairs] == [1,0]
        first,last = [x for _,x in pairs]
        assert first == 8+8*n and last == first+8 and last+16 == size
        assert struct.unpack_from('<I',b,a+first)[0] == 2
        assert struct.unpack_from('<I',b,a+last)[0] == 1
        response.append([a,tail,pairs])
    assert tail == len(b)
    return response

out=[]
for line in sys.stdin:
    h,g,c,sel,roles,D=json.loads(line)
    D={k:base64.b64decode(v,validate=True) for k,v in D}
    cm=safe(manager,D.get('cmgr',b''))
    hh=safe(headers,D.get('cmgrhdr2',b''),3400)
    ms=D.get('modelstamps',b'')
    assert len(ms)==12
    stamps=struct.unpack('<III',ms)
    assert cm is not None and hh is not None and hh[1]==len(D['cmgrhdr2'])
    H={v[4]:v for v in hh[0]}
    assert len(H)==len(hh[0]) and {(v[3],v[4]) for v in cm}=={(v[4],v[6]) for v in H.values()}
    global_logs=safe(header_logs,D['header2'],c)
    rows=[]
    for key,role in sorted(roles.items(),key=lambda p:int(p[0])):
        i=int(key)
        row=H.get(i)
        r={'id':i,'roles':sorted(role),'headerRow':row is not None}
        if row:
            a=string(D['cmgrhdr2'],row[0]+4)[0]+4
            r.update(flag=row[3],stampAt=a,headerStampMatchesModelWords=[j for j,x in enumerate(stamps) if row[5]==x])
        b=D.get(f'config-{i}')
        if b is not None:
            decl=declare('moHeader_c')
            at=[m.start() for m in re.finditer(re.escape(decl),b[:70])]
            r.update(bytes=len(b),sha256=digest(b),literalAt=at)
            if len(at)==1:
                e=safe(embedded,b,at[0])
                if e is not None:
                    p,_,logs,_,_=e
                    terms=[t[-2] for _,_,L in logs for t in L]
                    r.update(end=p,logs=len(logs),equalsGlobal=bool(logs) and logs==global_logs,
                             stampInLogRows=[j for j,x in enumerate(stamps) if x in terms],
                             shiftedHeader=[d for d in WIDTH if safe(embedded,b,at[0]+d) is not None],
                             unshiftedClassTable=safe(embedded,b,at[0],shift=0) is not None)
                    if p+8 <= len(b):
                        r['postLogWordMatches']=[[j for j,x in enumerate(stamps) if x==y] for y in struct.unpack_from('<II',b,p)]
        props=D.get(f'config-{i}-properties')
        if props is not None:
            r['property']={'bytes':len(props),'sha256':digest(props),'sections':safe(property_set,props)}
            if r['property']['sections']:
                r['property']['shiftedAccepted']=[d for d in WIDTH if safe(property_set,(props+bytes(d))[d:] if d>0 else bytes(-d)+props[:d]) is not None]
        rows.append(r)
    out.append(dict(h=h,g=g,c=c,selected=sel,sourceHashes={k:digest(D[k]) for k in ('cmgr','cmgrhdr2','header2','modelstamps')},headerRows=len(H),
                    flags=[v[4] for v in H.values() if v[3]==1],headerStampMatchesMiddle=[i for i,v in H.items() if v[5]==stamps[1]],
                    modelStampShift=shifted(ms,4,stamps[1]),globalLogs=len(global_logs) if global_logs is not None else None,rows=rows))
assert len(out)==21
print(json.dumps(sorted(out,key=lambda r:r['h']),separators=(',',':'),sort_keys=True))
