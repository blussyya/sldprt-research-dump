"""EXP-196. Check which sketch records have unexplained point-use counts."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
for n in (170,183,184,185,187,193):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import arrays, inputs, u16, u32
from flags import gather
from later import extra
from names import candidates, features_tag
from splines import payload

BEND = re.compile(r'(?:Bend-Lines|Lignes de pliage|Сгиб-Линии)[0-9]+')


def bend(b, a, z, name):
    if not BEND.fullmatch(name):
        return False
    # This signature is in the sampled bend children, not a global type test.
    return b[z:z+4]==bytes(4) and b[z:a].count(b'\x65\0\0\0\0\x21\0')==1


def uses(b,z,code,pts,lines,arcs):
    active, flagged = Counter(), Counter()
    for kind,h,word,l,r,centre,end in gather(b,z,code,lines,arcs):
        counts=flagged if word&1 else active
        counts.update((l,r))
        if centre is not None:
            counts[centre]+=1
        if kind=='ellipse' and not word&1:
            active.update(struct.unpack_from('<4H',b,end+2))
    if b[z:z+30]!=bytes(30):
        more=extra(b,z,code)
        if more[0][1]==z+12:
            for h,(_,begin,end,p,t,_) in enumerate(more):
                bound=more[h+1][1] if h+1<len(more) else len(b)
                data=payload(b,end,bound,pts,check_repeated_knots=False)
                if data:
                    (flagged if u32(b,t)&1 else active).update(data[2][1:-1])
    return active,flagged


def main(root,maps,out,original):
    old=json.loads((BASE/'EXP187/counts.json').read_text())
    wanted={(d,i,a):v for d,i,a,v in old['excessUses']} if original else {}
    relation_lists=defaultdict(list)
    relation_file=BASE/'EXP193/ranges.json.gz' if original else None
    if relation_file:
        for d,i,a,start,end,arity,rs in json.loads(gzip.decompress(relation_file.read_bytes())):
            relation_lists[d,i,a].extend(rs)
    groups=defaultdict(Counter)
    residual,duplicates,skipped=[],[],[]
    seen=set()
    codes=Counter()
    for f in inputs(root,maps):
        digest,code=f['sha'],f['version']
        if digest in seen:
            continue
        seen.add(digest)
        codes[code]+=1
        d=digest[:8]
        mask_index=defaultdict(list)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            nodes=list(candidates(b,features_tag(b)))
            for array in arrays(b,code):
                a,z,pts,lines,arcs,_=array
                na,nz,num,name=next((n for n in reversed(nodes) if n[1]<=a),(0,0,0,''))
                attached=bend(b,a,nz,name)
                g=groups['bend' if attached else 'other']
                try:
                    active,flagged=uses(b,z,code,pts,lines,arcs)
                except (AssertionError, struct.error, IndexError):
                    if original:
                        raise
                    skipped.append([digest,i,a,z,len(pts)])
                    continue
                g['arrays']+=1
                g['points']+=len(pts)
                apparent=[u16(b,r[3]+20) for r in pts]
                rel=Counter(h[1] for _,_,_,_,hs in relation_lists[d,i,a] for h in hs)
                differences=[[j,x,active[j]] for j,x in enumerate(apparent) if x!=active[j]]
                if original:
                    assert differences==wanted.pop((d,i,a),[])
                if not differences:
                    continue
                g['arraysWithDifferences']+=1
                g['differentPoints']+=len(differences)
                g['overCountedByActive']+=sum(x<y for _,x,y in differences)
                g['wouldMatchWithFlagged']+=sum(x==y+flagged[j] for j,x,y in differences)
                g['wouldMatchWithRelations']+=sum(x==y+rel[j] for j,x,y in differences)
                g['nonZeroAt38']+=b[z:z+38]!=bytes(38)
                g['notTwoOrFewerActiveIncidences']+=sum(y>2 for _,x,y in differences)
                g['recordedMaximum']=max(g['recordedMaximum'],max(x for _,x,_ in differences))
                m=bytearray(b[a:z])
                for r in pts:
                    p=r[3]+20-a
                    m[p:p+2]=bytes(2)
                key=hashlib.sha256(m).hexdigest()
                row=[digest,i,a,z,na,nz,num,key,[[j,x,y,flagged[j],rel[j]] for j,x,y in differences]]
                residual.append(row)
                mask_index[key].append([i,a,z,apparent])
        for key,rows in mask_index.items():
            if len(rows)>1:
                duplicates.append([digest,key,rows])
    assert not wanted
    data=json.dumps(residual,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    return dict(files=len(seen),codes=codes,groups=groups,skipped=skipped,
                identicalWithCountersMasked=duplicates,
                rangesSHA256=hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    root,maps,dest=map(Path,sys.argv[1:4])
    print(json.dumps(main(root,maps,dest,sys.argv[4]=='original'),indent=2,sort_keys=True))
