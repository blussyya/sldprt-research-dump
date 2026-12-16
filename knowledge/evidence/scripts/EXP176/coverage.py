"""EXP-176. Merge stream intervals with the default EXP-169 maps and report the gaps."""
import gzip
import hashlib
import io
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE/'EXP170'))
from names import inputs

stats = Counter()
extra = Counter()
types = Counter()
by_code = Counter()
by_type = Counter()
checks = Counter()
layers = []
residual = []
stops = []


def read(folder):
    return json.loads(gzip.decompress((HERE/f'EXP{folder}/ranges.json.gz').read_bytes()))


features = {(d,k,t):v for d,k,t,v in read(170)}
previews = {(d,i):size for d,i,_,_,size in json.loads((HERE/'EXP171/ranges.json').read_text())}
databases = {(d,i):v for d,i,v in read(172)}
tails = {(d,i):(v,p) for d,i,v,p in read(173)}
lw = {(d,i):v for d,i,v in read(175)}


def u(b,p):
    return struct.unpack_from('<I',b,p)[0]


def properties(b):
    # MS-OLEPS. Property offsets are relative to their section, not the stream.
    n = u(b,24)
    assert n in (1,2)
    end = 28+20*n
    body = [[0,end,'properties.header']]
    for j in range(n):
        p = u(b,44+j*20)
        assert p==end
        end = p+u(b,p)
        count = u(b,p+4)
        assert p+8+8*count<=end<=len(b)
        entries = sorted((p+u(b,p+12+8*i),u(b,p+8+8*i)) for i in range(count))
        ids = {v for _,v in entries}
        assert len(ids)==count and entries[0][0]==p+8+8*count
        body.append([p,entries[0][0],'properties.table'])
        for i,(a,ident) in enumerate(entries):
            z = entries[i+1][0] if i+1<count else end
            assert a+4<=z
            if ident==0:
                q = a+4
                for _ in range(u(b,a)):
                    field,size = struct.unpack_from('<II',b,q)
                    q += 8
                    assert field in ids and q+size<=z and size and b[q+size-1]==0
                    b[q:q+size-1].decode('utf-8')
                    q += size
                    checks['dictionaryEntries'] += 1
                assert 0<=z-q<4
                label = 'dictionary'
            else:
                kind = u(b,a)
                if kind==30:
                    nbytes = u(b,a+4)
                    assert 0<=z-a-8-nbytes<4 and nbytes and b[a+7+nbytes]==0
                    b[a+8:a+7+nbytes].decode('utf-8')
                else:
                    assert z-a=={2:8,3:8,11:8,64:12}[kind]
                if ident==1:
                    assert kind==2 and struct.unpack_from('<H',b,a+4)[0]==65001
                    checks['codepage'] += 1
                label = str(kind)
            types[label] += 1
            body.append([a,z,'properties.'+label])
        checks['sections'] += 1
    assert end==len(b)
    return body


def image(b):
    size,header,w,h,planes,bits,mode,n = struct.unpack_from('<IIiiHHII',b)
    assert (size,header,w,h,planes,bits,mode)==(len(b)-4,40,640,480,1,32,0)
    assert len(b)-44==n==4*w*h
    return [[0,4,'image.length'],[4,44,'image.header'],[44,len(b),'image.rows']]


def texture(b):
    assert b[:8]==b'\x89PNG\r\n\x1a\n'
    p = 8
    rows = [[0,8,'texture.signature']]
    packed = []
    while p<len(b):
        n,k = struct.unpack_from('>I4s',b,p)
        end = p+8+n
        assert end+4<=len(b)
        assert zlib.crc32(b[p+4:end])==struct.unpack_from('>I',b,end)[0]
        if k==b'IHDR':
            assert p==8 and n==13
            w,h,bits,color,c,f,i = struct.unpack_from('>IIBBBBB',b,p+8)
            assert (w,h,bits,color,c,f,i)==(1024,1081,8,2,0,0,0)
        if k==b'IDAT':
            packed.append(b[p+8:end])
        rows.append([p,end+4,'texture.'+k.decode('ascii')])
        p = end+4
    assert k==b'IEND' and not n
    stride = 1+3*w
    d = zlib.decompressobj()
    raw = d.decompress(b''.join(packed),h*stride+1)
    assert d.eof and not d.unused_data and len(raw)==h*stride and max(raw[::stride])<=4
    return rows


def exchange(b):
    assert b[-22:-18]==b'PK\x05\x06'
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        member, = z.infolist()
        assert member.header_offset==0 and member.compress_type==8 and not z.comment
        assert member.file_size<=16384
        raw = z.read(member)
        assert b'<!DOCTYPE' not in raw
        assert ET.fromstring(raw).tag=='{http://www.3ds.com/xsd/3DXML}Features'
        checks['exchangeXML'] += len(raw)
    return [[0,len(b),'exchange.zip']]


