"""EXP-338. Locate dimension tails and two nested reference forms."""
import heapq
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, plan, read, write


def annotations():
    out = defaultdict(list)
    def add(sh, i, exp, family, spans, allowed=('outside',)):
        for p, z, name in spans:
            assert p <= z
            if p != z:
                out[sh[:8], i, None].append([p, z, family + '.' + name, exp, allowed])

    for sh, i, code, a, args in checked(335):
        label, start, extbody, count, n = args[0]
        assert label == 'headers'
        list_at = start + 28
        list_end = list_at + 24
        feature_start = list_end + (2 if code < 4700 else 4)
        assert extbody - feature_start == 20
        spans = [
            (a, start, 'contextComponentDeclaration'),
            (start, start + 2, 'componentMarker'),
            (start + 2, start + 26, 'referenceChainDeclaration'),
            (start + 26, list_at, 'chainCount'),
            (list_at, list_end, 'featureListDeclaration'),
            (list_end, feature_start, 'externalFeatureCount'),
            (feature_start, extbody, 'externalFeatureDeclaration'),
        ]
        if len(args) == 2:
            label, pos, handles, strings, vertex, end = args[1]
            assert label == 'vertex' and pos == extbody
            p = pos
            for a0, h, q in handles:
                assert a0 == p
                spans.extend([(a0, h, 'stringClassTag'), (h, q, 'externalFeatureString')])
                p = q
            for a0, q in strings:
                spans.extend([(p, a0, 'externalFeatureFieldsUnknown'), (a0, q, 'externalFeatureCString')])
                p = q
            body = end - 38
            spans.extend([
                (p, vertex, 'beforeVertexUnknown'),
                (vertex, body, 'vertexDeclaration'),
                (body, body + 8, 'twoFFFFWords'),
                (body + 8, body + 20, 'vertexPrefixUnknown'),
                (body + 20, body + 36, 'vertexDoubleSentinels'),
                (body + 36, end, 'finalZeroWord'),
            ])
        add(sh, i, 335, 'contextChain', spans, ('outside', 'sketch.object', 'recovered.externalUnknown'))

    for sh, i, code, a, end, strings in checked(336):
        fields = [(a + 4, a + 12, 'leadingF64'), (a + 70, a + 142, 'identityMatrix')]
        fields.extend((a + p, a + p + 4, 'emptyCString') for p in strings)
        if end is not None:
            spans = []
            p = a
            for q, z, label in fields:
                spans.extend([(p, q, 'unassignedFieldsUnknown'), (q, z, label)])
                p = z
            spans.append((p, end, 'unassignedFieldsUnknown'))
        else:
            spans = fields
        add(sh, i, 336, 'dimensionTail', spans, ('outside', 'sketch.object', 'recovered.externalUnknown'))

    for sh, i, code, a, p, name, name_end, path, end, config in checked(337):
        spans = [
            (a, p, 'documentAndFileDefDeclarations'),
            (p, name, 'nameHandleDeclaration'),
            (name, name_end, 'nameCString'),
            (name_end, path, 'interveningUnknown'),
            (path, end, 'pathCString'),
        ]
        if config is not None:
            p, q = config
            spans.extend([(end, p, 'interveningUnknown'), (p, q, 'followingCString')])
        add(sh, i, 337, 'legacyExternalDocument', spans)
    return out


def disjoint(rows, suppressed):
    # Keep independent declarations and exact fields ahead of inferred gaps.
    events = []
    for i, (a, z, label, exp, allowed) in enumerate(rows):
        events.append((a, 1, i))
        events.append((z, -1, i))
    active = set()
    queue = []
    result = []
    p = None
    for q, op, i in sorted(events):
        if p is not None and p < q and active:
            while queue[0][-1] not in active:
                heapq.heappop(queue)
            winner = queue[0][-1]
            for j in active - {winner}:
                suppressed[rows[j][2]] += q - p
            row = [p, q, *rows[winner][2:]]
            if result and result[-1][1] == p and result[-1][2:] == row[2:]:
                result[-1][1] = q
            else:
                result.append(row)
        if op == 1:
            _, _, label, exp, _ = rows[i]
            active.add(i)
            priority = 0 if exp in (335, 337) else 2 if label.endswith('Unknown') else 1
            heapq.heappush(queue, (priority, i))
        else:
            active.remove(i)
        p = q
    return result


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255,258,260,263,267,273,277,282,287,290,293,297,300,303,306,310,316,320,323,328,332,334)]
    wanted=annotations()
    incoming=Counter()
    conflicts=defaultdict(Counter)
    result=[]
    left=defaultdict(Counter)
    named=Counter()
    added=defaultdict(Counter)
    totals=Counter(files=len(atlas),streams=len(ledger))

    def layer(sha,i,j,k,n,initial):
        key=(sha[:8],i,j)
        prior=initial
        for old in stack:
            prior=merge(prior,old.pop(key,[]),n)
        edit=plan(prior,disjoint(wanted.pop(key,[]), incoming),conflicts)
        if edit:
            result.append([*key,edit])
        kind='extracted' if j is None else 'expanded'
        for a,z,label,exp,old_label in edit:
            added[exp][kind if old_label=='outside' else old_label]+=z-a
        for a,z,label,*_ in merge(prior,edit,n):
            if label=='outside':
                left[kind][k]+=z-a
            if label.lower().endswith('unknown') or label=='sketch.object':
                named[label]+=z-a
        totals[kind]+=n

    for sha,(_,_,size,_,streams) in atlas.items():
        totals['physical']+=size
        for i,(kind,n,parts) in enumerate(streams):
            layer(sha,i,None,kind,n,ledger[sha[:8],i])
            for j,part in enumerate(parts):
                layer(sha,i,j,kind,part[4],part[-1])
    assert not wanted and all(not old for old in stack)
    result.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,incomingOverlap=incoming,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
