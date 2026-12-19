import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


SCOPES = ('test files original/controlled', 'test files new/SW2011', 'test files new/SW2022')
README = f'{SCOPES[0]}/README.md'
LOG = 'test files new/SW2022/BUILD_LOG.md'
BUILDS = ('test files new/build_results_2011.json', 'test files new/build_results.json')
SUFFIXES = ('/model.SLDPRT', '/model.STL')
REQUIRED_OPTIONS = ('deviation', 'angular tolerance', 'edge length', 'coordinate system',
                    'translation to positive space', 'image quality', 'refinement',
                    'body selection', 'stl preset')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def controlled(root):
    docs = {p: (root / p).read_bytes() for p in (README, LOG, *BUILDS)}
    original = docs[README].decode()
    assert 'rev 30.1.0' in original and 'model.stl' in original
    original_dirs = re.findall(r'^\| C\d+ \| `(C\d+_[^`]+)`', original, re.M)
    assert len(original_dirs) == 13 == len(set(original_dirs))
    pairs = []
    for directory in original_dirs:
        pairs.append((SCOPES[0], directory, '30.1.0', None, None, None))
    for scope, fname, expected in zip(SCOPES[1:], BUILDS, (25, 24)):
        meta = json.loads(docs[fname]); records = meta['results']
        assert len(records) == expected
        for directory, record in records.items():
            assert record['status'] == 'built'
            assert record['configuration_names'] == ['Default']
            sizes = [record['exports'][name] for name in ('model.SLDPRT', 'model.STL')]
            assert all(row['success'] for row in sizes)
            pairs.append((scope, directory, meta['solidworks_revision'],
                          meta['solidworks_current_build'], 'Default', [r['size'] for r in sizes]))
    for key in REQUIRED_OPTIONS:
        assert not any(key in docs[p].decode().lower() for p in docs), key
    return docs, sorted(pairs)


def force_source_pair(root, row):
    scope, directory, app_revision, build, cfg, sizes = row
    folder = root / scope / directory
    sld = folder / 'model.SLDPRT'; stl = folder / 'model.STL'
    assert sld.is_file() and stl.is_file()
    if sizes is not None:
        assert [sld.stat().st_size, stl.stat().st_size] == sizes
    source = sha(sld.read_bytes())
    return [scope, directory, source, sld.stat().st_size, stl.stat().st_size, app_revision, build, cfg]


def ancestors(repo, pairs):
    selectors = (*SCOPES, *BUILDS)
    head = git(repo, 'rev-parse', 'HEAD').decode().strip()
    commits = sorted(set([head, *git(repo, 'log', '--full-history', '--format=%H', 'HEAD', '--',
                                    *selectors).decode().splitlines()]))
    wanted = {f'{scope}/{directory}': digest for scope, directory, digest, *_ in pairs}
    source_ids, native_changes, snapshots, output_candidates = {}, [], [], {}
    for revision in commits:
        entries = git(repo, 'ls-tree', '-r', '-z', revision, '--', *selectors)
        files = {}
        for entry in filter(None, entries.split(b'\x00')):
            keys, path = entry.decode().split('\t', 1)
            if path.endswith(SUFFIXES):
                files[path] = keys.split()[2]
        snapshot = []
        for stem, expected in sorted(wanted.items()):
            native = files.get(stem + SUFFIXES[0]); output = files.get(stem + SUFFIXES[1])
            if native is None or output is None:
                continue
            if native not in source_ids:
                source_ids[native] = sha(git(repo, 'cat-file', 'blob', native))
            source = source_ids[native]
            if source != expected:
                native_changes.append([revision, stem, source, output])
                continue
            output_candidates.setdefault(source, set()).add(output)
            snapshot.append([source, output])
        snapshots.append([revision, len(snapshot)])
    return {'head': head, 'selectors': len(commits), 'candidatePresence': snapshots,
            'matchingSourceOutputBlobIds': {k: sorted(v) for k, v in sorted(output_candidates.items())},
            'otherNative': native_changes}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root', type=Path)
    ap.add_argument('history_repo', type=Path)
    ap.add_argument('mirrors', type=Path, nargs='*')
    a = ap.parse_args()
    docs, pair_contracts = controlled(a.root)
    main_pairs = [force_source_pair(a.root, p) for p in pair_contracts]
    other_paths = []
    for base in (a.root, *a.mirrors):
        known = {base / s / p / 'model.STL' for s, p, *_ in main_pairs}
        other_paths.append(sorted(str(p.relative_to(base)) for s in ('test files original',
                                                                    'test files new',
                                                                    'test files online')
                                  for p in (base/s).rglob('*')
                                  if p.is_file() and p.suffix.lower() == '.stl' and p not in known))
    mirrors = [[force_source_pair(root, p)[2:5] for p in pair_contracts] for root in a.mirrors]
    run = {'documentShas': {k: sha(v) for k, v in docs.items()}, 'records': main_pairs,
           'history': ancestors(a.history_repo, main_pairs), 'otherFixtureSTLs': other_paths,
           'mirrorSourcesSizes': mirrors}
    build = json.loads(docs[BUILDS[-1]])['results']
    bridge = {k: v for k,v in build.items() if 'source' in v}
    assert set(bridge) == {'C23_cube_sw2011_to_2022'}
    row = bridge['C23_cube_sw2011_to_2022']
    assert 'C22_cube_sw2011_native' in row['source'] and 'geometry was not rebuilt' in row['construction']
    run['documentedUpgrade'] = ['2011/C22','2022/C23']
    print(json.dumps(run, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
