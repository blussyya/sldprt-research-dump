"""EXP-618. Check document and feature identities in visual topology names."""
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
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,191,203,368,562)]
from arrays import inputs, u16
from feature_nodes import xml
from manager import headers, string
from naming_frames import LINK, anchor_links
from visual_state_keys import declaration, views

FR = declaration('moFR_c')
DOC = declaration('moExtObject_c')
STR = declaration('moCStringHandle_c')
WIDE = b'\xff\xfe\xff'
DECL = re.compile(rb'\xff\xff\x01\x00([\x04-\x70])\x00')
BAD = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def cstring(b,a):
    if not b.startswith(WIDE,a):
        return
    try:
        z,v = string(b,a)
    except BAD:
        return
    if not v or v.isprintable():
        return z,v


def independent_feature_pairs(f,ids):
    pairs = set()
    for s in f['streams']:
        if s['type'] not in ('Config-N','Config-N-ResolvedFeatures'):
            continue
        b = s['data']
        names, direct = anchor_links(b,ids)
        pairs.update(pair for v in names.values() for pair in v)
        pairs.update(LINK.unpack_from(b,p)[2:] for p in direct)
    return pairs


def main(root,maps,out):
    count = Counter()
    by_code = defaultdict(Counter)
    rows = []
    for f in inputs(root,maps):
        digest,code = f['sha'],f['version']
        s0 = {s['type']:s for s in f['streams']}
        key = s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        if key is None:
            continue
        ids = {int(x.get('id')) for x in xml(key) if x.get('id') and x.get('Name')}
        cfg = set()
        try:
            cfg.update(row[6] for row in headers(s0['CMgrHdr2']['data'],3400 if code==3800 else code)[0])
        except BAD:
            pass
        pairs = independent_feature_pairs(f,ids)
        for s in f['streams']:
            for j,b in views(s):
                i = s['id']
                for m in re.finditer(re.escape(FR+DOC+STR),b):
                    a,h = m.span()
                    ext = a+len(FR)
                    handle = ext+len(DOC)
                    count['literalFeatureDocumentHandles'] += 1
                    if not (first := cstring(b,h)):
                        continue
                    p, _ = first
                    if p+2>len(b) or not 0x8000<=u16(b,p)<65535:
                        continue
                    if not (second := cstring(b,p+2)):
                        continue
                    q, _ = second
                    count['twoHandleStrings'] += 1
                    bound = min(len(b),q+2048)
                    candidates = []
                    for n in re.finditer(re.escape(WIDE),b[q+7:bound]):
                        x = n.start()+q+7
                        if not (got := cstring(b,x)):
                            continue
                        z,name = got
                        if name not in cfg or z+20>bound:
                            continue
                        head = z+12
                        if struct.unpack_from('<2I',b,head) in pairs:
                            candidates.append((x,z,head))
                    # Later objects can contain a second valid feature pair.
                    end = bound
                    for mark in DECL.finditer(b[q+7:bound]):
                        n = q+7+mark.end()
                        body = b[n:n+mark[1][0]]
                        if re.fullmatch(rb'[A-Za-z][A-Za-z0-9_]*',body):
                            end = n-6
                            break
                    checked = [v for v in candidates if v[2]+8<=end]
                    count['laterClassRemovedAmbiguity'] += len(candidates)>1 and len(checked)==1
                    if len(checked)!=1:
                        count['missingOrAmbiguousConfigurationAndFeature'] += 1
                        continue
                    candidates = checked
                    x,z,head = candidates[0]
                    count['matchedConfigurationAndFeature'] += 1
                    count['expanded' if j is not None else 'direct'] += 1
                    for dz in (-2,2):
                        count['shiftedIdentityMatches'] += head+dz+8<=len(b) and struct.unpack_from('<2I',b,head+dz) in pairs
                        other = cstring(b,x+dz)
                        count['shiftedConfigurationMatches'] += bool(other and other[1] in cfg)
                    by_code[code]['documentNamesAndIdentities'] += 1
                    by_code[code]['unknownBeforeConfigBytes'] += x-q
                    fields = [[a,ext,'featureReferenceDeclaration'],
                              [ext,handle,'externalDocumentDeclaration'],
                              [handle,h,'literalStringHandle'],
                              [h,p,'firstDocumentCString'],
                              [p,p+2,'shortStringHandle'],
                              [p+2,q,'secondDocumentCString'],
                              [q,x,'beforeConfigurationUnknown'],
                              [x,z,'configurationName'],
                              [z,head,'afterConfigurationUnknown'],
                              [head,head+4,'featureId'],
                              [head+4,head+8,'featureSavedSecond']]
                    assert all(a<z for a,z,_ in fields)
                    rows.append([digest,s['id'],j,s['type'],code,fields])
    rows.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2],r[-1][0][0]))
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=count,byCode=by_code,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for key in ('root','maps'):
        ap.add_argument(key,type=Path)
    ap.add_argument('--out',type=Path)
    a = ap.parse_args()
    main(a.root,a.maps,a.out)
