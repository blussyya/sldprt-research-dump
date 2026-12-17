"""EXP-172. Check embedded UnQLite pages and compare MessagePack fields with other streams."""
import collections
import gzip
import hashlib
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import msgpack

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'EXP170'))
from names import inputs

PAGE = 4096
GUID = re.compile(rb'[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12}')
types = collections.defaultdict(collections.Counter)
fields = collections.Counter()
links = collections.Counter()
dims = collections.defaultdict(collections.Counter)
ranges = []
multi = []
planes = collections.Counter()
worst = 0


def djb(key):
    x = 5381
    for t in key[:2048]:
        x = (33*x+t) & 0xffffffff
    return x


def database(s,tally):
    # Big-endian byte offsets and page numbers, per UnQLite src/lhash_kv.c.
    b = s['data']
    assert s['totals']=={'outside':len(b)} and len(b)%PAGE==0
    assert b[:11]==b"unqlite\xdb|'\x12"
    assert struct.unpack_from('>IH4s',b,19)==(PAGE,4,b'hash')
    magic,seed,free,split,width,more,count = struct.unpack_from('>IIQQQQI',b,PAGE)
    assert (magic,seed,free,more)==(0xfa782dcb,djb(b'chm@symisc'),0,0)
    assert 44+16*count <= PAGE and 0<=split<width
    used = {0,1}
    slots = set()
    records = {}
    spans = [(0,29,'file'),(PAGE,PAGE+44+16*count,'table')]

    def page(n):
        assert 0 < n < len(b)//PAGE and n not in used
        used.add(n)
        return n*PAGE

    for j in range(count):
        bucket,pg = struct.unpack_from('>QQ',b,PAGE+44+16*j)
        assert bucket not in slots and pg
        slots.add(bucket)
        while pg:
            p = page(pg)
            off,gap,pg = struct.unpack_from('>HHQ',b,p)
            spans.append((p,p+12,'bucket'))
            tally['buckets'] += 1
            seen = set()
            while gap:
                assert 12<=gap<=PAGE-4 and gap not in seen
                seen.add(gap)
                a = p+gap
                gap,n = struct.unpack_from('>HH',b,a)
                assert 4<=n<=p+PAGE-a
                spans += [(a,a+4,'freeHeader'),(a+4,a+n,'free')]
            while off:
                assert 12<=off<=PAGE-26 and off not in seen
                seen.add(off)
                a = p+off
                code,k,n,off,m = struct.unpack_from('>IIQHQ',b,a)
                spans.append((a,a+26,'cell'))
                if m:
                    q = page(m)
                    nxt,head,begin = struct.unpack_from('>QQH',b,q)
                    assert (nxt,head,begin)==(0,m,18+k)
                    spans.append((q,q+18,'overflow'))
                    x = q+18
                    assert x+k+n<=q+PAGE
                    tally['overflowPages'] += 1
                else:
                    x = a+26
                    assert x+k+n<=p+PAGE
                key = b[x:x+k]
                assert key not in records and (GUID.fullmatch(key) or key==b'TOC')
                assert djb(key)==code
                home = code % (width*2)
                if home >= width+split:
                    home -= width
                assert bucket==home
                val = msgpack.unpackb(b[x+k:x+k+n],raw=True,strict_map_key=False)
                assert isinstance(val,dict)
                name = val.get(b'class',b'PMI').decode('ascii')
                records[key] = val
                spans += [(x,x+k,'key'),(x+k,x+k+n,'value',name)]
                fields[name] += 1
                tally['records'] += 1
    assert used==set(range(len(b)//PAGE))
    result = []
    last = 0
    for span in sorted(spans):
        a,z,label,*_ = span
        assert last<=a<=z<=len(b)
        if last<a:
            result.append((last,a,'other'))
            tally['other'] += a-last
        if a<z:
            result.append(span)
            tally[label] += z-a
        last = z
    if last<len(b):
        result.append((last,len(b),'other'))
        tally['other'] += len(b)-last
    assert sum(z-a for a,z,*_ in result)==len(b)
    tally['bytes'] += len(b)
    tally['pages'] += len(b)//PAGE
    tally['streams'] += 1
    return records,result


def dimensions(streams):
    values = collections.defaultdict(list)
    if 'KeyWords' not in streams:
        return values
    b = streams['KeyWords']
    assert b'<!DOCTYPE' not in b
    for obj in ET.fromstring(b if b.startswith(b'<') else b[1:]).iter():
        for el in obj.findall('Dimension'):
            if el.get('Name') and obj.get('Name') and el.text:
                m = re.fullmatch(r'(R|<MOD-DIAM>)?([-+]?\d+(?:[.,]\d+)?)(°?)',el.text)
                if m is None:
                    continue
                v = (m[1] or m[3],float(m[2].replace(',','.')))
                key = (el.get('Name')+'@'+obj.get('Name')).encode()
                values[key].append(v)
    return values


def inspect(f):
    global worst
    sha = f['sha'][:8]
    streams = {s['type']:s['data'] for s in f['streams']}
    def configs(kind):
        return {int(s['name'].split('-')[1]):s['data'] for s in f['streams']
                if s['type']=='Config-N-'+kind}
    part = configs('Partition')
    headers = configs('ModelHeader')
    kw = dimensions(streams)
    for s in f['streams']:
        if not s['data'].startswith(b'unqlite'):
            continue
        kind = s['type']
        db,spans = database(s,types[kind])
        ranges.append([sha,s['id'],spans])
        for key,v in db.items():
            cls = v.get(b'class')
            if kind=='PMISemanticDataDB':
                assert cls is None and len(v[b'dimItems'])==1
                d = v[b'dimItems'][0]
                vals = kw.get(v[b'cadText'],[])
                stats = dims[d[b'dimSubType'].decode('ascii') or 'blank']
                if len(vals)!=1:
                    stats['ambiguous' if vals else 'missing'] += 1
                    continue
                stats['unique'] += 1
                # Compare length in metres and angle in radians. Test the unscaled value as a control.
                mark,x = vals[0]
                if mark=={'Linear':'','Diameter':'<MOD-DIAM>','Radial':'R','Angle':'°'}.get(d[b'dimSubType'].decode('ascii')):
                    stats['concordantType'] += 1
                elif d[b'dimSubType']:
                    stats['mark.'+mark] += 1
                y = d[b'value']
                labels = []
                for scale,label in ((1,'direct'),(.001,'mm'),(math.pi/180,'degrees'),(.0254,'inch')):
                    if abs(x*scale-y)<=1e-9:
                        labels.append(label)
                stats['+'.join(labels) or 'none'] += 1
            elif key==b'TOC':
                assert cls==b'object-map'
                model = v[b'model']
                obj = model[b'object']
                target = obj[b'object'][b'guid']
                assert db[target][b'class']==obj[b'class']
                links['toc.'+obj[b'class'].decode('ascii')] += 1
                i = model[b'configid']
                assert i in part
                if len(part)>1:
                    same = sorted(k for k,h in headers.items() if h==streams.get('Header2'))
                    multi.append([sha,sorted(part),i,same])
            elif cls==b'dmConfigHeader_c':
                links['header.'+('found' if v[b'id'] in part else 'absent')] += 1
            elif cls==b'moRefPlane_c':
                m = v[b'transform'][b'elems']
                assert len(m)==13 and m[9:12]==v[b'point']
                err = max(abs(m[i+6]-v[b'normal'][i]) for i in range(3))
                assert err<=1e-12
                planes['exact' if err==0 else 'roundoff'] += 1
                worst = max(worst,err)


if __name__ == "__main__":
    root,maps,out = map(Path,sys.argv[1:])
    for f in inputs(root,maps):
        inspect(f)
    body=json.dumps(ranges,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(types=types,classes=fields,links=links,multi=multi,planes=planes,
                          maxNormalError=worst,dimensions=dims,rangesSHA256=hashlib.sha256(body).hexdigest()),
                     indent=2,sort_keys=True))
