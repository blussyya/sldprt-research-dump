"""Read numeric and operator objects at their fixed follow offsets."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP1040'))
from check_operand_headers import LHS, OP, TOKEN, WIDE, declare, net, original, string, typed_text

NUMBER = re.compile(r'^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')
VALUE = declare('moRelValue_c')
OPERATOR = set('+-*/=()^,.<>')


def witnesses(source, reference):
    refs = {(r['file'], r['stream'], r['relation']): r for r in reference['rows']}
    counts = Counter()
    gaps = Counter()
    by_code = defaultdict(Counter)
    captured = []
    for h, code, i, b, relations, _ in source:
        tags = defaultdict(set)
        checks = by_code[code]
        for n, (p, a, e, _) in enumerate(relations):
            ref = refs.get((h, i, p))
            if not ref:
                continue
            at, start, prev = ref['operator']
            assert string(b, a)[0] == e
            formula = string(b, a)[1]
            side = formula[LHS.match(formula).end() - 1:]
            tokens = list(TOKEN.finditer(side))
            stop = relations[n + 1][0] if n + 1 < len(relations) else len(b)
            checks['countOneRows'] += 1
            spans = []
            for t in tokens[1:]:
                word = t[0]
                if NUMBER.match(word):
                    role, signature = 'value', VALUE
                elif word in OPERATOR:
                    role, signature = 'operator', OP
                else:
                    checks['stopBeforeReferenceOrOther'] += 1
                    break
                addressed = prev + 16
                read = typed_text(b, addressed, stop, signature)
                assert read is not None and read[3] == word
                tag, txt, end, _ = read
                fields = struct.unpack_from('<4I', b, prev)
                assert fields[0] == 8
                gaps[role, fields] += 1
                type_ = 'literal' if tag == 65535 else 'short'
                if type_ == 'short':
                    tags[role].add(tag)
                checks[role + 'TextExact'] += 1
                checks[role + type_] += 1
                for shift in (-2, 2):
                    test = typed_text(b, addressed + shift, stop, signature)
                    checks['shiftedReadExact'] += bool(test and test[3] == word)
                spans.append([prev, addressed, txt, end, role, type_])
                prev = end
            else:
                checks['wholeSide'] += 1
                fields = struct.unpack_from('<4I', b, prev)
                assert fields[0] == 8
                assert b.startswith(WIDE, prev + 16)
                footer, value = string(b, prev + 16)
                assert footer <= stop and TOKEN.findall(value) == [t[0] for t in tokens]
                checks['copyTokenList'] += 1
                checks['literalSideMatchesAfterTrim'] += value.strip() == side.strip()
                spans.append([prev, prev + 16, footer, 'sideCopy'])
            if spans:
                captured.append([h, code, i, p, spans])
        counts['streamsWithCompetingShortTags'] += any(len(x) > 1 for x in tags.values())
        counts['streamsSharingValueAndOperatorShortTag'] += bool(tags['value'] & tags['operator'])
    for row in by_code.values():
        counts.update(row)
    return dict(counts=counts, bySaveCode=by_code,
                followWords=[[role, words, n] for (role, words), n in sorted(gaps.items())],
                ranges=sorted(captured))


if __name__ == '__main__':
    reference = json.loads((BASE / 'EXP1040' / 'checked.json').read_bytes())
    with open(sys.argv[3]) as lines:
        report = dict(
            original=witnesses(original(*map(Path, sys.argv[1:3])), reference['original']),
            net=witnesses(net(lines), reference['net']),
        )
    print(json.dumps(report, sort_keys=True, indent=1))
