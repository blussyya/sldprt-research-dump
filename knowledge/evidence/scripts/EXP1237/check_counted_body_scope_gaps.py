"""Check the body-kind arrays immediately before a topology reference."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,567)]
from arrays import inputs
from feature_nodes import candidates as feature_nodes, features_tag, xml
from standalone_topology_prefixes import prefix


def candidates(b,a,z):
    def w(p): return struct.unpack_from('<I',b,p)[0]
    def h(p): return struct.unpack_from('<H',b,p)[0]
    if z+40>len(b) or not prefix(b,z+2):
        return
    for t in range(max(a+8,z-52),z-11):
        if b[t:t+8]!=bytes.fromhex('0100000001000100'):
            continue
        if not (0x8000<=h(t+8)<0xffff and h(t+10)==2 and t+12==z):
            if h(t+8)!=0xffff or h(t+10)!=1:
                continue
            n=h(t+12)
            if t+16+n!=z or b[t+14:z-2] not in (b'moPerBodyChooserData_c',b'moPerBodyChooserDataWithFileName_c') or h(z-2)!=2:
                continue
        for offset in (14,18,20,24,26,30):
            k=a+offset
            if k+20>t or (t-k-16)%4:
                continue
            n=w(k)
            if not 1<=n<=2000 or 16+4*n!=t-k:
                continue
            u=tuple(w(k+4+4*j) for j in range(n))
            if len(set(u))!=n or not all(101<=v<=255 for v in u):
                continue
            e=k+4+4*n
            if b[e+4:t]!=b'\0'*8:
                continue
            yield (k,e,t,n,w(e),u)


def main(root,maps,gap_path,out):
    gaps=defaultdict(list)
    for h,c,i,kind,a,z,x,y,_ in json.loads(gap_path.read_text())['rows']:
        if kind=='Config-N-ResolvedFeatures' and x in ('copiedNamingLink.savedSecond','checkedCopiedName.nativeWord7') and y in ('topologyReference.shortTag','topologyComponent.innerTag'):
            gaps[h,i].append((a,z,x,y))
    tally=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        streams={s['type']:s for s in f['streams']}
        keys=streams.get('KeyWords') or streams.get('KeyWords__ZLB')
        labels={(int(q.get('id')),q.get('Name')) for q in xml(keys) if q.get('id') and q.get('Name')}
        ids={i for i,_ in labels}
        for s in f['streams']:
            i,b=s['id'],s['data']
            selected=gaps.pop((f['sha'],i),[])
            if not selected:
                continue
            nodes=[(a,k) for a,_,k,n in feature_nodes(b,features_tag(b)) if (k,n) in labels]
            starts=[a for a,_ in nodes]
            for a,z,x,y in selected:
                c=tally[x+' / '+y]
                c['rows']+=1;c['bytes']+=z-a
                q=list(candidates(b,a,z))
                if len(q)!=1:
                    c['ambiguous']+=len(q)>1
                    continue
                k,e,t,n,owner,values=q[0]
                preceding=struct.unpack_from('<I',b,a-8)[0] if x=='copiedNamingLink.savedSecond' else None
                c['arrays']+=1;c['arrayWords']+=n;c['boundedBytes']+=z-k
                c['ownerMatchesPrecedingName']+=owner==preceding
                c['arrayAt'+str(k-a)]+=1;c['chooserAt'+str(z-t)]+=1
                current=bisect_right(starts,a)-1
                enclosing=nodes[current][1] if current>=0 else None
                c['indexedFeature']+=owner in ids
                c['enclosingFeature']+=owner==enclosing
                c['memberKeywordCollisions']+=sum(x in ids for x in values)
                c['allMembersInKeywords']+=all(x in ids for x in values)
                shifts=[]
                for d in (-4,-2,2,4):
                    pos=k+d
                    n0=struct.unpack_from('<I',b,pos)[0]
                    if n0 and pos+4+4*n0==e:
                        shifts.append(d)
                c['shiftedCount']+=bool(shifts)
                rows.append(dict(file=f['sha'],code=f['version'],stream=i,at=a,end=z,countAt=k,last=e,chooser=t,
                                 n=n,owner=owner,previousAgrees=owner==preceding,memberValues=values,
                                 indexedFeature=owner in ids,enclosingFeature=enclosing,shifts=shifts))
    assert not gaps
    rows.sort(key=lambda r:(r['file'],r['stream'],r['at']))
    out.write_text(json.dumps(dict(counts=tally,rows=rows),separators=(',',':'))+'\n')
    print(*tally.items(),sep='\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
