"""EXP-626. Check the plane reference after feature-axis geometry."""
import argparse
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,191,203,268,302,620,622)]
from arrays import inputs, u16, u32
from component_face_spans import width
from cylinder_axis_sources import axis_ends
from feature_nodes import xml
from manager import string
from reference_axis_spans import XYZ, diff, dot, close
from topology_naming_rows import indexed_seconds

PLANE = b'moPlaneRef_w'
TAG = struct.pack('<3H',65535,1,len(PLANE))+PLANE
TYP = b'\xff\xfe\xff\x0c'+'moRefPlane_c'.encode('utf-16le')
TOL = 1e-9
ERRORS = (AssertionError,IndexError,KeyError,struct.error,UnicodeError,ValueError)


def planes(b):
    for m in re.finditer(re.escape(TYP),b):
        try:
            q,name = string(b,m.end())
            ident = u32(b,q)
            vals = struct.unpack_from('<25d',b,q+12)
        except ERRORS:
            continue
        origin,normal = vals[:3],vals[3:6]
        rot = vals[16:25]
        if abs(math.hypot(*normal)-1)>TOL or not close(normal,rot[2::3]):
            continue
        if not all(abs(dot(rot[i::3],rot[j::3])-int(i==j))<=TOL for i in range(3) for j in range(3)):
            continue
        yield ident,name,origin,normal


def plane_link(b,p,w,code,axes,checked):
    if p<0 or p+12+w>len(b):
        return
    if not (0x8000<=u16(b,p)<65535 and 0x8000<=u16(b,p+2)<65535):
        return
    if b[p+4:p+6]!=b'\x02\0' or (code>=11000 and b[p+47:p+63]!=b'\xff'*16):
        return
    k,t = struct.unpack_from('<2I',b,p+4+w)
    if k not in checked:
        return
    origin,normal = checked[k]
    if all(abs(dot(diff(q,origin),normal))<=TOL for q in axes):
        return k,t


def main(root,maps,ax,counts,out):
    wants = axis_ends(ax,counts)
    stats = Counter()
    by_code = defaultdict(Counter)
    source_widths = Counter()
    reused = Counter()
    seen = set()
    records = []
    for f in inputs(root,maps):
        d,code = f['sha'][:8],f['version']
        all_streams = {s['name']:s for s in f['streams']}
        keywords = next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if keywords is None:
            continue
        key = {(int(v.get('id')),v.get('Name')) for v in xml(keywords) if v.get('Name') and v.get('id')}
        for s in f['streams']:
            i = s['id']
            if (d,i) not in wants or s['type']!='Config-N-ResolvedFeatures':
                continue
            lw = all_streams.get(s['name'].removesuffix('-ResolvedFeatures')+'-LWDATA')
            if lw is None:
                continue
            indexed = {k:(o,v) for k,n,o,v in planes(lw['data']) if (k,n) in key}
            if not indexed:
                continue
            b = s['data']
            try:
                times = indexed_seconds(b,code,key)
            except ERRORS:
                times = {}
            touched = set()
            for a in sorted(wants[d,i]):
                stats['axisGeometryCandidates'] += 1
                if a+2>len(b):
                    continue
                literal = b.startswith(TAG,a)
                short = not literal and 0x8000<=u16(b,a)<65535 and b.find(TAG,0,a)>=0
                if not literal and not short:
                    continue
                stats['literalCandidates' if literal else 'shortCandidates'] += 1
                p = a+(len(TAG) if literal else 2)
                w = width(code)
                axis = XYZ.unpack_from(b,a-112),XYZ.unpack_from(b,a-88)
                found = plane_link(b,p,w,code,axis,indexed)
                if not found:
                    continue
                ident,t = found
                stats['planeSourcesVerified'] += 1
                stats['matchedLiteral' if literal else 'matchedShort'] += 1
                clock = times.get(ident,())
                same_clock = t in clock
                stats['sourceSecondWithFeatureClock'] += bool(clock)
                stats['sourceSecondMatchesFeatureNode'] += same_clock
                stats['sourceWordInUnixSecondRange'] += 700_000_000<=t<=2_000_000_000
                stats['shiftedSourceMatches'] += sum(bool(plane_link(b,p+k,w,code,axis,indexed))
                                                       for k in (-2,2))
                by_code[code]['checked'] += 1
                source_widths[w] += 1
                seen.add(d)
                if not literal:
                    touched.add(u16(b,a))
                h = p+4
                q = h+w
                fields = [[a,p,'literalPlaneReference' if literal else 'shortPlaneClass'],
                          [p,p+2,'outerComponentTag'],[p+2,h,'innerComponentTag'],
                          [h,h+2,'componentInitialWordUnknown']]
                if code>=11000:
                    fields += [[h+2,h+43,'componentFieldsUnknown'],
                               [h+43,h+59,'componentSixteenFFBytesUnknown'],
                               [h+59,q,'componentTailUnknown']]
                else:
                    fields.append([h+2,q,'componentFieldsUnknown'])
                fields += [[q,q+4,'planeFeatureId'],
                           [q+4,q+8,'sourceSavedSecond' if same_clock else 'sourceWordUnknown']]
                records.append([d,i,fields])
            if touched:
                reused[len(touched)] += 1
    records.sort(key=lambda row:(row[0],row[1],row[2][0][0]))
    raw = (json.dumps(records,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(lzma.compress(raw))
    stats['verifiedFiles'] = len(seen)
    print(json.dumps(dict(counts=stats,byRelease=by_code,unitBodyWidths=source_widths,
                          uniqueShortTagsPerStream=reused,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps','axes','counts'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.axes,a.counts,a.out)
