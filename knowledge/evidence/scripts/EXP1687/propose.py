"""Validate the on-demand span digests and write the sorted atlas delta."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

scope, proof = (json.loads(Path(x).read_text()) for x in sys.argv[1:3])
queries = {(q['h'], q['stream'], q['frame']): q for q in scope}
proofs = {(q['h'], q['stream'], q['frame']): q for q in proof['frames']}
assert queries.keys() == proofs.keys() and len(queries) == 289
span_count = width = 0
with TemporaryDirectory() as tmp:
    out = []
    for line in sys.stdin:
        raw = line.rstrip('\n')
        h, i, j, spans = json.loads(raw)
        key = h, i, j
        q, p = queries.pop(key), proofs.pop(key)
        assert hashlib.sha256(raw.encode()).hexdigest() == p['assignmentDigest']
        assert len(spans) == p['spans']
        at = old = n = 0
        edits = []
        for a, z, label in spans:
            assert at <= a < z <= q['bytes'] and label.startswith('nativeAttribute.')
            while q['labels'][old][1] <= a:
                old += 1
            x, y, before, *_ = q['labels'][old]
            assert x <= a < z <= y and before == 'plain'
            edits.append([a, z, label, 1687, before])
            at = z
            n += z-a
        assert p['take'] == n
        span_count += len(edits)
        width += n
        path = Path(tmp) / str(len(out))
        path.write_text(json.dumps([h[:8], i, j, edits], separators=(',', ':')))
        out.append((key, path))
    assert not queries and not proofs
    assert span_count == proof['counts']['mappedSpans'] and width == proof['counts']['newAttributeBytes']
    sys.stdout.write('[')
    for m, (_, path) in enumerate(sorted(out)):
        if m:
            sys.stdout.write(',')
        sys.stdout.write(path.read_text())
    sys.stdout.write(']\n')
