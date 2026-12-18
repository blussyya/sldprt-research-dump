from collections import defaultdict
import json
import sys
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


mode = sys.argv[1]
if mode == 'wrappers':
    replay = read(sys.argv[2])
    locations = {(r[1], r[4]) for r in replay['edgeEnds'] if r[0] == 'postIceVertexRows'}
    records = [r[:14] for r in replay['vertices'] if (r[0], r[2]) in locations]
    assert len(records) == len({(r[0], r[2]) for r in records})
    print(json.dumps({'vertices': sorted(records)}))
elif mode == 'poses':
    points = read(sys.argv[2])['rows']
    supports = defaultdict(list)
    for s in read(sys.argv[3]):
        supports[s[0], s[4]].append(s)
    owners = {r[0]: r[8][0][1] for r in read(sys.argv[4])['rows']}
    rows = []
    for point in points:
        choices = [s for s in supports[point[0], owners[point[0][:8]]]
                   if s[3] >= point[5] and s[6] <= point[4]]
        if len(choices) == 1:
            s = choices[0]
            rows.append(point[:11] + [[[s[3], s[15], *s[9:13]]]])
    print(json.dumps({'rows': sorted(rows)}))
else:
    raise ValueError('choose wrappers or poses')
