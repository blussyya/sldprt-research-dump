"""Read sketch fields between a checked relation and its plane reference."""
from bisect import bisect_left
from collections import Counter,defaultdict
import gzip
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path[:0]=[str(DUMP/f'EXP{n}') for n in (183,192,193,225,203)]
from arrays import arrays,inputs,u16,u32
from feature_nodes import candidates,features_tag,xml
from placements import REF,close,planes,pose
from relations import relation
from virtual import recover

EMPTY=bytes.fromhex('fffeff00')
SETTINGS=bytes.fromhex('ffff000080bfffffffff01000000ffffffff')
EARLY={4700:(96,26,10),6000:(100,26,10),7000:(102,26,10),8000:(102,26,26),
       9000:(106,30,26),10000:(106,30,28),11000:(106,30,28),12000:(106,30,28),
       **{c:(106,30,30) for c in range(13000,19000,1000)},19000:(108,32,30)}
BAD=(AssertionError,IndexError,KeyError,ValueError,UnicodeError,struct.error)
SHIFTS=(-4,-2,2,4)

def load(p):
    if p.suffix=='.gz':
        with gzip.open(p,'rt') as s:
            return json.load(s)
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def short(w):
    return 0x8000<=w<65535

def segment_ids(b,sketch):
    _,_,points,lines,arcs,_=sketch
    ids=tuple(tuple((u32(b,r[1]+6) if i==0 else u32(b,r[1]+4)) for r in rows)
              for i,rows in enumerate([points,lines,arcs]))
    return ids

def read_gap(b,a,c):
    width,v,tail_width=EARLY[c]
    p=a+width
    if a<0 or p+150>len(b) or any(b[a:a+14]) or not short(u16(b,a+14)) or u16(b,a+16):
        return None
    if b[p:p+4]!=EMPTY or b[p+4:p+22]!=SETTINGS or any(b[p+22:p+46]):
        return None
    if u32(b,p+46)!=1 or any(b[p+50:p+82]):
        return None
    common=u16(b,a+14); put=p+82; n=u16(b,put)
    if n not in (0,common):
        return None
    adds=2 if n else 0
    if adds and u16(b,put+2):
        return None
    x=put+2+adds
    chains=x+tail_width
    if any(b[x:chains]) or u32(b,chains) or u32(b,chains+4):
        return None
    flag=chains+12
    if u32(b,chains+8)!=3 or b[flag]!=1 or any(b[flag+1:flag+11]):
        return None
    if u32(b,flag+11)!=100000 or u16(b,flag+15) or u16(b,flag+17):
        return None
    z=flag+19
    words=struct.unpack_from('<4I',b,a+v+4)
    return dict(tag=common,empty=p,region=put,regionWidth=2+adds,chains=chains,planeFlag=flag,
                boundary=z,fieldStart=a+v,words=words)

def typed_plane(b,a,c,lw,expect=None):
    if b.startswith(REF,a):
        t=a+len(REF)
    elif short(u16(b,a)):
        t=a+2
    else:
        return None
    if not short(u16(b,t)) or (expect is not None and t+2!=expect):
        return None
    try: _,pid,_,kind,_,R,v,_,end,last=pose(b,t+2,c)
    except BAD: return None
    pp=lw.get(pid)
    if pp is None or not close(R,pp[2]) or not close(v,pp[3]):
        return None
    return (pid,R,v)

def safe_arrays(b,c):
    try: base=list(arrays(b,c))
    except BAD: return []
    try: recovered,_=recover(b,c,base)
    except BAD: recovered=[]
    return sorted(base+[r[0] for r in recovered])

def origin_relation(b,sketch,code):
    a,z,*_=sketch
    if b[z:z+38]!=bytes(38) or u16(b,z+38)!=1:
        return None
    try: stop,k,_,hs=relation(b,z+40,code,1)
    except BAD: return None
    return stop if k==17 and hs[0][1]==0 else None

