"""Compare guarded header layouts on prior native selection refusals and fallbacks."""
import base64
from collections import Counter
from pathlib import Path
import json
import struct
import sys
sys.path.insert(0,str(Path(sys.argv[1])/'EXP191'))
from manager import headers,manager

C=Counter();rows=[]
for line in sys.stdin:
    r=json.loads(line)
    code=r['code']; i=r['prior']['selected']; ff=r['expected']
    get=lambda k:base64.b64decode(r[k]) if r[k] else None
    b=get('hdr');m=get('cmgr');s=get('stamps')
    mgr=manager(m) if m else []
    ids={a[3]:a[4] for a in mgr}
    stamp=struct.unpack_from('<I',s,4)[0] if s and len(s)==12 else None
    alternatives=[]
    for c in (3400,3800,10000,11000,12000,13000,14000,15000):
        if not b:break
        try:
            h,z=headers(b,c)
        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
            continue
        same={a[4]:a[6] for a in h}==ids
        flags=[a[4] for a in h if a[3]==1]
        stamps=[a[4] for a in h if stamp is not None and a[5]==stamp]
        alternatives.append([c,z,len(b),same,flags,stamps])
    strict=[a for a in alternatives if a[3] and a[4]==a[5]==[i] and i is not None]
    shifts={}
    if code==3800:
        assert len(strict)==1 and len(alternatives)==1 and strict[0][0]==3400 and strict[0][1]==len(b)
        assert len(ids)==1 and ids.keys()=={i} and stamp not in (None,0)
        C['exact3800Role']+=1
        for j in (0,2,6,8):
            x=struct.unpack_from('<I',s,j)[0]
            shifts[j]=x==stamp
        C['shiftedStampMatches']+=sum(shifts.values())
    config=r['configuration']
    if code==3800:
        assert config['primary'] in ([[True,True,1]],[[True,True,0]]) and not config['local']
        C['bodies3800']+=config['primary'][0][2]
        C['faces3800']+=config['faces']
        C['checks3800']+=config['checks']
        C['errors3800']+=config['errors']
    key=r['prior']['why']
    C['count']+=1
    C['noHeader']+=b is None
    C['sourceSingleton']+=list(ids)==[i] and i is not None
    C['guardedAlternate']+=bool(strict)
    C['guardedAlternate3800']+=bool(strict) and code==3800
    rows.append([r['h'],r['group'],code,key,i,ff,list(ids),len(b) if b else None,alternatives,config,shifts])
assert C['count']==18 and C['exact3800Role']==10 and C['bodies3800']==9
assert C['faces3800']==251 and C['checks3800']==13989 and C['errors3800']==0
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))

