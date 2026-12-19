"""Find annotation-tail copies of mass cores verified against same-config native bodies."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys

from check_annotation_mark_tail import SHIFTS, A, inputs, read_primary

FIELDS=('massCentroidX','massCentroidY','massCentroidZ','volume','surfaceArea','massNormalization',
        'inertiaXX','inertiaYY','inertiaZZ','inertiaXY','inertiaXZ','inertiaYZ')
BAR={'centroidResidual':1e-9,'volumeRelative':1e-9,'areaRelative':1e-9,'inertiaResidual':1e-8}


def main(root,maps,native,out):
    src=json.loads(lzma.decompress(native.read_bytes()))
    proof={(x['file'],x['config']):x['at'] for x in src
           if all(isinstance(x.get(k),(int,float)) and 0<=x[k]<=v for k,v in BAR.items())}
    found=[]
    no_copy=[]
    seen=set()
    ct=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        cm=next((s for s in f['streams'] if s['type']=='CMgr'),None)
        if cm is None:
            continue
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            cfg=int(s['name'].split('/')[-1].split('-')[1])
            x=proof.get((h,cfg))
            if x is None:
                continue
            b=s['data']
            key=read_primary(b,b.find(A),c)
            if key is None or x+248>len(cm['data']):
                continue
            a=key[2]
            pattern=cm['data'][x:x+248]
            first=b.find(pattern[:96],a)
            hits=[]
            p=first
            while p>=0:
                hits.append(p)
                p=b.find(pattern[:96],p+1)
            ct['nativeCandidates']+=1
            ct['noPrefixCopy']+=not hits
            ct['multiplePrefixCopies']+=len(hits)>1
            if len(hits)!=1:
                no_copy.append([h,c,s['id'],cfg,x,len(hits)])
                continue
            ct['unique96ByteCopy']+=1
            p=hits[0]
            n=96
            while n<248 and b[p+n:p+n+1]==pattern[n:n+1]:
                n+=1
            ct['full248ByteCopy']+=n==248
            tests={str(d):b[p+d:p+d+96]==pattern[:96] for d in SHIFTS}
            for d, ok in tests.items():
                ct['shift:'+d]+=ok
            ranges=[[p+8*i,p+8*i+8,k] for i,k in enumerate(FIELDS)]
            found.append(dict(file=h,code=c,stream=s['id'],streamEnd=len(b),config=cfg,
                              sourceStream=cm['id'],sourceAt=x,fromTail=a,copyAt=p,copyBytes=n,
                              tests=tests,fields=ranges))
    found.sort(key=lambda row:(row['file'],row['stream']))
    out.write_text(json.dumps(dict(counts=ct,rows=found,denials=sorted(no_copy)),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(ct,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