def main(root,maps,index,out,mode):
    originals={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')}
    original=mode=='original'
    selected=defaultdict(list)
    if original:
        for h,c,i,k,a,z,l,r,_ in load(index)['rows']:
            if (k,l,r)==('Config-N-ResolvedFeatures','relations.group','refPlanePose.refTag'):
                selected[h,i].append((a,z))
    names={(h,i,a):q for h,i,a,p,q,*_ in load(DUMP/'EXP225'/'ranges.json.gz')}
    rel={(h,i,z):(sketch,a,arity,rows) for h,i,sketch,a,z,arity,rows in load(DUMP/'EXP193'/'ranges.json.gz')}
    original_shapes={(h,i,p) for h,i,_,_,_,_,_,p,*_ in load(DUMP/'EXP256'/'ranges.json.gz')}
    files={h for h,_ in selected}
    counts=Counter(); codes=defaultdict(Counter); output=[]; misses=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if c not in EARLY or (original and h not in files) or (not original and h[:8] in originals):
            continue
        light={}
        ss={s['type']:s for s in f['streams']}
        kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        checked={(int(w.get('id')),w.get('Name')):w.tag for w in xml(kw) if w.get('id') and w.get('Name')}
        for s in f['streams']:
            if s['type']=='Config-N-LWDATA':
                try: light[s['name'].split('-')[1]]=planes(s,c)
                except BAD: continue
        for s in f['streams']:
            i,b=s['id'],s['data']
            if s['type']!='Config-N-ResolvedFeatures' or (original and (h,i) not in selected):
                continue
            lw=light.get(s['name'].split('-')[1],{})
            all_sketches=safe_arrays(b,c)
            sk={r[0]:r for r in all_sketches}
            idx=[]
            try: idx=sorted((a,j,checked[j,n]) for a,_,j,n in candidates(b,features_tag(b)) if (j,n) in checked)
            except BAD: pass
            node_starts=[r[0] for r in idx]
            check=[]
            if original:
                for a,z in selected.pop((h,i),()):
                    w=rel.get((h[:8],i,a))
                    if w is None:
                        raise ValueError('missing preceding relation evidence')
                    j,a0,arity,rs=w
                    assert arity==1 and len(rs)==1 and rs[0][2]==17 and rs[0][-1][0][1]==0
                    check.append((a,z,sk.get(j),names[h,i,z]))
            else:
                for q in all_sketches:
                    if (a:=origin_relation(b,q,c)) is not None:
                        check.append((a,None,q,None))
            for a,z,A,q in check:
                counts['relationBounds']+=1
                p=read_gap(b,a,c)
                if p is None:
                    counts['layoutMiss']+=1
                    misses.append((h[:8],i,c,a,'layout'))
                    continue
                z0=p['boundary']
                if z is not None and z!=z0:
                    counts['wrongEnd']+=1
                    misses.append((h[:8],i,c,a,'end'))
                    continue
                match=typed_plane(b,z0,c,lw,q)
                if match is None:
                    counts['planeMiss']+=1
                    misses.append((h[:8],i,c,a,'plane'))
                    continue
                pids=segment_ids(b,A) if A else None
                n=bisect_left(node_starts,a)-1
                slot=idx[n] if n>=0 and (not A or idx[n][0]<A[0]) else None
                control=sum(typed_plane(b,w['boundary'],c,lw) is not None for d in SHIFTS if (w:=read_gap(b,a+d,c)))
                point_match=pids is not None and p['words'][1]==max(pids[0],default=0)+1
                with_earlier_owner=(h,i,z0) in original_shapes
                for C in (counts,codes[c]):
                    C['matched']+=1
                    C['regionTagIncluded']+=p['regionWidth']==4
                    C['shiftedMatches']+=control
                    C['pointRelationFromSinglePointSketch']+=bool(pids is not None and tuple(map(len,pids))==(1,0,0))
                    C['idCounterSlotsComparable']+=pids is not None
                    C['counter1EqualsMaxPointPlus1']+=point_match
                    C['counter0EqualsMaxPointPlus1']+=pids is not None and p['words'][0]==max(pids[0],default=0)+1
                    C['counter2EqualsMaxLinePlus1']+=pids is not None and p['words'][2]==max(pids[1],default=0)+1
                    C['counter3EqualsMaxArcPlus1']+=pids is not None and p['words'][3]==max(pids[2],default=0)+1
                    C['exactOriginPlacementInPriorProof']+=bool(with_earlier_owner)
                output.append(dict(file=h[:8],stream=i,code=c,a=a,z=z0,geomOwner=slot[1] if slot else None,
                                   pointCount=len(pids[0]) if pids is not None else None,plane=match[0],
                                   pointCounterMatch=point_match,**p))
    assert not selected,len(selected)
    output.sort(key=lambda r:(r['file'],r['stream'],r['a']))
    out.write_text(json.dumps(dict(counts=counts,byCode=codes,rows=output,missed=sorted(misses)),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
