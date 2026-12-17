"""EXP-206. Check the shared CAMWorks version fields and class declarations."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (170,191):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from manager import string
from names import inputs

DATE=re.compile(r'20[0-9]{2}/(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])')
CANDIDATE=re.compile(rb'\xff\xff([\x01-\x40])\x00([\x04-\x50])\x00([A-Za-z][A-Za-z_0-9]+)')
HEADER=b'\xff\xff\x02\x00\x10\x00MWDocumentHeader'
BODY=b'\xff\xff\x0a\x00\x0a\x00MWDocument'


def pdm(b):
    base=bytes.fromhex('000100000100000001000a000000')
    assert b[:14]==base
    v=b[14:24].decode('utf-16le')
    sep=bytes.fromhex('0000010012000000')
    assert b[24:32]==sep
    date=b[32:50].decode('utf-16le')
    assert DATE.fullmatch(date) and re.fullmatch(r'[0-9]{2}\.00',v)
    tail=bytearray(234)
    for n in (256,260,268,276):
        tail[n-50]=1
    tail[256-50]=3
    assert base+v.encode('utf-16le')+sep+date.encode('utf-16le')+tail==b
    return float(v),date


def class_ranges(b,start,known):
    rows=[]
    for m in CANDIDATE.finditer(b,start):
        ln=m[2][0]
        if len(m[3])<ln:
            continue
        name=m[3][:ln].decode('ascii')
        if name in known:
            rows.append([m.start(),m.start()+6+ln,name,m[1][0]])
    return rows


def main(root,maps,dest):
    g=Counter()
    names=Counter()
    files=[]
    seen=set()
    for f in inputs(root,maps):
        sha=f['sha']
        if sha in seen:
            continue
        seen.add(sha)
        ss={s['type']:s for s in f['streams']}
        machine=ss.get('GSSLMachineWorks')
        version=ss.get('GSSLCAMWorksPDM')
        if machine is None and version is None:
            continue
        assert machine and version
        b=machine['data']
        v,dt=pdm(version['data'])
        assert b[:8]==bytes(8)
        raw=struct.unpack_from('<f',b,8)[0]
        g['versionMatch']+=raw==v
        g['versionMatchAtTextPrecision']+=round(raw,2)==v
        g['shiftBefore']+=struct.unpack_from('<f',b,7)[0]==v
        g['shiftAfter']+=struct.unpack_from('<f',b,9)[0]==v
        a=12 if raw<30 else 16
        assert b[12:a]==bytes(a-12)
        q,date=string(b,a)
        g['versionDateMatch']+=date==dt
        w,year=string(b,q)
        assert re.fullmatch('20[0-9]{2}',year)
        g['separateYearEquals']+=year==date[:4]
        assert b.startswith(HEADER,w) and b.startswith(BODY,w+30)
        g['machineHeaderBytes']+=w+30+len(BODY)
        g['machineBytes']+=len(b)
        g['pdmBytes']+=version['n']
        rows=[]
        for m in CANDIDATE.finditer(b,w):
            if len(m[3])>=m[2][0]:
                rows.append(m[3][:m[2][0]].decode('ascii'))
        names.update(set(rows))
        partitions=[p for t in f['streams'] if t['type']=='Config-N-Partition'
                    for p in t['parts'] if p['kind']=='partition']
        faces=sum(r.get('rec',{}).get('14',{}).get('count',0) for r in partitions)
        files.append((sha,f['version'],machine,version,a,w,sorted(r['digest'] for r in partitions),faces))
    raw_rows=[]
    hashes=defaultdict(list)
    known={n for n,c in names.items() if c==len(files)}
    for sha,code,m,p,a,w,shape,faces in files:
        b=m['data']
        tags=class_ranges(b,w,known)
        assert {name for _,_,name,_ in tags}==known
        g['commonClassTags']+=len(tags)
        g['commonClassBytes']+=sum(z-x for x,z,*_ in tags)
        raw_rows.append([sha,code,m['id'],p['id'],a,w,tags,shape,faces])
        for k,s in [('machine',m),('pdm',p)]:
            key=hashlib.sha256(s['data']).hexdigest()
            hashes[k,key].append([sha,code,shape,faces,s['n']])
    copies=defaultdict(list)
    for (k,key),values in sorted(hashes.items()):
        g[k+'Distinct']+=1
        if len(values)>1:
            copies[k].append([key,values])
    raw=json.dumps(raw_rows,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(files=len(seen),camFiles=len(files),totals=g,commonClasses=sorted(known),
                          identical=copies,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
