"""EXP-614. Find unit and face-reference layouts in VisualStates."""
import argparse
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,302,368)]
from arrays import inputs
from component_face_spans import FACE, has_face_prefix, width
from visual_state_keys import declaration, views

WRAPPERS = {declaration('moCompFace_c'): 'face',
            declaration('moCompSolidBody_c'): 'solidBody'}
UNIT = declaration('moUnitComponent_c')
SHORT_UNIT = b'\x05\x80'


def block(b,a,code,role):
    if b.startswith(UNIT,a):
        start = a+len(UNIT)
        literal = True
    elif b.startswith(SHORT_UNIT,a) and b.find(UNIT,0,a)>=0:
        start = a+2
        literal = False
    else:
        return
    u = start+width(code)
    z = u+int(role=='face')
    if not b.startswith(FACE,z) or not has_face_prefix(b,z):
        return
    if role=='face' and b[u]!=0:
        return
    if code>=11000 and b[start+43:start+59]!=b'\xff'*16:
        return
    return start,u,z,literal


def main(root,maps,out):
    counts = Counter()
    by_release = defaultdict(Counter)
    fields_count = Counter()
    rows = []
    for f in inputs(root,maps):
        code,digest = f['version'],f['sha']
        if code<4400:
            continue
        for s in f['streams']:
            i = s['id']
            for j,b in views(s):
                counts['expandedSections' if j is not None else 'directStreams'] += 1
                ranges = []
                for tag,role in WRAPPERS.items():
                    for m in re.finditer(re.escape(tag),b):
                        a,p = m.span()
                        counts[role+'LiteralCandidates'] += 1
                        verified = block(b,p,code,role)
                        if verified is None:
                            continue
                        head,unit_end,face_start,literal = verified
                        by_release[code][role] += 1
                        counts[role+'Accepted'] += 1
                        counts['expandedWrappers' if j is not None else 'directWrappers'] += 1
                        counts['literalUnitClass' if literal else 'shortUnitClass'] += 1
                        counts['shiftedFacePrefixes'] += sum(
                            b.startswith(FACE,face_start+h) and has_face_prefix(b,face_start+h)
                            for h in (-2,-1,1,2))
                        q = face_start+len(FACE)
                        left_word,right_word = struct.unpack_from('<2I',b,head+7)
                        counts[role+'UnitWordPairEqual'] += left_word==right_word
                        counts[role+'UnitWordPairNonzero'] += bool(left_word or right_word)
                        rr = [[a,p,role+'Declaration'],
                              [p,head,'unitLiteralDeclaration' if literal else 'unitShortClass'],
                              [head,head+7,'unitPrefixUnknown'],
                              [head+7,head+11,'unitFirstWordUnknown'],
                              [head+11,head+15,'unitSecondWordUnknown'],
                              [head+15,head+35,'unitBeforeTailUnknown']]
                        tail = head+35
                        if code>=11000:
                            rr += [[tail,head+43,'unitBeforeSentinelUnknown'],
                                   [head+43,head+59,'unitSixteenFFBytesUnknown']]
                            tail = head+59
                        if tail<unit_end:
                            rr.append([tail,unit_end,'unitTailUnknown'])
                        if role=='face':
                            rr.append([unit_end,face_start,'faceZeroSeparatorUnknown'])
                        rr += [[face_start,q,'faceReferenceDeclaration'],
                               [q,q+4,'referenceInitialWordUnknown'],
                               [q+4,q+8,'referenceZeroWordUnknown'],
                               [q+8,q+12,'referenceVariant'],
                               [q+12,q+20,'referenceWordsUnknown'],
                               [q+20,q+36,'referenceSentinels'],
                               [q+36,q+38,'referenceZeroSuffixUnknown']]
                        assert all(x[1]==y[0] for x,y in zip(rr,rr[1:]))
                        ranges.append(rr)
                flat = []
                for r in sorted(ranges):
                    if flat and r[0][0]<flat[-1][1]:
                        counts['overlappingWrappers'] += 1
                        continue
                    flat.extend(r)
                if flat:
                    for a,z,k in flat:
                        fields_count[k] += z-a
                    rows.append([digest,i,j,s['type'],code,flat])
    rows.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=counts,byRelease=by_release,fieldBytes=fields_count,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a = ap.parse_args()
    main(a.root,a.maps,a.out)
