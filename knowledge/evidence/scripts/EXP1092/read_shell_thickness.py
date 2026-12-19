"""Read the independently counted D1 field in indexed literal shell features."""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,203,458)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from named_scalars import generic


def main(root,maps):
    totals=Counter()
    out=[]
    for f in inputs(root,maps):
        code=f['version']
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        names={(int(e.get('id')),e.get('Name')):e.get('Type') or e.tag for e in xml(kw)
               if (e.get('id')or'').isdecimal() and e.get('Name')}
        if 'Shell' not in names.values():
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            try:
                tag=features_tag(b)
                index=sorted((off,fid,names[fid,name])for off,_,fid,name in candidates(b,tag) if (fid,name) in names)
                scalar=list(generic(b,tag,code))
            except (AssertionError,IndexError,TypeError,struct.error,ValueError):
                totals['parserStalls']+=1
                continue
            starts=[a for a,_,_ in index]
            by=defaultdict(list)
            for a,stop,at,name,kind in scalar:
                if name!='D1' or kind!='D':
                    continue
                j=bisect_right(starts,a)-1
                if j<0 or index[j][2]!='Shell':
                    continue
                base=index[j][0]
                if b[base-9:base]!=b'moShell_c':
                    continue
                start=at
                # This legacy literal shell form has six zero bytes after the -1 word.
                if code in (8000,9000) and b[at-2:at+4]==bytes(6):
                    at+=4
                v=struct.unpack_from('<d',b,at)[0]
                if math.isfinite(v) and 1e-7<abs(v)<1:
                    by[index[j][1]].append([at,name,v,a-base,start])
            for a,fid,typ in index:
                if typ!='Shell':
                    continue
                literal=b[a-9:a]==b'moShell_c'
                totals['shellNodes']+=1
                totals['literalShellNodes']+=literal
                if len(by[fid])==1 and literal:
                    out.append(dict(file=f['sha'],code=code,stream=s['id'],start=a,id=fid,
                                    values=by[fid],literal=literal))
    print(json.dumps(dict(profiles=totals,rows=out),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
