"""EXP-298. Check missing naming IDs against the derived node and model."""
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP296'))
from naming_graphs import decode
from feature_nodes import candidates, features_tag, inputs, xml
from manager import string

DERIVED = 'moDerivedSurfIdRep_c'


def local(tag):
    return tag.rsplit('}', 1)[-1]


def main(root, maps, bounds):
    groups = defaultdict(list)
    for row in json.loads(gzip.decompress(bounds.read_bytes())):
        groups[row[0], row[1]].append(row)
    part_ids = {d for d, _ in groups}
    totals = Counter()
    derived_types = Counter()
    affected = []
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        if digest not in part_ids:
            continue
        source = {s['type']: s for s in f['streams']}
        keys = source.get('KeyWords', source.get('KeyWords__ZLB'))
        current = {int(x.get('id')) for x in xml(keys) if x.get('id') and x.get('Name')}
        feature = source.get('Features', source.get('Features__ZLB'))
        doc = list(xml(feature))
        models = {x.get('id'): x.get('swFileRef') for x in doc if local(x.tag) == 'swModel'}
        files = {x.get('id') for x in doc if local(x.tag) == 'swFile' and x.get('swPath')}
        ext = defaultdict(list)
        for x in doc:
            if local(x.tag) == 'swExtFeature' and x.get('swID'):
                ext[int(x.get('swID'))].append((x.get('swFeatureType'),
                                               models.get(x.get('swModelRef')) in files))
        arch = set()
        for s in f['streams']:
            if s['type'] == 'Config-N-ResolvedFeatures':
                b = s['data']
                arch.update(x[2] for x in candidates(b, features_tag(b)))
        for s in f['streams']:
            todo = groups.get((digest, s['id']), [])
            miss = Counter()
            b = s['data']
            for d, sid, v, a, _, z, roots, nodes, hits, depth in todo:
                e, text = string(b, a)
                assert e == z and v == code
                for root in decode(text):
                    kind, args = root
                    ident = args[0]
                    totals['rootIds'] += 1
                    totals['rootIdsMatchLocal'] += ident in current
                    links = ext.get(ident, [])
                    if kind == DERIVED:
                        totals['derivedRoots'] += 1
                        totals['derivedRootsWithExternalId'] += bool(links)
                        totals['derivedRootsWithExternalModelFile'] += any(r[1] for r in links)
                        for k, ok in links:
                            derived_types[k] += 1
                    stack = [(q, (kind,)) for q in args if isinstance(q, tuple)]
                    while stack:
                        (name, values), chain = stack.pop()
                        ident = values[0]
                        totals['children'] += 1
                        if ident not in current:
                            totals['childIdsMissingLocal'] += 1
                            totals['childIdsMissingLocallySeenInArchive'] += ident in arch
                            totals['childIdsMissingLocalUnderDerivedRoot'] += chain[0] == DERIVED
                            totals['childIdsMissingLocalWithExternalModelFile'] += any(r[1] for r in links)
                            miss[(chain[0], name)] += 1
                        stack.extend((q, (*chain, name)) for q in values if isinstance(q, tuple))
            if miss:
                affected.append([digest[:8], code, s['id'],
                                 [[*k, n] for k, n in sorted(miss.items())]])
    print(json.dumps(dict(totals=totals, derivedTypes=derived_types, affected=sorted(affected)),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
