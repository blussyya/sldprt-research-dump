"""Check the copied CMgr header detail and stamp after the retained clock."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

from fixtures import inputs

root, maps, scripts, clocks, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(scripts.resolve() / 'EXP191'))
from manager import headers, manager, string

marker = bytes.fromhex('ff fe ff')
scopes = defaultdict(list)
with lzma.open(clocks, 'rt') as fh:
    for sha, stream, code, cfg, order, _, _, at, *_ in json.load(fh):
        scopes[sha, stream].append((code, cfg, order, at))

proof = []
counts = Counter()
versions = defaultdict(Counter)
for f in inputs(root, maps):
    streams = {s['type']: s for s in f['streams']}
    cmgr = streams.get('CMgr')
    if not cmgr:
        continue
    source = scopes.get((f['sha'][:8], cmgr['id']), ())
    if not source:
        continue
    b = cmgr['data']
    hdr = streams['CMgrHdr2']['data']
    indexes = {row[4]: row for row in headers(hdr, f['version'])[0]}
    named = {row[3] for row in manager(b)}
    for code, cfg, _, clock in source:
        assert code == f['version'] and cfg in indexes and cfg in named
        counts['checkedClockRows'] += 1
        p = clock + 10
        if not b.startswith(marker, p):
            p += 8
        if not b.startswith(marker, p):
            continue
        a, first = string(b, p)
        if first or b[a:a+4] != b'\xff' * 4 or not b.startswith(marker, a+8):
            continue
        start = a + 8
        q, second = string(b, start)
        if q + 12 > len(b):
            continue
        offset = q + 4
        word, = struct.unpack_from('<I', b, offset)
        h = indexes[cfg]
        stop, _ = string(hdr, h[0]+4)
        stop, _ = string(hdr, stop+8)
        stop, _ = string(hdr, stop+8)
        stop, detail = string(hdr, stop)
        assert stop == h[1]
        stamp_match = word == h[5]
        detail_match = second == detail
        is_unique = len(indexes) > 1 and sum(row[5] == h[5] for row in indexes.values()) == 1
        report = dict(file=f['sha'], stream=cmgr['id'], code=code, stampAt=offset,
                      detailStart=start, detailEnd=q, stampMatches=stamp_match,
                      detailMatches=detail_match, detailNonempty=bool(second),
                      stampDistinguishesSibling=is_unique)
        proof.append(report)
        counts['scoped'] += 1
        counts['nonzeroStamp'] += word != 0
        counts['stampMatches'] += stamp_match
        counts['detailMatches'] += detail_match
        counts['detailNonempty'] += bool(second)
        counts['detailNonemptyBytes'] += (q-start) if second else 0
        counts['stampDistinguishesSibling'] += is_unique
        counts['multiConfig'] += len(indexes) > 1
        versions[code]['scoped'] += 1
        for dx in (-4, -2, 2, 4):
            counts[f'shift{dx:+}'] += struct.unpack_from('<I', b, offset+dx)[0] == h[5]

proof.sort(key=lambda row: (row['file'], row['stream'], row['stampAt']))
output.write_text(json.dumps(dict(counts=counts, byCode=versions, rows=proof),
                             separators=(',', ':'))+'\n')
