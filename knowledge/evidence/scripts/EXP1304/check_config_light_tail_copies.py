"""Check a variable directional value in independently read light records."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

scripts = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(scripts / 'EXP1281'))
from check_config_light_children import D, ENV, display_sources, environment, inputs, named_nodes, xml

fixtures, maps, selection, out = map(Path, sys.argv[2:6])
reference = json.loads(selection.read_text())
mode = sys.argv[6]
original = set(reference['originalHashes'])
target = defaultdict(dict)
if mode == 'original':
    for sha, stream, a, z, boundary in reference['rows']:
        assert a not in target[sha, stream]
        target[sha, stream][a] = z, boundary
elif mode not in ('held', 'net'):
    raise ValueError('choose original, held or net')

C = Counter()
sizes = Counter()
shift = (-4, -2, 2, 4)
rows = []
seen = set()

def put(fields, a, z, label):
    assert a < z and (not fields or fields[-1][1] == a)
    fields.append((a, z, 'configLightTail.' + label))
    sizes[label] += z - a

for f in inputs(fixtures, maps):
    sha, code = f['sha'], f['version']
    if sha in seen or code != 15000:
        continue
    seen.add(sha)
    if mode != 'original' and sha in original:
        C['originalHashExcluded'] += 1
        continue
    C['code15000Files'] += 1
    S = [s for s in f['streams'] if s['type'] == 'Config-N' and ENV in s['data']]
    if mode == 'original':
        S = [s for s in S if (sha, s['id']) in target]
    if not S:
        continue
    kw = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
    if kw is None:
        C['keywordMissing'] += len(S)
        continue
    N = {(int(q.get('id')), q.get('Name')) for q in xml(kw) if q.get('id') and q.get('Name')}
    display = display_sources(f, None)
    for s in S:
        i, b = s['id'], s['data']
        C['candidateConfigurations'] += 1
        nodes = named_nodes(b, N)
        env = environment(b, nodes, code)
        if not env:
            C['unclosedConfiguration'] += 1
            continue
        count, view, lights = env
        C['closedConfiguration'] += 1
        local = target.get((sha, i), {})
        for index, light in enumerate(lights):
            p, a, x, end = (light[k] for k in ('bodyAt', 'nameAt', 'nameEnd', 'end'))
            kind = light['kind']
            if mode == 'original' and a not in local:
                continue
            C['configLights'] += 1
            C['light:' + kind] += 1
            header = b[p:x]
            sources = display.get((kind, header), [])
            C['withoutDisplayHeadAndName'] += not sources
            if not sources:
                continue
            C['withDisplayHeadAndName'] += 1
            tails = {source[4] for source in sources}
            C['multipleDifferentDisplayTails'] += len(tails) != 1
            if len(tails) != 1:
                continue
            tail, = tails
            tmp_flags = []
            if kind == 'directional':
                block = b[x + 36:x + 68]
                assert len(block) == 32 and end == x + 68
                anchor, aux, zero = block[:16], block[16:24], block[24:]
                f64, last = struct.unpack('<dd', aux + zero)
                pair = aux + zero
                agrees = len(tail) >= 72 and block == tail[40:72]
                C['directionalTail32Copy'] += agrees
                C['directionalFirstPairCopy'] += len(tail) >= 56 and anchor == tail[40:56]
                C['auxiliaryWordCopy'] += len(tail) >= 64 and aux == tail[56:64]
                C['auxiliaryNonzeroCopied'] += agrees and f64 != 0.
                C['auxiliaryFinite'] += math.isfinite(f64)
                C['lastWordZero'] += last == 0.
                for d in shift:
                    C['shiftedConfigPairCheck'] += 1
                    C['shiftedConfigPairCopy'] += b[x + 52 + d:x + 68 + d] == tail[56:72]
                    a0, z0 = 56 + d, 72 + d
                    if 0 <= a0 < z0 <= len(tail):
                        C['shiftedDisplayPairCheck'] += 1
                        C['shiftedDisplayPairCopy'] += pair == tail[a0:z0]
                streams = {u for u, *_ in sources}
                wrong = [r for (k, h), v in display.items() if k == kind and h != header
                         for r in v if r[0] in streams and len(r[4]) >= 72]
                for r in wrong:
                    C['wrongLightOwnerPairCheck'] += 1
                    C['wrongLightOwnerPairCopy'] += pair == r[4][56:72]
                    if f64 != 0.:
                        C['wrongLightOwnerNonzeroCheck'] += 1
                        C['wrongLightOwnerNonzeroCopy'] += aux == r[4][56:64]
                if not agrees or not math.isfinite(f64) or last != 0.:
                    C['directionalUnverified'] += 1
                    continue
                tmp_flags = [f64 != 0., len(wrong)]
            elif kind != 'ambient':
                continue
            if mode != 'original':
                rows.append(dict(file=sha, stream=i, name=a, nameEnd=x, end=end, kind=kind,
                                 ordinal=index, sources=[u[:4] for u in sources], controls=tmp_flags))
                continue
            z, boundary = local.pop(a)
            assert a < x < end <= z
            fields = []
            put(fields, a, x, 'displayName')
            put(fields, x, x + 36, 'bodyFieldsUnknown')
            if kind == 'directional':
                put(fields, x + 36, x + 52, 'directionalPairCopy')
                put(fields, x + 52, x + 60, 'directionalAuxiliaryF64Copy')
                put(fields, x + 60, end, 'lastZeroF64Unknown')
            if boundary == 'feature.name':
                nxt = lights[index + 1]
                assert nxt['kind'] == 'directional' and (nxt['at'], nxt['nodeAt']) == (end, z)
                assert z in nodes
                if z - end == len(D) and b[end:z] == D:
                    put(fields, end, z, 'nextDirectionalClassDeclaration')
                else:
                    assert z - end == 2 and 0x8000 < struct.unpack_from('<H', b, end)[0] < 0xffff
                    put(fields, end, z, 'nextDirectionalClassReference')
                C['nextIndexedLightClosed'] += 1
            else:
                assert boundary == 'view.declaration' and z == view and index + 1 == len(lights)
                C['beforeViewCompared'] += 1
            C['selectedOutside'] += z - a
            C['stillOutside'] += z - fields[-1][1]
            rows.append(dict(file=sha, stream=i, a=a, z=z, fields=fields, kind=kind, ordinal=index,
                             sources=[u[:4] for u in sources], controls=tmp_flags))
        if mode == 'original':
            assert not target.pop((sha, i)), (sha[:8], i)
if mode == 'original':
    assert not target
    assert C['selectedOutside'] == sum(reference['outside'].values())
    C['newlyLocated'] = sum(sizes.values())
    C['explicitUnknown'] = sum(n for name, n in sizes.items() if name.endswith('Unknown'))
    assert C['newlyLocated'] + C['stillOutside'] == C['selectedOutside']
report = dict(counts=C, labels=sizes, rows=sorted(rows, key=lambda r: (r['file'], r['stream'], r.get('a', r.get('name')))))
out.write_text(json.dumps(report, sort_keys=True, separators=(',', ':')) + '\n')
print(json.dumps(C, sort_keys=True))
