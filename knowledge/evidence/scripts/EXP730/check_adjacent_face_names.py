from collections import Counter
import json
import math
import sys
from pathlib import Path

TOLERANCE = 1e-9


def read(path):
    return json.loads(Path(path).read_text())


def near(a, b):
    return math.hypot(*(x - y for x, y in zip(a, b))) <= TOLERANCE


def unique(points):
    out = []
    for point in points:
        if not any(near(point, prior) for prior in out):
            out.append(point)
    return out


def equal_points(a, b):
    return len(a) == len(b) and all(sum(near(x, y) for y in b) == 1 for x in a)


def earlier_roles(profile_record, prior_stages):
    profile, extrusion = profile_record
    assert extrusion[8][0][2] == profile[1]
    sketch = profile[10]
    assert sketch['planeFeature'] == 3
    rotation = sketch['rotation']
    offset = sketch.get('offset') or [0, 0, 0]
    coordinates = [tuple(rotation[k][0] * x + rotation[k][1] * y + offset[k]
                         for k in (0, 2)) for _, x, y in sketch['points']]
    region = [(p, u, v) for ident, u, v, p in sketch['lines']
              if ident > 0 and p in sketch['chain'][0]]
    footprint = unique(coordinates[q] for _, u, v in region for q in (u, v))
    roles = {}
    for _, _, _, faces in prior_stages:
        for pointer, _, normal, origin, points, _ in faces:
            xz = unique((x, z) for x, _, z in points)
            if abs(abs(normal[1]) - 1) <= TOLERANCE:
                if not equal_points(xz, footprint):
                    continue
                value = (True, int(abs(origin[1] - offset[1]) > TOLERANCE))
            else:
                candidates = [p for p, u, v in region
                              if equal_points(xz, [coordinates[u], coordinates[v]])]
                if len(candidates) != 1:
                    continue
                value = (False, candidates[0])
            assert pointer not in roles or roles[pointer] == value
            roles[pointer] = value
    return roles


profiles = {(q[0], q[1], q[12][1][2]): q[12] for q in read(sys.argv[2])['vertices']}
count = Counter()
out = []
for digest, layout, code, at, current, primary, records, stages, candidates in read(sys.argv[1])['rows']:
    owners = {q[3] for q in records}
    assert len(owners) == 1
    owner = owners.pop()
    wanted = {(q[2] == '@shortChooserFirst', q[5]) for q in records}
    assert len(wanted) == 4
    assert {(q[2] == '@shortChooserFirst', q[7]) for q in records} == {(True, 0), (False, None)}
    swapped = {(not is_cap, p) for is_cap, p in wanted}
    shifted = {(is_cap, p if is_cap else p + 1) for is_cap, p in wanted}
    roles = earlier_roles(profiles[digest, code, owner], stages)
    exact = set()
    replay = []
    for phase, stage_id, pointer, native_id, bodies in candidates:
        for _, neighbors in bodies:
            actual = {roles[v] for _, _, older in neighbors for v in older if v in roles}
            hit = len(neighbors) == 4 and wanted == actual
            count['stageCandidates'] += 1
            count['possibleNamedRoleSets'] += bool(actual)
            count['expectedRoleMatches'] += hit
            count['swappedRoleMatches'] += swapped == actual and len(neighbors) == 4
            count['shiftedLineNumberMatches'] += shifted == actual and len(neighbors) == 4
            if hit:
                exact.add(pointer)
            replay.append([phase, stage_id, pointer, native_id,
                           [[index, nid, sorted(roles[v] for v in old if v in roles)]
                            for index, nid, old in neighbors], hit])
    count['scopes'] += 1
    count['narrowedToOnePointer' if len(exact) == 1 else 'stillTwoPointers' if exact else 'noExact'] += 1
    out.append([digest, layout, code, at, current, primary, owner, sorted(wanted), sorted(exact), replay])

print(json.dumps({'counts': count, 'rows': sorted(out)}, indent=2, sort_keys=True))
