import argparse
import collections
import json
import lzma
import struct
from pathlib import Path

from freeze_pairs import git, sha


def binary_stl(b):
    assert len(b) >= 84
    n, = struct.unpack_from('<I', b, 80)
    assert len(b) == 84 + 50*n
    header, payload = b[:80], b[80:]
    normals, vertices, attributes = [], [], []
    for i in range(n):
        start = 84 + 50*i
        normals.append(b[start:start+12]); vertices.append(b[start+12:start+48])
        attributes.append(b[start+48:start+50])
    return {'sha': sha(b), 'header': sha(header), 'payload': sha(payload), 'facets': n,
            'byteCount': len(b), 'orderedNormals': sha(b''.join(normals)),
            'orderedVertices': sha(b''.join(vertices)), 'orderedAttributes': sha(b''.join(attributes)),
            'normalComponents': tuple(struct.unpack('<III', v) for v in normals), 'vertices': vertices}


def score_vertices(left, right):
    def norm(values, unordered, bins=None):
        def key(v):
            pts = tuple(v[i:i+12] for i in range(0, 36, 12))
            if bins is not None:
                # Coordinates are millimetres; this is a bin comparison, not a distance bound.
                pts = tuple(tuple(round(x*bins) for x in struct.unpack('<fff', p)) for p in pts)
            if unordered:
                return tuple(sorted(pts))
            return min(pts[i:] + pts[:i] for i in range(3))
        return collections.Counter(key(v) for v in values)
    return {'exactInOrder': left == right,
            'sameOrientedMultiset': norm(left, False) == norm(right, False),
            'sameUnorientedMultiset': norm(left, True) == norm(right, True),
            'unorientedFacetIntersectionAt1nmBins': sum((norm(left, True, 1_000_000) &
                                                         norm(right, True, 1_000_000)).values())}


def add_pair(a, a_native, b, b_native):
    p, q = a_native.get('quad'), b_native.get('quad')
    s, t = a_native.get('sphere'), b_native.get('sphere')
    diff = [(x, y) for left, right in zip(a['normalComponents'], b['normalComponents'])
            for x, y in zip(left, right) if x != y]
    return {'nativeQuadKeysAgree': {k: p[k] == q[k] for k in p} if p and q else None,
            'nativeSphereKeysAgree': {k: s[k] == t[k] for k in s} if s and t else None,
            'fullStl': a['sha'] == b['sha'], 'stlPayload': a['payload'] == b['payload'],
            'stlHeaders': a['header'] == b['header'], 'triangles': [a['facets'], b['facets']],
            'vertexComparison': score_vertices(a['vertices'], b['vertices']),
            'orderedAttributeBits': a['orderedAttributes'] == b['orderedAttributes'],
            'comparedNormalRecords': min(a['facets'], b['facets']), 'differingNormalComponents': len(diff),
            'diffNormalComponentsOnlyZeroSign': bool(diff) and all({x,y} == {0, 0x80000000} for x,y in diff)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('root', type=Path); p.add_argument('history', type=Path)
    p.add_argument('freeze', type=Path); p.add_argument('native', type=Path)
    p.add_argument('active_body_proof', type=Path)
    p.add_argument('mirrors', type=Path, nargs='*')
    a = p.parse_args()
    f = json.loads(a.freeze.read_bytes()); n = {r['source']: r for r in json.loads(a.native.read_bytes())}
    no_display = {r['sha']: r['cohort'] for r in json.load(lzma.open(a.active_body_proof))['comparison']
                  if r['withoutReadableDisplay']}
    copies = checked_blobs = 0
    group_by_source = {}; verified_output_rows = []; pairs = {}; seen_assets = set()
    for i, (scope, directory, part, source_size, stl_size, rev, build, cfg) in enumerate(f['records']):
        rel = Path(scope) / directory
        raw = (a.root / rel / 'model.STL').read_bytes()
        assert len(raw) == stl_size; out = binary_stl(raw)
        for k, base in enumerate(a.mirrors):
            assert f['mirrorSourcesSizes'][k][i] == [part, source_size, stl_size]
            assert sha((base / rel / 'model.STL').read_bytes()) == out['sha']
            copies += 1
        historical = f['history']['matchingSourceOutputBlobIds'].get(part, [])
        seen = group_by_source.setdefault(part, set())
        seen.add(out['sha'])
        for blob in historical:
            prior = git(a.history, 'cat-file', 'blob', blob)
            checked_blobs += 1
            seen.add(sha(prior)); seen_assets.add(blob)
        short = f'{scope.rsplit("/", 1)[-1]}/{directory.split("_")[0]}'
        verified_output_rows.append({'id': short, 'part': part, 'build': build,
            'revision': rev, 'documentedConfiguration': cfg, 'bytes': out['byteCount'],
            'facets': out['facets'], 'hash': out['sha'], 'payload': out['payload'],
            'orderedVertices': out['orderedVertices'], 'savedTriangles': n[part]['savedTriangles']})
        pairs[short] = (out, n[part])
    bridges = [(f'SW{v}', case) for v,case in (s.split('/') for s in f['documentedUpgrade'])]
    left, right = [pairs['/'.join(v)] for v in bridges]
    result = {'frozenPairSha': sha(a.freeze.read_bytes()), 'nativeSha': sha(a.native.read_bytes()),
              'verifiedOutputs': verified_output_rows,
              'distinctSourceHashes': len(group_by_source),
              'samplesWithMultipleStlDigests': sorted(k for k, v in group_by_source.items() if len(v)>1),
              'matchesAcrossMirrors': copies, 'historyShowsSameSource': checked_blobs,
              'distinctHistoricalBlobsAcrossAllParts': len(seen_assets),
              'pairedWithReadableDisplay': sum(r['savedTriangles'] > 0 for r in n.values()),
              'controlledPartShaOverlapWithNoDisplay': {k:v for k,v in sorted(no_display.items()) if k in n},
              'noDisplayCounts': dict(collections.Counter(no_display.values())),
              'documentedUpgrade': add_pair(*left,*right), 'additionalControls': {}}
    controls = (('SW2011/C13','SW2022/C13'), ('SW2011/C14','SW2022/C14'),
                ('SW2011/C13','SW2011/C25'))
    for a_key, b_key in controls:
        result['additionalControls'][a_key+' vs '+b_key] = add_pair(*pairs[a_key],*pairs[b_key])
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
