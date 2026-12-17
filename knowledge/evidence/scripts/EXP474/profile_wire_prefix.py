"""Compare curve profile and wire contact fields against their archive context."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,195,199,203,204,469)]
from arrays import inputs
from naming_time import times
from parameters import keyword
from source_refs import body_width


def declared(name):
    b=name.encode()
    return struct.pack('<HHH',65535,1,len(b))+b


CURVE=declared('moGeneralCurveRef_w')
PROFILE=declared('moCompProfile_c')
WIRE=declared('moWireContact_c')
SYNC=declared('moLoftSynchRef_c')
GROUP=declared('moCompEntGroup_c')
CIRCLE=declared('moCircleRef_w')
VERSION_MARK=struct.pack('<i',-12345)
UNIT=struct.pack('<d',1)
NEG=struct.pack('<d',-1)
DIRECT={4700:56,8000:56,10000:64,15000:72,16000:76,18000:76}


def main(root,maps):
    counts=Counter()
    by=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        ss=f['streams']
        counts['files']+=1
        for stream in ss:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=stream['data'],stream['id']
            if CURVE+PROFILE not in b and WIRE not in b and SYNC not in b:
                continue
            cs=by[code]
            key=next((s for s in ss if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
            keys,_=keyword(key) if key else ({},{})
            ids={idx for idx,_ in keys}
            clocks=times(stream,code,keys)
            for m in re.finditer(re.escape(CURVE+PROFILE),b):
                a,p=m.span()
                cs['profileDeclarations']+=1
                q=p+2+body_width(code)
                if q+100>len(b) or struct.unpack_from('<H',b,p+2)[0]!=2:
                    continue
                idx,stamp=struct.unpack_from('<II',b,q)
                match=idx in ids
                cs['profileIDMatches']+=match
                cs['shiftedProfileIDMatches']+=sum(
                    struct.unpack_from('<I',b,q+shift)[0] in ids for shift in (-2,2))
                times0=clocks.get(idx,set())
                if times0:
                    cs['comparedReferenceTime']+=1
                    cs['sameReferenceTime']+=stamp in times0
                    cs['olderReferenceTime']+=stamp<min(times0)
                mid=q+32
                n=0
                while n<6 and b[mid+4*n:mid+4*n+4]==VERSION_MARK:
                    n+=1
                if n not in (2,3) or b[mid+4*n:mid+4*n+4]!=bytes(4):
                    continue
                save_at=mid+4*n+4
                cs['versionMarker']+=1
                step=DIRECT.get(code)
                u=q+step if step is not None else None
                scaled=u is not None and b[u:u+8]==UNIT
                cs['checkedUnitValue']+=scaled
                cs['shiftedUnitValue']+=sum(b[u+x:u+x+8]==UNIT for x in (-2,2)) if scaled else 0
                variant=b[u+8] if scaled else None
                paired=scaled and b[u+9:u+17]==bytes([255])*8
                cs['pairedSentinels']+=paired
                rows.append([d,code,i,'profile',a,p,q,mid,n,save_at,
                             u if scaled else None,variant,match,bool(times0),
                             stamp in times0,paired,struct.unpack_from('<I',b,save_at)[0]])
            for m in re.finditer(re.escape(WIRE),b):
                a,p=m.span()
                cs['wireDeclarations']+=1
                if p+64>len(b):
                    continue
                v=struct.unpack_from('<3d',b,p)
                a0,a1,a2,form=struct.unpack_from('<IIiI',b,p+24)
                if v!=(0,0,1) or (a0,a1,a2)!=(0,1,-1) or form not in (1,2):
                    continue
                end=p+(40 if form==1 else 62)
                if form==2 and b[p+40:end]!=bytes(14)+NEG:
                    continue
                marker=struct.unpack_from('<H',b,end)[0]
                if marker<0x8000:
                    continue
                cs['wirePrefix']+=1
                cs['wireForm'+str(form)]+=1
                target=('synchronization' if b.startswith(SYNC,end) else
                        'circle' if b.startswith(CIRCLE,end) else 'short')
                if target=='short' and marker==65535:
                    target='otherDeclaration'
                cs['wireNext'+target]+=1
                rows.append([d,code,i,'wire',a,p,end,form,target])
            for m in re.finditer(re.escape(SYNC+GROUP),b):
                a,p=m.span()
                end=p+2+body_width(code)
                if (b[end:end+6]!=struct.pack('<IH',2,1) or
                    not b.startswith(CURVE+PROFILE,end+6)):
                    continue
                cs['literalSynchronizationGroup']+=1
                rows.append([d,code,i,'synchronization',a,p,end,end+6])
    for c in by.values():
        counts.update(c)
    return dict(counts=counts,bySaveCode=by,ranges=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
