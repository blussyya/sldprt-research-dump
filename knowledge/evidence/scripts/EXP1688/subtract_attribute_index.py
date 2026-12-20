"""Subtract the separately verified EXP1687 role totals without remapping fields."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

def read(path):
    return json.loads(lzma.decompress(Path(path).read_bytes()))

baseline = read(sys.argv[1])
later = read(sys.argv[2])
role = {
    'definitionRef': (81, 'ATTRIBUTE.definition', 'p'),
    'ownerRef': (81, 'ATTRIBUTE.owner', 'p'),
    'valueRefs': (81, 'ATTRIBUTE.fields', 'p'),
    'identifierRef': (80, 'ATTRIB_DEF.identifier', 'p'),
    'definitionKindsU8': (80, 'ATTRIB_DEF.fields', 'u'),
    'literalName': (79, 'ATT_DEF_ID.string', 'c'),
    'faceName.primary.wordsBE32': (82, 'INT_VALUES.values', 'd'),
    'faceName.companion.wordsBE32': (82, 'INT_VALUES.values', 'd'),
    'lastModifier.scalarBE32': (82, 'INT_VALUES.values', 'd'),
    'membership.scalarBE32': (82, 'INT_VALUES.values', 'd'),
}
widths = {(r['type'], r['label'], r['kind']): r['remainingBytes'] for r in baseline['families']}
by_field = Counter()
for label, size in later['roles'].items():
    assert label.startswith('nativeAttribute.') and isinstance(size, int) and size > 0
    by_field[role[label.split('.', 1)[1]]] += size
total = sum(by_field.values())
assert total == 560100 == later['counts']['newAttributeBytes']
rows = []
for (t, label, kind), cut in sorted(by_field.items()):
    before = widths[(t, label, kind)]
    assert 0 < cut <= before
    rows.append([t, label, kind, before, cut, before - cut])
start = baseline['counts']['remaining']
assert start == 7228055 and start - total == 6667955
print(json.dumps({'baseline':start,'separateEXP1687':total,'afterEXP1687':start-total,
                  'fields':rows}, separators=(',', ':')))
