"""Read two counted local lists before the old revolve axis wrapper."""
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

PREFIX=re.compile(re.escape(bytes(20)+b'\x01\x00'))
U16=struct.Struct('<H')
U32=struct.Struct('<I')
F64=struct.Struct('<4d')

def examine(b,a,counts):
    h=lambda p:U16.unpack_from(b,a+p)[0]
    u=lambda p:U32.unpack_from(b,a+p)[0]
    if a+286>len(b) or not PREFIX.match(b,a):
        return None
    if not (0x8000<=h(22)<0xffff and h(22)==h(222) and u(24)==u(224)==1 and 0x8000<=h(92)<0xffff):
        return None
    if not (0x8000<=h(96)<0xffff and h(96)==h(150) and u(98)==u(152)==1):
        return None
    if (u(106),u(160))!=(3,10) or h(134)!=0 or h(188)!=0:
        return None
    v=F64.unpack_from(b,a+28)
    if not all(map(math.isfinite,v)) or not (0<v[0]<1 and math.hypot(*v[1:])<10):
        return None
    same=b[a+28:a+60]==b[a+228:a+260]
    if not same:
        counts['tupleMismatch']+=1
        return None
    nearby=tuple(b[a+28:a+60]==b[a+228+d:a+260+d] for d in (-4,-2,2,4))
    base=h(74)
    relative=tuple(v0-base for v0 in (*struct.unpack_from('<2H',b,a+136),*struct.unpack_from('<9H',b,a+190)))
    copies=b[a+118:a+126]==b[a+126:a+134]==b[a+172:a+180]==b[a+180:a+188]
    return dict(tupleShifts=list(nearby),baseCopies=base==h(82)==h(274),
                localIndexSteps=list(relative),sameFourWords=copies),v


def run(fixtures,maps,scope,report,private=None):
    targets=defaultdict(list)
    if str(scope)!='-':
        for h,i,a,z in json.load(scope.open()):
            targets[h,i].append((a,z))
    stats=Counter()
    out=[]
    raw=[]
    for f in inputs(fixtures,maps):
        h,code=f['sha'],f['version']
        if code!=9000:
            continue
        if str(scope)=='-' and h.startswith('118a3cb0'):
            continue
        stats['code9000Files']+=1
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            i,b=s['id'],s['data']
            expected=targets.pop((h,i),[])
            if str(scope)!='-' and not expected:
                continue
            stats['streams']+=1
            tests=expected or ((m.start(),-1) for m in PREFIX.finditer(b) if m.end()+264<len(b))
            for a,z in tests:
                stats['prefixCandidate']+=1
                result=examine(b,a,stats)
                if result is None:continue
                r,v=result
                out.append(dict(file=h,stream=i,code=code,at=a,end=z,**r))
                raw.append([h,i,a,z,U32.unpack_from(b,a-8)[0],v[0],v[1:]])
                stats['record']+=1
                stats['baseCopies']+=r['baseCopies']
                stats['sameFourWords']+=r['sameFourWords']
                stats['fullIndexStep']+=r['localIndexSteps']==[25,27,*range(30,47,2)]
                stats['shifted']+=sum(r['tupleShifts'])
                if z!=-1:
                    stats['span'+str(z-a)]+=1
    assert not targets
    report.write_text(json.dumps(dict(counts=stats,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['at']))),sort_keys=True,separators=(',',':'))+'\n')
    if private is not None:
        private.write_text(json.dumps(sorted(raw),separators=(',',':'))+'\n')
    print(stats)
if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
