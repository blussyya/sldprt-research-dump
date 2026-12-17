"""EXP-622. Verify named cylinder sources beside reference-axis geometry."""
import argparse
import hashlib
import json
import lzma
import re
import struct
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,203,268,562,567)]
from arrays import inputs,u16
from feature_nodes import candidates,features_tag,xml
from naming_frames import LINK,anchor_links
from standalone_topology_prefixes import fields as reference_fields, prefix
from topology_naming_rows import indexed_seconds,naming

CLASS = b'moCylinderRef_w'
TAG = struct.pack('<3H',65535,1,len(CLASS))+CLASS
ERRORS = (AssertionError,IndexError,KeyError,struct.error,UnicodeError,ValueError)


def axis_ends(source,counts):
    body = lzma.decompress(source.read_bytes())
    same = json.loads(counts.read_text())['rangesSHA256']
    assert hashlib.sha256(body).hexdigest() == same
    result = defaultdict(list)
    for d,i,fields in json.loads(body):
        assert fields[-1][2]=='originXYZ'
        result[d,i].append(fields[-1][1])
    return result


def main(root,maps,axes,counts,out):
    targets = axis_ends(axes,counts)
    verified_files = set()
    tested = Counter()
    by_code = defaultdict(Counter)
    relative = defaultdict(Counter)
    records = []
    for f in inputs(root,maps):
        d,code = f['sha'][:8],f['version']
        s0 = {s['type']:s for s in f['streams']}
        key = s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        if not key:
            continue
        names = {(int(v.get('id')),v.get('Name')) for v in xml(key) if v.get('Name') and v.get('id')}
        ids = {i for i,_ in names}
        for s in f['streams']:
            i = s['id']
            if s['type']!='Config-N-ResolvedFeatures' or (d,i) not in targets:
                continue
            b = s['data']
            try:
                times = indexed_seconds(b,code,names)
                nodes = [(p,k) for p,_,k,n in candidates(b,features_tag(b)) if (k,n) in names]
            except ERRORS:
                continue
            points = [p for p,_ in nodes]
            _, exact = anchor_links(b,ids)
            outside = defaultdict(list)
            for p in exact:
                outside[LINK.unpack_from(b,p)[2:]].append(p)
            previous_literal = False
            stream_tags = set()
            for a in sorted(targets[d,i]):
                tested['axisGeometryCandidates'] += 1
                j = bisect_right(points,a)-1
                left, owner = nodes[j] if j>=0 else (0,None)
                bound = points[j+1] if j+1<len(points) else len(b)
                if a+2>bound:
                    continue
                literal = b.startswith(TAG,a)
                if literal:
                    previous_literal = True
                    tested['literalCylinderReference'] += 1
                short = u16(b,a)
                if not literal and not (previous_literal and 0x8000<=short<65535):
                    continue
                x = a+(len(TAG) if literal else 2)
                options = []
                for w in (50,66):
                    p = x+w
                    if p+54>bound or not prefix(b,p):
                        continue
                    first = naming(b,p+38)
                    if not first or first[-2]==owner or first[-2] not in ids:
                        continue
                    ident,t = first[-2:]
                    feature_clock = t in times.get(ident,())
                    distant_name = any(u < left or u >= bound for u in outside[ident,t])
                    if not (feature_clock or distant_name):
                        continue
                    marker = LINK.pack(*first)
                    q0 = p+54
                    end = min(bound,p+400)
                    matches = [m.start()+q0 for m in re.finditer(re.escape(marker),b[q0:end])]
                    if len(matches)!=1:
                        continue
                    r, = matches
                    if r+12>bound:
                        continue
                    options.append((p,r,feature_clock,distant_name))
                if len(options)!=1:
                    continue
                p,r,feature_clock,distant_name = options[0]
                tested['checkedCylinderSources'] += 1
                tested['sourceClockInFeatureNode'] += feature_clock
                tested['sourceNameOutsideAxis'] += distant_name
                tested['matchedLiteral' if literal else 'matchedShort'] += 1
                tested['nextPrefixAtShift'] += sum(
                    bool(prefix(b,p+h)) and bool(naming(b,p+38+h)) for h in (-2,2))
                tested['sameCopyAtShift'] += sum(b[r+h:r+h+12]==b[r:r+12] for h in (-2,2))
                by_code[code]['checked'] += 1
                relative['topologyOffset'][p-x] += 1
                relative['copiedLinkOffset'][r-p] += 1
                rf = reference_fields(p,True)
                arr = [[a,x,'literalCylinderReference' if literal else 'shortCylinderClass'],
                       [x,p-2,'beforeTopologyUnknown'],*rf]
                if p+54<r:
                    arr.append([p+54,r,'beforeCopiedLinkUnknown'])
                arr += [[r,r+2,'copyClassTag'],[r+2,r+4,'copyDocumentSlot'],
                        [r+4,r+8,'copyFeatureId'],[r+8,r+12,'copySavedSecond']]
                assert all(z==u for (_,z,_),(u,_,_) in zip(arr,arr[1:]))
                if not literal:
                    stream_tags.add(short)
                verified_files.add(d)
                records.append([d[:8],i,arr])
            if stream_tags:
                relative['differentShortTagsInStream'][len(stream_tags)] += 1
    records.sort(key=lambda r:(r[0],r[1],r[2][0][0]))
    raw = (json.dumps(records,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(lzma.compress(raw))
    tested['verifiedFiles'] = len(verified_files)
    print(json.dumps(dict(counts=tested,byRelease=by_code,relativeOffsets=relative,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps','axes','counts'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.axes,a.counts,a.out)
