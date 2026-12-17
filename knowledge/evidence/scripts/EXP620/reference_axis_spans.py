"""EXP-620. Check feature-axis geometry against independent lightweight axes."""
import argparse
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,191,203)]
from arrays import inputs, u32
from feature_nodes import candidates, features_tag, xml
from manager import string

AXIS = 'moRefAxis_c'
TAG = struct.pack('<3H',65535,1,len(AXIS))+AXIS.encode()
LABEL = b'\xff\xfe\xff'+bytes([len(AXIS)])+AXIS.encode('utf-16le')
DECL = re.compile(rb'\xff\xff\x01\x00([\x08-\x60])\x00([A-Za-z][A-Za-z0-9_]+)')
XYZ = struct.Struct('<3d')
TOL = 1e-9
BAD = (AssertionError,IndexError,KeyError,struct.error,UnicodeError,ValueError)


def close(a,b):
    return all(abs(x-y)<=TOL for x,y in zip(a,b,strict=True))


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def dot(v,w):
    return sum(x*y for x,y in zip(v,w,strict=True))


def scaled(v,x):
    return tuple(y*x for y in v)


def lightweight_axes(b):
    for m in re.finditer(re.escape(LABEL),b):
        try:
            q,name = string(b,m.end())
            ident = u32(b,q)
            v = struct.unpack_from('<22d',b,q+12)
        except BAD:
            continue
        p0,p1,p,d,mid,hi,lo = (v[a:a+3] for a in range(0,21,3))
        l = math.dist(p0,p1)
        if not 1e-7<l<1000 or abs(math.hypot(*d)-1)>TOL:
            continue
        if not close(diff(p1,p0),scaled(d,l)):
            continue
        if not close(hi,tuple(max(a,b) for a,b in zip(p0,p1))) or not close(lo,tuple(min(a,b) for a,b in zip(p0,p1))):
            continue
        if not close(mid,tuple((a+b)/2 for a,b in zip(p0,p1))) or abs(v[-1]-l/2)>TOL:
            continue
        yield ident,name,p0,p1,p,d,mid


def axis_test(b,a,p0,p1,d):
    return (close(XYZ.unpack_from(b,a),p0)
            and close(XYZ.unpack_from(b,a+24),p1)
            and close(XYZ.unpack_from(b,a+64),d))


def before_class(b,start):
    # A literal class immediately before the geometry is independent of its vectors.
    for a in range(max(0,start-102),start-6):
        m = DECL.match(b,a)
        if not m or m.end()!=start or m[1][0]!=len(m[2]) or not m[2].endswith(b'AxisData_c'):
            continue
        return a,m[2].decode()


def main(root,maps,out):
    counts = Counter()
    releases = defaultdict(Counter)
    axis_classes = Counter()
    verified_files = set()
    verified_streams = set()
    rows = []
    for f in inputs(root,maps):
        digest,code = f['sha'][:8],f['version']
        s0 = {s['type']:s for s in f['streams']}
        key = s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        if key is None:
            continue
        axis = {}
        for s in f['streams']:
            if s['type']!='Config-N-LWDATA':
                continue
            records = list(lightweight_axes(s['data']))
            if records:
                axis[s['name'].removesuffix('-LWDATA')] = records
        if not axis:
            continue
        names = {(int(x.get('id')),x.get('Name')) for x in xml(key) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            records = axis.get(s['name'].removesuffix('-ResolvedFeatures'))
            if not records:
                continue
            b = s['data']
            try:
                ns = [(a,z,v,n) for a,z,v,n in candidates(b,features_tag(b)) if (v,n) in names]
            except BAD:
                continue
            by_name = defaultdict(list)
            for j,(_,_,ident,name) in enumerate(ns):
                by_name[ident,name].append(j)
            for ident,name,p0,p1,point,d,mid in records:
                counts['checkedLightweightAxes'] += 1
                if len(by_name[ident,name])!=1:
                    continue
                j, = by_name[ident,name]
                head,after,_,_ = ns[j]
                stop = ns[j+1][0] if j+1<len(ns) else len(b)
                counts['matchingFeatureIdentity'] += 1
                found = [a for a in range(after,min(stop,after+20000)-111)
                         if axis_test(b,a,p0,p1,d)]
                if len(found)!=1:
                    continue
                a, = found
                counts['startEndDirectionMatch'] += 1
                counts['startEndDirectionExactlyEqual'] += (
                    XYZ.unpack_from(b,a)==p0 and XYZ.unpack_from(b,a+24)==p1
                    and XYZ.unpack_from(b,a+64)==d)
                counts['nonPrincipalDirections'] += sum(abs(v)>1e-6 for v in d)>1
                counts['literalAxisFeatureDeclaration'] += b[head-len(TAG):head]==TAG
                local = XYZ.unpack_from(b,a+88)
                u0,u1 = struct.unpack_from('<2d',b,a+48)
                x0,x1 = dot(diff(local,p0),d),dot(diff(p1,local),d)
                expected = tuple(x+y*x0 for x,y in zip(p0,d))
                if not close(local,expected) or not close((u0,u1),(x0,x1)):
                    continue
                counts['checkedSignedSpans'] += 1
                counts['originEqualsLightweightPoint'] += close(local,point)
                counts['originEqualsAxisMidpoint'] += close(local,mid)
                counts['negativeSpanProvesSignedValue'] += u0 < -TOL or u1 < -TOL
                counts['spansReversedControl'] += close((u0,u1),(x1,x0))
                counts['shiftedEndpointControl'] += sum(
                    a+h>=after and a+h+112<=stop and axis_test(b,a+h,p0,p1,d)
                    for h in (-2,2))
                releases[code]['verified'] += 1
                verified_files.add(digest)
                verified_streams.add((digest,s['id']))
                fields = []
                if cls := before_class(b,a):
                    p,n = cls
                    axis_classes[n] += 1
                    fields.append([p,a,'axisDataDeclaration'])
                fields += [[a,a+24,'startXYZ'],[a+24,a+48,'endXYZ'],
                           [a+48,a+56,'startToOriginMetres'],[a+56,a+64,'originToEndMetres'],
                           [a+64,a+88,'directionXYZ'],[a+88,a+112,'originXYZ']]
                rows.append([digest,s['id'],fields])
    counts['verifiedFiles'] = len(verified_files)
    counts['verifiedStreams'] = len(verified_streams)
    rows.sort(key=lambda r:(r[0],r[1],r[2][0][0]))
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,classes=axis_classes,byRelease=releases,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.out)
