"""EXP-610. Check a second environment transform after the font table."""
import argparse
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 211, 240, 242, 243, 340, 606)]
from arrays import inputs
from definition import ENV, MGR, image_transform
from display_environment import prefix
from display_lights import A, list_rows
from display_line_fonts import choices
from expanded_face_arrays import expansion
from manager import string
from old_display_settings import old_lights

KINDS = {'DisplayLists__Zip', 'DisplayLists__ZLB'}
BAD = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)
IDENTITY = (1,0,0,0,1,0,0,0,1)
ONES = struct.pack('<2I',1,1)
SMALL = struct.pack('<2I',1,3)


def rot(b,p):
    a = struct.unpack_from('<9d',b,p)
    m = (a[:3],a[3:6],a[6:])
    error = max(abs(sum(x*y for x,y in zip(v,w))-int(i==j))
                for i,v in enumerate(m) for j,w in enumerate(m))
    det = sum(m[0][k]*(m[1][(k+1)%3]*m[2][(k+2)%3]-m[1][(k+2)%3]*m[2][(k+1)%3])
              for k in range(3))
    return a, error, det


def read(root, maps, reader, target):
    stats = Counter()
    by_release = defaultdict(Counter)
    sizes = defaultdict(Counter)
    rows = []
    for f in inputs(root,maps):
        d, code = f['sha'], f['version']
        source = next((s['data'] for s in f['streams'] if s['type']=='Definition'),None)
        if source is None:
            continue
        try:
            (da,dt,dz), *_ = image_transform(source,code,[])
        except (TypeError,*BAD):
            continue
        ref = source[da-4:dz]
        nref = len(ref)
        for s in f['streams']:
            if s['type'] not in KINDS:
                continue
            for j,part in enumerate(s['parts']):
                b = expansion(s,part,reader)
                stats['sectionsChecked'] += 1
                root_decl = [a for a in (88,96) if b.startswith(ENV,a)]
                if len(root_decl) != 1:
                    continue
                try:
                    end, _ = string(b,root_decl[0]+len(ENV))
                    p = end+17
                    assert b[p-4:p+nref-4] == ref
                    fnt = b.index(MGR,p)
                    (_,_,after), = choices(b,fnt)
                    light = b.index(A,after)
                    if code <= 1950:
                        old_lights(b,light)
                    else:
                        list_rows(b,light)
                except BAD:
                    continue
                stop = light-2
                stats['independentFontAndLightBounds'] += 1
                old = code <= 1950
                extra = 1 if old else 2
                primary = b[p-4-extra:fnt]
                marker = primary[:nref+extra]
                matches = [m.start()+after for m in re.finditer(re.escape(marker),b[after:stop])]
                if len(matches) != 1:
                    by_release[code]['noUniqueCopy'] += 1
                    continue
                a, = matches
                n = prefix(primary,b[a:stop])
                if n != nref+extra+35:
                    by_release[code]['copyTailLengthDiffers'] += 1
                    continue
                if old and a != after:
                    by_release[code]['olderCopyDoesNotFollowFonts'] += 1
                    continue
                fields = []
                stats['shiftedCopyMatches'] += sum(b[a+h:a+h+len(marker)]==marker
                                                    for h in (-2,-1,1,2))
                if not old:
                    flag = b[after]
                    if flag not in (0,1) or a-after != 33+72*flag:
                        by_release[code]['leadingTransformWidthDiffers'] += 1
                        continue
                    t = after+1+72*flag
                    x, y, z, scale = struct.unpack_from('<4d',b,t)
                    if not all(math.isfinite(v) for v in (x,y,z,scale)) or not scale:
                        continue
                    stats['leadingTransformChecked'] += 1
                    stats['leadingXYZAllZero'] += (x,y,z)==(0,0,0)
                    stats['leadingScaleOne'] += scale==1
                    fields.append([after,after+1,'firstRotationPresent'])
                    if flag:
                        matrix, error, det = rot(b,after+1)
                        stats['firstHasRotation'] += 1
                        stats['firstNonIdentity'] += matrix != IDENTITY
                        stats['firstRotationOrthonormal'] += error <= 1e-8 and abs(det-1) <= 1e-8
                        stats['firstRotationSameAsRoot'] += dt!=da and b[after+1:t]==b[p:p+72]
                        if error > 1e-8 or abs(det-1) > 1e-8:
                            continue
                        fields.append([after+1,t,'firstRotation3x3'])
                    fields += [[t,t+24,'firstTranslation3'],[t+24,a,'firstTransformScale']]
                fields += [[a,a+extra,'copyPrefixUnknown'],
                           [a+extra,a+extra+3,'copyTransformPrefixUnknown'],
                           [a+extra+3,a+extra+4,'copyRotationPresent']]
                at = a+extra+4
                if dt!=da:
                    fields.append([at,at+72,'copyRotation3x3'])
                    at += 72
                end = a+n
                fields += [[at,at+24,'copyTranslation3'],[at+24,at+32,'copyTransformScale'],
                           [at+32,end,'copyTailUnknown']]
                assert end-at-32 == 35
                if b[stop-8:stop] != ONES or (not old and b[end:end+4] != b'\xff\xfe\xff\0'):
                    by_release[code]['noExpectedTailBounds'] += 1
                    continue
                at = end
                if not old:
                    fields.append([end,end+4,'emptyCString'])
                    at += 4
                if not old and b[at:at+8] == SMALL and stop-end in (64,66,70):
                    fields.append([at,at+8,'shortTailPrefixWordsUnknown'])
                    at += 8
                    stats['compactTail'] += 1
                fields += [[at,stop-8,'betweenCopyAndLightsUnknown'],
                           [stop-8,stop,'lightPrefixWordsUnknown']]
                assert all(a<z for a,z,_ in fields)
                assert all(x[1]==y[0] for x,y in zip(fields,fields[1:]))
                stats['fullyBoundedBetweenFontsAndLights'] += 1
                by_release[code]['checkedCopies'] += 1
                sizes['copyBytes'][n] += 1
                sizes['beforeCopyBytes'][a-after] += 1
                sizes['afterCopyBytes'][stop-end] += 1
                for low,high,name in fields:
                    sizes['bytesByField'][name] += high-low
                rows.append([d,s['id'],j,code,fields])
    rows.sort(key=lambda row:row[:3])
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if target:
        target.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(checks=stats,release=by_release,sizes=sizes,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps','reader'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    x = ap.parse_args()
    read(x.root,x.maps,x.reader,x.out)
