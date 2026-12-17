"""EXP-633. Check the first named face reference inside one swept body scope."""
import hashlib
import json
import lzma
import struct
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,268,302,562,567,630)]
from arrays import u16, u32
from feature_nodes import candidates, features_tag, inputs, xml
from topology_naming_rows import indexed_seconds, naming
from component_face_spans import has_face_prefix, width
from naming_frames import LINK, anchor_links
from standalone_topology_prefixes import fields, prefix, short
from feature_body_lists import ERR, SCOPE


def roots(paths):
    out = defaultdict(set)
    for path in paths:
        for sha, i, spans in json.loads(lzma.decompress(path.read_bytes())):
            tag = spans[-1]
            if tag[2] == 'solidBodyReferenceDeclaration':
                out[sha, i].add(tuple(tag[:2]))
    return out


def inspect(b, code, names, scoped, count):
    try:
        nodes = [(p, i) for p, _, i, n in candidates(b,features_tag(b)) if (i,n) in names]
        second = indexed_seconds(b,code,names)
    except ERR:
        count['nodeIndexFailed'] += len(scoped)
        return
    offsets = [p for p, _ in nodes]
    ids = {i for i, _ in names}
    positions = defaultdict(list)
    _, anchors = anchor_links(b,ids)
    for p in anchors:
        positions[LINK.unpack_from(b,p)[2:]].append(p)

    def witnesses(row, before, after):
        return row and row[-2] in ids and (
            row[-1] in second.get(row[-2],()) or
            any(t<before or t>=after for t in positions[row[-2:]]))

    for a, q in sorted(scoped):
        count['scopedHeaders'] += 1
        if b[a:q] != SCOPE or q+2 > len(b):
            continue
        j = bisect_right(offsets,a)-1
        if j<0:
            continue
        left, owner = nodes[j]
        right = offsets[j+1] if j+1<len(nodes) else len(b)
        size = width(code)
        start = q+2
        face = start+size
        p = face+2
        if (p+54>right or not short(u16(b,q)) or u16(b,start)!=2 or
                not has_face_prefix(b,face) or not prefix(b,p)):
            continue
        if size>=67 and b[start+43:start+59]!=b'\xff'*16:
            continue
        count['componentAndReference'] += 1
        count['widthMinusTwo'] += has_face_prefix(b,face-2)
        count['widthPlusTwo'] += has_face_prefix(b,face+2)
        data = naming(b,p+38)
        if not data:
            continue
        count['firstNamingShape'] += 1
        ident, t = data[-2:]
        count['idInKeywords'] += ident in ids
        count['savedSecondMatchesFeature'] += t in second.get(ident,())
        outside = [x for x in positions[ident,t] if x<left or x>=right]
        count['namingPairOutsideScopeFeature'] += bool(outside)
        count['firstWordEqualsScopeFeature'] += u32(b,p+16)==owner
        count['firstWordEqualsSourceFeature'] += u32(b,p+16)==ident
        if not witnesses(data,left,right):
            count['sourceNotConfirmed'] += 1
            continue
        count['sourceConfirmed'] += 1
        count['sourceFollowsScopeFeature'] += not any(i==ident for _,i in nodes[:j])
        count['sourceIsScopeFeature'] += ident==owner
        for step in (-2,2):
            count[f'witnessedNameShift{step}'] += bool(witnesses(naming(b,p+38+step),left,right))
        spans = [[q,start,'componentShortTag'],[start,start+2,'componentPrefixTwo']]
        if size < 67:
            spans.append([start+2,face,'componentBodyUnknown'])
        else:
            spans += [[start+2,start+43,'componentPrefixUnknown'],
                      [start+43,start+59,'componentDoubleAllOnes'],
                      [start+59,face,'componentTailUnknown']]
        yield spans+fields(p,True)


def main(root, maps, out, *headers):
    by = defaultdict(Counter)
    rows = []
    pending = roots(headers)
    for f in inputs(root,maps):
        d, code = f['sha'], f['version']
        ss = {s['type']:s for s in f['streams']}
        key = ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        if key is None:
            continue
        names = {(int(x.get('id')),x.get('Name')) for x in xml(key) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            i = s['id']
            if scoped := pending.pop((d[:8],i),None):
                for row in inspect(s['data'],code,names,scoped,by[code]):
                    rows.append([d,i,row])
    assert not pending
    raw = json.dumps(sorted(rows),separators=(',',':')).encode()
    out.write_bytes(lzma.compress(raw))
    count = Counter()
    for g in by.values():
        count.update(g)
    print(json.dumps(dict(counts=count,byCode=by,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
