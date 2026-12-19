"""Select the remaining expanded VisualStates ranges through EXP-1281."""
import importlib.util
import json
import sys
from pathlib import Path


def read_selection(base):
    spec = importlib.util.spec_from_file_location('exp1281_coverage', base/'EXP1281'/'coverage.py')
    coverage = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(coverage)
    files = coverage.read(186, 'atlas')
    sections = {(sha[:8], i, j): (code, pt[4], pt[-1])
                for sha, (code, _, _, _, streams) in files.items()
                for i, (kind, _, parts) in enumerate(streams) if kind == 'VisualStates__ZLB'
                for j, pt in enumerate(parts)}
    for n in coverage.ATLAS_DELTAS:
        for d, i, j, patch in coverage.checked(n, 'delta'):
            key = (d, i, j)
            if key in sections:
                code, size, before = sections[key]
                sections[key] = code, size, coverage.merge(before, patch, size)
    return [[*key, code, size, rows]
            for key, (code, size, rows) in sorted(sections.items())
            if any(label == 'outside' for _, _, label, *_ in rows)]


if __name__ == '__main__':
    base, out = map(Path, sys.argv[1:])
    sections = read_selection(base)
    assert sum(z-a for *_, rows in sections
               for a, z, lab, *_ in rows if lab == 'outside') == 8246
    out.write_text(json.dumps(sections, separators=(',', ':'))+'\n')
