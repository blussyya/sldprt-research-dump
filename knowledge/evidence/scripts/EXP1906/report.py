from collections import Counter
import json
import lzma
import sys

for source in sys.argv[1:]:
    with lzma.open(source, 'rt') as f:
        rows = json.load(f)
    hits = [x for row in rows for x in row['accepted']]
    refusals = [x for row in rows for x in row['withheld']]
    missing = sum(len(row.get('missing', [])) for row in rows)
    assert len(rows) == len({(row['h'], row['stream'], row['frame']) for row in rows})
    print(json.dumps({
        'frames': len(rows),
        'files': len({row['h'] for row in rows}),
        'versions': sorted({row['code'] for row in rows}),
        'accepted': len(hits),
        'refusals': Counter(x[5] for x in refusals),
        'bytes': sum(x[1]-x[0] for x in hits+refusals),
        'literal_nulls': sum(x[3] == 0 for x in refusals),
        'absent': missing,
        'scoped_refusals': sum(x[6][1] for x in refusals),
        'full_record_shifts': 4*(len(hits)+len(refusals)),
    }, sort_keys=True))
