"""EXP-173. Locate default planes and check the offsets after each indexed name."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

import msgpack

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE/'EXP170'))
from names import inputs

# EXP-173: byte distances in the uncompressed stream. No interpolation between save codes.
layout = {
    629:(65,56), 1500:(107,56), 1950:(107,56), 3400:(219,80), 4400:(249,88),
    4700:(259,88), 6000:(265,88), 7000:(269,90), 8000:(269,90), 9000:(269,90),
    10000:(277,90), 11000:(281,90), 12000:(281,96),
    **{i:(285,96) for i in range(13000,19001,1000)}
}
DATA = b'\xff\xff\x01\x00\x15\x00moDefaultRefPlnData_c'
ORIGIN = b'\xff\xff\x01\x00\x18\x00moOriginProfileFeature_c'
PLANE = b'\xff\xff\x01\x00\x0c\x00moRefPlane_c'
marker = b'\xff\xfe\xff'
names = {(d,n,t):rows for d,n,t,rows in json.loads(
    gzip.decompress((HERE/'EXP170/ranges.json.gz').read_bytes()))}
values = defaultdict(list)
for d,i,rows in json.loads(gzip.decompress((HERE/'EXP172/ranges.json.gz').read_bytes())):
    for row in rows:
        if row[-1]=='moRefPlane_c':
            values[d].append((i,row[0],row[1]))
versions = Counter()
tail = defaultdict(Counter)
planes = Counter()
by_tag = Counter()
special = []
ledger = []
seen = set()
mismatch = set()


def u(b,p):
    return struct.unpack_from('<I',b,p)[0]


def w(b,p):
    return struct.unpack_from('<H',b,p)[0]


def string(b,p,wide=True):
    if wide:
        assert b[p:p+3]==marker
        p += 3
    n = b[p]
    p += 1
    if n==255:
        n = w(b,p)
        p += 2
        if n==65535:
            n = u(b,p)
            p += 4
    end = p+n*(2 if wide else 1)
    assert end<=len(b)
    return end,b[p:end].decode('utf-16le' if wide else 'ascii')


def node(b,p,code,stats):
    # EXP-079. Exclude inline child objects from this test.
    q = p+4
    if code>=10000:
        q,_ = string(b,q)
    if code>4700:
        q += 4
    n = w(b,q+2)
    q += 4
    for _ in range(n):
        ref = w(b,q)
        q += 2
        if ref==0x7fff:
            ref = u(b,q)
            q += 4
            if ref>>31:
                return 'inline'
        elif ref>>15:
            return 'inline'
    # EXP-079: 12 bytes, u32 order, u8, u32, two version records, u16.
    q += 47
    if b[q:q+3]!=marker:
        return 'string'
    q,_ = string(b,q)
    q += 46
    if code>=4700:
        # EXP-111: little-endian u32 words, high word first, 100 ns since 1601.
        hi,lo = struct.unpack_from('<II',b,q)
        ft = (hi<<32)+lo
        if w(b,q+8)!=2:
            return 'word'
        q += 10
        if not ft:
            stats['zeroTime'] += 1
        else:
            assert 11960006400*10**7<=ft<13443235200*10**7
            stats['dateWindow'] += 1
        q += (8 if code>=11000 else 4 if code>=10000 else 0)
    if u(b,q) not in (0,1):
        return 'state'
    return q+4


def plane_set(b,code,db,d):
    assert b.count(DATA)==1
    offset,extra = layout[code]
    tag = b.index(DATA)
    stop = tag-offset
    # The first plane class can be declared before the default group.
    first = b.index(PLANE)+len(PLANE)
    if first>stop or (b[first+2:first+5]!=marker and code!=1500):
        probes = [j-2 for j in range(max(2,stop-1024),stop-12) if b[j:j+3]==marker
                  and string(b,j)[0]+12==stop and 0x8000<w(b,j-2)<0xffff]
        assert len(probes)==1
        first = probes[0]
        planes['earlierDeclaration'] += 1
    name_tag = w(b,first)
    at = first
    entries = []
    for j in range(3):
        assert w(b,at)==name_tag and 0x8000<name_tag<0xffff
        end,name = string(b,at+2,code!=1500)
        ident = u(b,end+8)
        last = end+12
        head = last+offset
        if j==0:
            assert head==tag
            p = head+len(DATA)
            by_tag[ident] += 1
        else:
            assert 0x8000<w(b,head)<0xffff
            p = head+2
            assert ident==entries[-1][2]+1
            if j==2:
                assert b[at-2:at]==b[entries[-1][0]-2:entries[-1][0]]
                assert b[head:p]==b[entries[-1][3]:entries[-1][4]]
        origin = struct.unpack_from('<3d',b,p)
        normal = struct.unpack_from('<3d',b,p+24)
        rot = b[p+48]
        assert rot==int(j!=0) and origin==(0,0,0)
        assert normal==((0,0,1),(0,1,0),(1,0,0))[j]
        mat = struct.unpack_from('<9d',b,p+49) if rot else (1,0,0,0,1,0,0,0,1)
        transposed = [mat[3*(i%3)+i//3] for i in range(9)]
        assert list(normal)==transposed[6:9]
        q = p+49+72*rot
        assert struct.unpack_from('<3d',b,q)==(0,0,0)
        end = q+24+extra
        entries.append([at,last,ident,head,p,q,end])
        at = end+2
        for ix,a,v in db[ident]:
            elems = v[b'transform'][b'elems']
            assert elems[:9]==transposed
            assert list(normal)==v[b'normal'] and list(origin)==v[b'point']
            assert list(origin)==elems[9:12]
            seen.add((d,ix,a))
            planes['databasePairs'] += 1
            planes['withoutTranspose'] += int(elems[:9]==list(mat))
            if name.encode()!=v[b'name']:
                planes['differentName'] += 1
                mismatch.add(d)
        if db[ident]:
            planes['rowsWithMatch'] += 1
            planes['rowsWithSeveralMatches'] += int(len(db[ident])>1)
    assert b[end:end+len(ORIGIN)]==ORIGIN
    for shift in (-2,-1,1,2):
        planes['shiftedOrigin'] += int(b[end+shift:end+shift+len(ORIGIN)]==ORIGIN)
    return entries


def samples(root):
    answers = {}
    for year in ('SW2011','SW2022'):
        for part in sorted((root/'test files new'/year).rglob('model.SLDPRT')):
            raw = part.with_name('model.STL').read_bytes()
            assert len(raw)==84+50*u(raw,80)
            # Binary STL, little-endian float32 in mm. Compare in metres.
            pts = [struct.unpack_from('<3f',raw,i+12+12*j)
                   for i in range(84,len(raw),50) for j in range(3)]
            bounds = [(min(x)/1000,max(x)/1000) for x in zip(*pts)]
            digest = hashlib.sha256(part.read_bytes()).hexdigest()[:8]
            answers[digest] = (year,bounds)
    return answers


def dimensions(b,entries,d):
    # EXP-173. Test both occurrences of each axis before comparing with STL.
    widths = defaultdict(list)
    centers = defaultdict(list)
    for j,(_,_,_,_,_,q,end) in enumerate(entries):
        axis = [(0,1),(0,2),(2,1)][j]
        base = q+24
        k,flag,x1,x2,y1,y2 = struct.unpack_from('<dB4d',b,base)
        assert (k,flag)==(1,0)
        assert b[base+41:base+56]==bytes(6)+struct.pack('<iiB',-4,-4,0)
        assert x1>x2 and y1>y2
        if max(abs(x1+x2),abs(y1+y2))>1e-12:
            exceptions.append([d,j,'asymmetric'])
        pair = (x1-x2,y1-y2)
        for i,value in zip(axis,pair):
            widths[i].append(value)
        if end-base==56:
            continue
        ctr = struct.unpack_from('<3d',b,base+56)
        for i in axis:
            centers[i].append(ctr[i])
        if abs(ctr[2-j])>1e-12:
            exceptions.append([d,j,'off plane'])
        if d in controls:
            year,box = controls[d]
            checks = stl[year]
            delta = max(abs(ctr[i]-((lo+hi)/2 if i in axis else 0))
                        for i,(lo,hi) in enumerate(box))
            checks['centers'] += int(delta<=1e-8)
            checks['planes'] += 1
            size = [box[i][1]-box[i][0] for i in axis]
            for scale,label in ((1,'unscaled'),(1.1,'scaled')):
                if max(abs(x*scale-y) for x,y in zip(size,pair))<=1e-8:
                    checks[label] += 1
    for key,collection in (('width',widths),('center',centers)):
        if not collection:
            continue
        assert all(len(collection[i])==2 for i in range(3))
        ok = sum(abs(a-z)<=1e-12 for a,z in collection.values())
        shared[key+str(ok)] += 1
        if key=='center' and ok!=3:
            exceptions.append([d,-1,'center mismatch'])


def visit(f):
    d = f['sha'][:8]
    code = int(f['version'])
    db = defaultdict(list)
    streams = {s['id']:s['data'] for s in f['streams']}
    for i,a,z in values[d]:
        m = msgpack.unpackb(streams[i][a:z],raw=True)
        db[m[b'id']].append((i,a,m))
    groups = 0
    for s in f['streams']:
        b = s['data']
        match = re.fullmatch(r'config-(\d+)(-resolvedfeatures)?',s['name'].split('/')[-1].lower())
        spans = names.get((d,match[1],'rf' if match[2] else 'cfg'),[]) if match else []
        if DATA not in b and not spans:
            continue
        tails = []
        covered = []
        for a,z,ident in spans:
            group = 'rf' if match[2] else 'cfg'
            stats = tail[group]
            result = node(b,z,code,stats)
            covered.append((a,z))
            if isinstance(result,str):
                stats[result] += 1
                if result!='inline':
                    special.append([d,s['id'],z,ident,result])
            else:
                assert any(lo<=z<result<=hi and label=='outside' for lo,hi,label,*_ in s['spans'])
                tails.append([z,result])
                stats['ranges'] += 1
                stats['bytes'] += result-z
        for a,z in tails:
            assert all(z<=x or a>=y for x,y in covered)
            covered.append((a,z))
        entries = []
        if DATA in b:
            groups += 1
            versions[code] += 1
            entries = plane_set(b,code,db,d)
            dimensions(b,entries,d)
            start,end = entries[0][0],entries[-1][-1]
            assert any(lo<=start<end<=hi and label=='outside' for lo,hi,label,*_ in s['spans'])
            planes['additional'] += end-start-sum(max(0,min(z,end)-max(a,start)) for a,z in covered)
        ledger.append([d,s['id'],tails,entries])
    assert groups>=1


root,maps,output = map(Path,sys.argv[1:])
stl = defaultdict(Counter)
controls = samples(root)
shared = Counter()
exceptions = []
for f in inputs(root,maps):
    visit(f)
body = json.dumps(ledger,separators=(',',':')).encode()
output.write_bytes(gzip.compress(body,mtime=0))
print(json.dumps(dict(versions=versions,tails=tail,special=special,firstID=by_tag,planes=planes,
                      shared=shared,controls=stl,exceptions=exceptions,
                      matchedRecords=len(seen),differentNames=sorted(mismatch),
                      rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))
