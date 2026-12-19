from bisect import bisect_left
from collections import Counter,defaultdict
import gzip,json,lzma
from pathlib import Path
import re

import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,195,203,330,336,458)]
from arrays import inputs
from feature_nodes import features_tag,candidates,xml
from named_scalars import generic
from post_favourite_settings import FIXED,literal_class

import struct
L=re.compile(rb'\xff\xff\x01\x00(.{2})([A-Za-z_][A-Za-z_0-9]{3,64}_c)',re.S)


def main(root,maps,proof):
    scopes=defaultdict(list)
    starts=defaultdict(list)
    for r in json.loads(lzma.decompress(proof.read_bytes())):
        scopes[r[0],r[1]].append(r[3])
    for n in (271,304,333):
        for r in json.loads(gzip.decompress((S/f'EXP{n}'/'ranges.json.gz').read_bytes())):
            starts[r[0][:8],r[1]].append((r[3],'knownDisplayDimension'))
    C=Counter();D=defaultdict(Counter);R=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if c not in FIXED:continue
        kw=next((s for s in f['streams'] if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if kw is None:continue
        owners={(int(x.get('id')),x.get('Name')) for x in xml(kw) if x.get('id')and x.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            W=scopes.pop((h,i),[])
            if not W:continue
            index=list(starts[h,i])
            for m in L.finditer(b):
                if struct.unpack('<H',m[1])[0]==len(m[2]):
                    index.append((m.start(),m[2].decode()))
            try:
                t=features_tag(b)
                index.extend((j,'indexedFeatureName') for j,_,id,n in candidates(b,t) if (id,n) in owners)
                index.extend((a,'namedParameter') for a,z,p,n,k in generic(b,t,c))
            except (AssertionError,ValueError,TypeError,struct.error,IndexError):pass
            index.sort()
            for a in W:
                minimum=374 if c>=11000 else 330 if c>=9000 else 314
                low=bisect_left(index,(a+minimum,''))
                C['bodies']+=1
                if low==len(index):continue
                z,kind=index[low]
                if z>a+1300:continue
                D[kind][z-a]+=1
                if z!=a+FIXED[c]:continue
                if literal_class(b,a+310,z):
                    C['literalInsideTail']+=1
                    continue
                C['matchesFixed']+=1
                C['matchesFixed:'+kind]+=1
                R.append((f['sha'],i,c,a,z,kind))
    print(json.dumps(dict(counts=C,byLeader={k:v.most_common(30)for k,v in D.items()},scopes=R),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