def classify(d,s):
    i = s['id']
    key = d,i
    b = s['data']
    size = len(b)
    typ = s['type']
    ranges = []
    for a,z,t,*args in s['spans']:
        if t!='outside':
            ranges.append([a,z,t])
    if not size:
        return []
    if key in previews:
        assert size==previews.pop(key)
        ranges.append([0,size,'preview'])
    if key in databases:
        for a,z,label,*_ in databases.pop(key):
            ranges.append([a,z,'db.'+label])
    if key in lw:
        p = 0
        for k,_,a,_,z in lw.pop(key):
            if p<a:
                ranges.append([p,a,'lw.header' if p==0 else 'lw.group'])
            ranges.append([a,z,'lw.'+k])
            p = z
        if p<size:
            ranges.append([p,size,'lw.trailer'])
    if typ in ('Features','KeyWords','.rels') or typ.endswith('.xml'):
        ranges.append([0,size,'xml'])
    match = re.fullmatch(r'config-(\d+)(-resolvedfeatures)?',s['name'].split('/')[-1].lower())
    if match:
        fkey = d,match[1],'rf' if match[2] else 'cfg'
        for a,z,_ in features.pop(fkey,[]):
            ranges.append([a,z,'feature.name'])
    node,group = tails.pop(key,([],[]))
    for a,z in node:
        ranges.append([a,z,'feature.tail'])
    if group:
        # Keep the verified name and tail spans. Count the rest of the group once.
        p,end = group[0][0],group[-1][-1]
        for a,z,k in sorted(ranges):
            if z<=p or a>=end:
                continue
            assert p<=a<z<=end and k.startswith('feature.')
            if p<a:
                ranges.append([p,a,'plane'])
            p = z
        if p<end:
            ranges.append([p,end,'plane'])
    new = []
    if b[:4]==b'\xfe\xff\x00\x00' and typ in ('\x05DocumentSummaryInformation','\x05SummaryInformation',
                                           'ISolidWorksInformation','Config-N-Properties'):
        new = properties(b)
    elif re.fullmatch(r'ModelBasedImage[0-4]',typ):
        new = image(b)
    elif typ=='Texture_0':
        new = texture(b)
    elif typ=='3DXExperienceExchange':
        new = exchange(b)
    if new:
        assert not ranges
        category = new[0][2].split('.')[0]
        extra[category+'.count'] += 1
        extra[category+'.bytes'] += size
        ranges += new
    result = []
    pos = 0
    for a,z,k in sorted(ranges):
        assert pos<=a<z<=size
        if pos<a:
            result.append([pos,a,'outside'])
        result.append([a,z,k])
        pos = z
    if pos<size:
        result.append([pos,size,'outside'])
    if new:
        assert all(k!='outside' for a,z,k in result)
    return result


def scan(f):
    d = f['sha'][:8]
    for s in f['streams']:
        i = s['id']
        stats['streams'] += 1
        stats['streamBytes'] += s['n']
        result = classify(d,s)
        assert sum(z-a for a,z,k in result)==s['n']
        layers.append([d,i,result])
        gaps = [[a,z] for a,z,k in result if k=='outside']
        if gaps:
            total = sum(z-a for a,z in gaps)
            stats['outside'] += total
            stats['gapCount'] += len(gaps)
            stats['streamsWithGaps'] += 1
            by_code[int(f['version'])] += total
            by_type[s['type']] += total
            residual.append([d,i,gaps])
            a,z = max(gaps,key=lambda p:p[1]-p[0])
            stops.append([z-a,d,i,a,z])
        for part in s['parts']:
            if part['kind']=='opaque' and s['type'] in ('KeyWords__ZLB','Features__ZLB'):
                stats['expandedXML'] += part['n']
            else:
                stats['innerOutside'] += part['n']-part['covered']


root,maps,ledger,gaps = map(Path,sys.argv[1:])
for f in inputs(root,maps):
    scan(f)
assert not (features or previews or databases or tails or lw)
assert stats['outside']+sum(v for k,v in extra.items() if k.endswith('.bytes'))==58103238-465149
def save(rows,path):
    body = json.dumps(rows,separators=(',',':')).encode()
    path.write_bytes(gzip.compress(body,mtime=0))
    return hashlib.sha256(body).hexdigest()


print(json.dumps(dict(summary=stats,extra=extra,checks=checks,properties=types,
                      byCode=by_code,largestFamilies=dict(by_type.most_common(20)),
                      largestGaps=sorted(stops,reverse=True)[:10],
                      ledgerSHA256=save(layers,ledger),gapsSHA256=save(residual,gaps)),indent=2,sort_keys=True))
