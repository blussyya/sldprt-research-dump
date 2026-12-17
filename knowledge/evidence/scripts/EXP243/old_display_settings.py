"""EXP-243. Bound settings in the expanded legacy display streams."""
import gzip
import hashlib
import json
import struct
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (236,240,242)]
from body_property_prefix import PROP, prefix, style
from display_lights import A, D, FOLLOW, fields, inputs, list_rows
from display_line_fonts import MGR, choices


def layers(s,reader):
    b=s['data']
    if s['type']=='DisplayLists__Zip':
        launch=("const b=require('node:fs').readFileSync(0);"
                "const r=require(process.argv[1]).blast(b,{maxOutput:134217728});"
                "if(r.consumed!==b.length)throw Error('compressed tail');"
                "process.stdout.write(r.data);")
        assert len(s['parts'])==1
        raw=subprocess.run(['node','-e',launch,str((reader/'src/container/blast.js').resolve())],
                           input=b,capture_output=True,check=True).stdout
        yield 0,raw,s['parts'][0]['digest']
    else:
        for j,part in enumerate(s['parts']):
            raw=b''.join(zlib.decompress(b[x+8:y]) for x,y,*_ in part['chunks'])
            yield j,raw,part['digest']


def old_lights(b,a):
    count=struct.unpack_from('<H',b,a-2)[0]
    assert count==2
    p=a+len(A)
    q,z=fields(b,p)
    e=z+4
    assert b.startswith(D,e)
    data=e+len(D)
    q1,z1=fields(b,data)
    stop=z1+28
    assert b.startswith(FOLLOW,stop)
    return [(a,p,q,z,e,'ambient'),(e,data,q1,z1,stop,'directional')],4


def main(root,maps,reader,dest):
    totals=Counter()
    by=defaultdict(Counter)
    ranges=[]
    failures=[]
    seen=set()
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        tables=[]
        for s in f['streams']:
            if s['type']=='Definition' and MGR in s['data']:
                a=s['data'].find(MGR)
                for _,rr,_ in choices(s['data'],a):
                    tables.extend((r[5],r[6]) for r in rr)
        source_keys=set(tables)
        for s in f['streams']:
            kind,i=s['type'],s['id']
            if kind not in ('DisplayLists__Zip','DisplayLists__ZLB'):
                continue
            g=by[code]
            for j,b,h in layers(s,reader):
                assert hashlib.sha256(b).hexdigest()==h
                g['expandedStreams']+=1
                a=b.find(A)
                if a>=0:
                    try:
                        rr,width=old_lights(b,a) if code<=1950 else list_rows(b,a)
                        g['lightLists']+=1
                        g['lights']+=len(rr)
                        g['lightWidth.'+str(width)]+=1
                        ranges.append([d,i,j,'lights',a-2,a,rr])
                    except (AssertionError,IndexError,ValueError,struct.error) as e:
                        failures.append([d[:8],i,j,'lights',str(e)])
                a=b.find(MGR)
                if a>=0:
                    vals=choices(b,a)
                    if len(vals)!=1:
                        failures.append([d[:8],i,j,'lineFonts',len(vals)])
                    else:
                        w,rows,z=vals[0]
                        g['lineFontTables']+=1
                        g['lineFonts']+=len(rows)
                        g['lineFontWidth.'+str(w)]+=1
                        g['lineFontsCompared']+=len(rows)*bool(source_keys)
                        g['lineFontsInDefinition']+=sum((x[5],x[6]) in source_keys for x in rows)
                        ranges.append([d,i,j,'lineFonts',a,a+len(MGR),z,w,[x[:5] for x in rows]])
                a=b.find(PROP)
                if a>=0:
                    try:
                        seq,p,z,_=prefix(b,a)
                    except (AssertionError,IndexError,ValueError,struct.error) as e:
                        failures.append([d[:8],i,j,'bodyProperty',str(e)])
                        continue
                    try:
                        info=style(b,z)
                        g['appearancePrefixes']+=1
                    except (AssertionError,IndexError,ValueError,struct.error):
                        info=None
                    g['bodyPropertyLists']+=1
                    g['bodyPropertyRows']+=len(seq)
                    ranges.append([d,i,j,'bodyProperty',a,seq,p,z,info])
    for g in by.values():
        totals.update(g)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=totals,bySaveCode=by,failures=failures,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
