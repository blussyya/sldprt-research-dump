"""Read Definition header words and the last independently named environment frame."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,211)]
from arrays import inputs
from definition import ROOT,MGR,BOM,environment,font_table

ERROR=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
SHIFT=(-4,-2,2,4)
IDENTITY=(1.,0.,0.,0.,1.,0.,0.,0.,1.)

def read(b,a,z):
    if a<0 or a+36>z or b[a:a+3]!=bytes(3) or b[a+3] not in (0,1):
        return None
    flag=b[a+3]
    p=a+4
    end=p+72*flag+32
    if end>z:
        return None
    R=struct.unpack_from('<9d',b,p) if flag else IDENTITY
    e=max(abs(sum(R[3*i+k]*R[3*j+k] for k in range(3))-(i==j))for i in range(3)for j in range(3))
    t=struct.unpack_from('<4d',b,end-32)
    if e>1e-12 or abs(t[-1]-1)>1e-12 or not all(map(math.isfinite,(*R,*t))):
        return None
    return flag,end,e

def main(fixtures,maps,source,out):
    net=str(source)=='-'
    originals=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    requested=defaultdict(list)
    if not net:
        for h,i,a,z in json.load(source.open()):
            requested[h,i].append((a,z))
    C=Counter();F=defaultdict(Counter);W=defaultdict(Counter);seen=set()
    head=[]; env=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if h in seen or (net and h in originals):
            continue
        seen.add(h)
        S={s['type']:s for s in f['streams']}
        doc=S.get('Definition')
        if not doc:
            continue
        b,i=doc['data'],doc['id']
        parts=requested.pop((h,i),[])
        if b.startswith(ROOT,0):
            C['rootAtZero']+=1
            continue
        choices=[off for off in (16,20) if b.startswith(ROOT,off)]
        if len(choices)!=1 or b.count(ROOT)!=1:
            C['invalidRoot']+=1
            continue
        start=choices[0]
        d0=read(b,start+16,len(b))
        if d0 is None:
            C['invalidRootTransform']+=1
            continue
        _,root_end,_=d0
        old=start==16
        C['revisedOldRootOffset']+=old and c in (3800,4100)
        w0,w4,w8,flag=struct.unpack_from('<4I',b)
        trailing=None if old else struct.unpack_from('<I',b,16)[0]
        if flag not in (0,1) or trailing not in (None,1):
            C['unexpectedHeaderWords']+=1
            continue
        bucket=max(0,(w0-7).bit_length()-1)
        any_display=any(s['type'].startswith('DisplayLists') and s['n']>0 for s in f['streams'])
        C['head']+=1
        C['bucket']+=bucket==w4
        F[c]['head']+=1
        F[c]['bucket']+=bucket==w4
        W[flag]['file']+=1
        W[flag]['hasAnyDisplayStream']+=any_display
        head.append([h,i,c,start,[w0,w4,w8,flag,trailing],bucket==w4,any_display])
        if net:
            try:
                p,n,_=font_table(b,b.index(MGR),c,[])
                end=b.index(BOM,p)
                if not n:continue
                records=[]
                _,_=environment(b,S.get('Header2',{}).get('data'),c,p,n,end,records)
                names=[(a,z) for a,z,label in records if label=='environmentName']
                if not names:continue
                parts.append((names[-1][1],end))
            except ERROR:
                C['unreadableEnvironment']+=1
                continue
        for a,z in parts:
            C['boundedEnvironment']+=1
            f0=read(b,a+13,z)
            if not f0:
                continue
            flag0,end,ortho=f0
            P=b[a+13:end]
            root=b[start+16:root_end]
            same=P==root
            earlier=not same and b.find(P,root_end,a)>=0
            config_copy=not same and any(s['type']=='Config-N' and P in s['data']for s in f['streams'])
            shift=sum(bool(read(b,a+13+off,z) and b[a+13+off:end+off]==root) for off in SHIFT)
            C['alternateSeenEarlier']+=earlier
            C['alternateConfigCopy']+=config_copy
            C['typedEnvironmentFrame']+=1
            C['sameRootFrameBits']+=same
            C['shiftedRootFrameBits']+=shift
            C['storedRotation']+=flag0
            env.append(dict(file=h,stream=i,code=c,at=a,end=z,flag=flag0,startTransform=a+13,
                            endTransform=end,rotationError=ortho,sameRootBits=same,earlierCopy=earlier,
                            configCopy=config_copy,shiftedRootBits=shift))
    assert not requested
    out.write_text(json.dumps(dict(counts=C,headByCode=F,headDisplayControls=W,heading=sorted(head),
        environments=sorted(env,key=lambda r:(r['file'],r['stream'],r['at']))),sort_keys=True,separators=(',',':'))+'\n')
    print(C)
    print(W)

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
