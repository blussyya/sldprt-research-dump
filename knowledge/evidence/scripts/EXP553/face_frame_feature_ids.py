"""EXP-553. Compare the trailing face frame to independent feature indices."""
import hashlib
import json
import lzma
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import body, candidates, clock, features_tag

ERROR = (AssertionError,IndexError,UnicodeError,struct.error,ValueError)
I = struct.Struct('<I')
HI = struct.Struct('<HII')


def keyword_ids(s):
    raw = s['data']
    if s['type'].endswith('__ZLB'):
        raw = b''.join(zlib.decompress(raw[a+8:z]) for part in s['parts']
                       for a,z,*_ in part['chunks'])
    start = raw.find(b'<')
    if not 0 <= start <= 1 or b'<!DOCTYPE' in raw:
        return set()
    try:
        tree = ET.fromstring(raw[start:])
        return {int(e.attrib['id']) for e in tree.iter()
                if e.tag not in ('Keywords','Configuration') and 'Name' in e.attrib and 'id' in e.attrib}
    except (ET.ParseError, ValueError):
        return set()


def indices(f):
    nodes = defaultdict(set)
    doc = set()
    for s in f['streams']:
        if s['type'].startswith('KeyWords'):
            doc.update(keyword_ids(s))
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b = s['data']
        try:
            group = list(candidates(b,features_tag(b)))
        except ERROR:
            continue
        for (_,p,ident,_),stop in zip(group,[r[0] for r in group[1:]]+[len(b)]):
            times = nodes[ident]
            try:
                q,_ = body(b,p,stop,f['version'])
                if q:
                    times.add(clock(b,q[2]+46))
            except ERROR:
                pass
    return nodes,doc


def main():
    root,maps,report,out = map(Path,sys.argv[1:])
    r = json.loads(report.read_text())
    spans = defaultdict(list)
    matched = {}
    for d,i,kind,a,z,w in r['rows']:
        if kind == 'trailer':
            spans[d,i].append((a,z,w))
    counts = Counter()
    files = Counter()
    width = Counter()
    for f in inputs(root,maps):
        d = f['sha'][:8]
        pending = [(s,spans.pop((d,s['id']))) for s in f['streams'] if (d,s['id']) in spans]
        if not pending:
            continue
        events, doc = indices(f)
        for s,rows in pending:
            b = s['data']
            for a,z,w in rows:
                slot,word,ident = HI.unpack_from(b,a+24)
                rf, xml = ident in events, ident in doc
                counts['trailers'] += 1
                counts['resolvedFeaturesId'] += rf
                counts['resolvedFeaturesIdPlusOne'] += (ident+1) in events
                counts['keywordsId'] += xml
                counts['keywordsIdPlusOne'] += (ident+1) in doc
                counts['bothIdIndices'] += rf and xml
                counts['shiftedIdTwoBytes'] += I.unpack_from(b,a+32)[0] in doc
                counts['secondaryWordIsClock'] += word in events.get(ident, ())
                width[w] += 1
                files[d] += 1
                matched[d,s['id'],a] = rf and xml
    assert not spans
    rows = []
    for d,i,k,a,z,v in r['rows']:
        rows.append([d,i,k,a,z,v] if k == 'bounds' else [d,i,k,a,z,v,matched[d,i,a]])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(bySaveCode=r['counts'], trailerChecks=counts, trailerWidths=width,
                          trailerParts=len(files), rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
