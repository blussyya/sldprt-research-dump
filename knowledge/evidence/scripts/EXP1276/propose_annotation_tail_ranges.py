"""Clip the checked annotation tails to the original stream-end gaps."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys


def read(p):
    if p.suffix == '.xz':
        return json.loads(lzma.decompress(p.read_bytes()))
    return json.loads(p.read_bytes())


def main(source, location, out, mass=None):
    gaps=defaultdict(list)
    for h,c,i,f,a,z,l,r,*_ in read(location)['rows']:
        if f=='Config-N' and (l,r)==('annotationView.groupTrailerUnknown',None):
            gaps[h,i].append((a,z))
    labels=Counter()
    rows=[]
    comparisons=Counter()
    wanted=len(gaps)
    input_rows={(row['file'],row['stream']):row for row in read(source)['rows']}
    if mass is not None:
        for native in read(mass)['rows']:
            key=native['file'],native['stream']
            x=input_rows.setdefault(key,dict(file=native['file'],stream=native['stream'],
                                             code=native['code'],streamEnd=native['streamEnd'],
                                             fields=[],checks={}))
            x['massFields']=native['fields']
    for row in input_rows.values():
        h,i,c=(row[k] for k in ('file','stream','code'))
        if (h,i) not in gaps:
            continue
        g=gaps.pop((h,i))
        for a,z in g:
            found=[]
            assert z==row['streamEnd']
            native=[x for x in row.get('massFields',[]) if a<=x[0] and x[1]<=z]
            combined=sorted(row['fields']+native)
            assert all(j==0 or combined[j-1][1]<=u for j,(u,v,k) in enumerate(combined))
            for p,q,k in combined:
                u,v=max(a,p),min(z,q)
                if u<v:
                    k='configurationAnnotationTail.'+k
                    found.append([u,v,k])
                    labels[k]+=v-u
            if found:
                rows.append([h,i,c,a,z,found])
                comparisons.update(row['checks'].keys())
                comparisons['nativeMassCopy']+=bool(native)
    rows.sort()
    out.write_text(json.dumps(dict(labels=labels,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    n=sum(labels.values())
    print(json.dumps(dict(located=n,explicitUnknown=sum(v for k,v in labels.items() if k.endswith('Unknown')),
                          proposed=len(rows),outsideGaps=wanted,checkFamilies=comparisons,labels=labels),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
