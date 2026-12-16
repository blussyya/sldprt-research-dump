"""EXP-171. Walk the palette rows and PNG chunks without keeping a copy of the image."""
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'EXP170'))
from names import inputs

totals = Counter()
chunks = Counter()
pairs = Counter()
ranges = []


def bitmap(b):
    # Length in bytes, then the little-endian BITMAPINFOHEADER.
    length,header,w,h,planes,bits,codec,n,x,y,colors,important = struct.unpack_from('<IIiiHHIIiiII',b)
    assert length == len(b)-4 and header == 40
    assert (planes,bits,codec) == (1,8,1)
    assert (x,y,colors,important) == (0,0,0,0)
    p = 44 + 256*4
    assert p+n == len(b)
    row = col = 0
    while p<len(b):
        count,k = b[p:p+2]
        p += 2
        if count:
            col += count
            totals['runs'] += 1
        elif k == 0:
            assert col == w
            row += 1
            col = 0
        elif k == 1:
            assert p == len(b) and (col,row)==(0,h)
            break
        elif k == 2:
            raise ValueError('untested move command')
        else:
            col += k
            p += k + k%2
            totals['literalRuns'] += 1
        assert 0<=col<=w and 0<=row<=h
    else:
        raise ValueError('missing end of bitmap')
    totals['pixels'] += w*h
    totals['rows'] += h
    totals['bitmapBytes'] += len(b)
    return w,h


def png(b):
    assert b[:8] == b'\x89PNG\r\n\x1a\n'
    p = 8
    packed = []
    while p<len(b):
        n,kind = struct.unpack_from('>I4s',b,p)
        z = p+8+n
        assert z+4<=len(b)
        assert zlib.crc32(b[p+4:z]) == struct.unpack_from('>I',b,z)[0]
        chunks[kind.decode('ascii')] += 1
        if kind == b'IHDR':
            assert p == 8 and n == 13
            w,h,depth,color,compression,filters,interlace = struct.unpack_from('>IIBBBBB',b,p+8)
            assert (w,h,depth,compression,filters,interlace) == (640,480,8,0,0,0)
            assert color in (2,6)
        elif kind == b'IDAT':
            packed.append(b[p+8:z])
        elif kind == b'IEND':
            assert n == 0 and z+4 == len(b)
            break
        p = z+4
    else:
        raise ValueError('missing IEND')
    stride = 1 + w * (4 if color==6 else 3)
    d = zlib.decompressobj()
    raw = d.decompress(b''.join(packed),h*stride+1)
    assert d.eof and not d.unused_data and len(raw)==h*stride
    assert max(raw[::stride]) <= 4
    totals['pngBytes'] += len(b)
    totals['rgba' if color==6 else 'rgb'] += 1
    return w,h


def walk(f):
    previews = {}
    for s in f['streams']:
        if s['type'] not in ('Preview','PreviewPNG','Config-N-Preview','Config-N-PreviewPNG'):
            continue
        b = s['data']
        assert s['totals']=={'outside':len(b)}
        is_png=s['type'].endswith('PNG')
        width,height=(png if is_png else bitmap)(b)
        key=s['name'].removesuffix('PNG')
        group=previews.setdefault(key,{})
        assert is_png not in group
        group[is_png]=(width,height)
        ranges.append([f['sha'][:8],s['id'],width,height,len(b)])
    for pair in previews.values():
        assert False in pair
        if True not in pair:
            pairs['bitmapOnly'] += 1
        elif pair[True]==pair[False]:
            pairs['sameSize'] += 1
        else:
            pairs['differentSize'] += 1


root,maps,output=map(Path,sys.argv[1:])
for f in inputs(root,maps):
    walk(f)
body=json.dumps(ranges,separators=(',',':')).encode()
output.write_bytes(body)
print(json.dumps(dict(totals=totals,pairs=pairs,chunks=chunks,
                      rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))
