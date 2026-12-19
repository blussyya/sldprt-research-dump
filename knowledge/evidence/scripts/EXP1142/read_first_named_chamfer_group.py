"""Read the first counted chamfer edge list without native geometry."""
import json
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

ER=b'\xff\xff\x01\x00\x0b\x00moEdgeRef_c'
MARK=re.compile(re.escape(bytes.fromhex('7dc39425ad49b254')*2))


def main(root,maps,scopes):
    W={r['file']:r for r in json.loads(scopes.read_text())}
    O=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if h not in W:
            continue
        r=W.pop(h)
        s=next(q for q in f['streams']if q['id']==r['stream'])
        b=s['data'];a=r['at'][0];z=min(r['dimOffsets'])
        K=next(q for q in f['streams']if q['type']in ('KeyWords','KeyWords__ZLB'))
        names={(int(e.get('id')),e.get('Name'))for e in xml(K)if e.get('id') and e.get('Name')}
        prior={j for p,_,j,n in candidates(b,features_tag(b))if p<a and (j,n)in names}
        S=[m.start()-22 for m in MARK.finditer(b,a,z)if m.start()-22>a+2]
        if not S:
            continue
        first=S[0]
        literal=b[first+2-len(ER):first+2]==ER
        if literal:
            first=first+2-len(ER)
        count=struct.unpack_from('<H',b,first-2)[0]
        if not 1<=count<=len(S):
            continue
        rows=[]
        config=set()
        for j in range(count):
            p=S[j];stop=min(p+124,S[j+1]if j+1<len(S)else z)
            tag=struct.unpack_from('<H',b,p)[0]
            if (j or not literal)and not 0x8000<=tag<0xffff:
                rows=[];break
            names=[]
            for v in range(p+40,stop):
                t,ctx,fr,doc,owner,stamp,key=struct.unpack_from('<4H3I',b,v)
                if ctx!=0 or not(0x8000<=t<0xffff and 0x8000<=fr<0xffff and 0<doc<20000):
                    continue
                if owner not in prior or stamp==0 or not key<200000:
                    continue
                names.append([v,owner,stamp,key])
                config.add((fr,doc))
            if len(names)!=4 or names[0][0]!=p+40 or any(y[0]-x[0]not in (20,24)for x,y in zip(names,names[1:])):
                rows=[];break
            rows.append(dict(at=p,roleNames=names))
        if len(rows)==count and len(config)==1:
            O.append(dict(file=h,stream=s['id'],code=code,owner=r['owner'],countAt=first-2,
                          count=count,moreSentinels=len(S)-count,firstLiteral=literal,
                          frAndDoc=list(config)[0],rows=rows))
    assert not W
    print(json.dumps(sorted(O,key=lambda r:(r['file'],r['stream'])),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
