"""EXP-616. Read named radius dimensions and check their saved scalars."""
import argparse
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,195,458)]
from arrays import inputs, u16, u32
from named_scalars import generic
from parameters import CONFIG, NUMBER, candidates, database, features_tag, headers, keyword

CLASS = b'ThreeDRadiusDim_c'
TAG = struct.pack('<3H',65535,1,len(CLASS))+CLASS
BAR = (.001,.0254,.01,1.)
BAD = (AssertionError,IndexError,KeyError,struct.error,TypeError,UnicodeError,ValueError)


def active(f,code):
    if f is not None:
        code = 3400 if code==3800 else code
        try:
            hit, = [r[4] for r in headers(f['data'],code)[0] if r[3]]
            return hit
        except BAD:
            pass


def annotations(s):
    rows = defaultdict(set)
    if s is None:
        return rows
    try:
        for record in database(s,Counter())[0].values():
            if b'cadText' not in record or len(record.get(b'dimItems',[]))!=1:
                continue
            v, = record[b'dimItems']
            if v.get(b'dimSubType')==b'Radial' and v.get(b'value') is not None:
                rows[record[b'cadText'].decode()].add(float(v[b'value']))
    except BAD:
        return defaultdict(set)
    return rows


def tests(value, labels, twice=False):
    result = set()
    for m,n in labels:
        for unit in BAR:
            if abs(value*(2 if twice else 1)-m*unit)<=n*unit:
                result.add(unit)
    return result


def run(root,maps,target):
    q = Counter()
    by = defaultdict(Counter)
    rows = []
    for f in inputs(root,maps):
        digest,code = f['sha'],f['version']
        s0 = {s['type']:s for s in f['streams']}
        keys = s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        if keys is None:
            continue
        try:
            key_names,dims = keyword(keys)
        except BAD:
            continue
        cfg = active(s0.get('CMgrHdr2'),code)
        pmi = annotations(s0.get('PMISemanticDataDB'))
        for s in f['streams']:
            k = CONFIG.fullmatch(s['name'])
            if k is None:
                continue
            b = s['data']
            try:
                ft = features_tag(b)
                names = [(a,n) for a,_,i,n in candidates(b,ft) if (i,n) in key_names]
                nodes = {a:(z,p,n) for a,z,p,n,_ in generic(b,ft,code)}
            except BAD:
                continue
            offsets = [a for a,_ in names]
            selected = cfg is not None and int(k[1])==cfg
            for m in re.finditer(re.escape(TAG),b):
                a,x = m.span()
                q['declarations'] += 1
                p0 = x+6
                if p0 not in nodes or b[p0+2:p0+5]!=b'\xff\xfe\xff':
                    continue
                if not 0x8000<=u16(b,x+4)<65535 or u32(b,x) not in (1,2,3):
                    continue
                z,p,name = nodes[p0]
                q['checkedParameterHeads'] += 1
                by[code]['checkedParameterHeads'] += 1
                q['shiftedParameterHeads'] += sum(p0+h in nodes for h in (-2,2))
                fields = [[a,x,'declaration'],[x,x+4,'headWordUnknown'],[x+4,p0,'parameterClassTag']]
                idx = bisect_left(offsets,a)-1
                if idx<0:
                    rows.append([digest[:8],s['id'],fields])
                    continue
                stop = offsets[idx+1] if idx+1<len(offsets) else len(b)
                key = name+'@'+names[idx][1]
                label = []
                for text in dims.get(key,()):
                    m0 = NUMBER.fullmatch(text)
                    if not m0 or m0[1]!='R' or m0[3]:
                        continue
                    n = m0[2].replace(',','.')
                    if float(n)>0:
                        label.append((float(n),.5*10**-len(n.partition('.')[2])+1e-10))
                ref = pmi.get(key,()) if selected else ()
                q['withRadiusLabel'] += bool(label)
                q['withActiveConfigurationRadiusLabel'] += bool(label) and selected
                q['withActiveConfigurationPMI'] += bool(ref)
                comparable = []
                for shift in (0,4):
                    at = p+shift
                    if at+8>stop or (shift and b[p:at]!=bytes(shift)):
                        continue
                    v = struct.unpack_from('<d',b,at)[0]
                    if not math.isfinite(v) or not 1e-9<=v<100:
                        continue
                    comparable.append((at,v,tests(v,label),v in ref))
                confirmed = [item for item in comparable if item[2] or item[3]]
                q['multipleCandidateSlots'] += len(comparable)>1
                q['multipleConfirmedSlots'] += len(confirmed)>1
                if len(confirmed)==1:
                    at,v,units,ann = confirmed[0]
                    q['withIndependentValueCheck'] += 1
                    q['labelSupportsRadius'] += bool(units)
                    q['exactPMI'] += ann
                    q['oppositeFactorMatchesLabel'] += bool(tests(v,label,True))
                    q['oppositeFactorMatchesPMI'] += 2*v in ref
                    by[code]['scalarAt'+str(at-p)] += 1
                    for h in (-2,2):
                        u = struct.unpack_from('<d',b,at+h)[0]
                        q['shiftedValueMatchesLabel'] += bool(tests(u,label))
                        q['shiftedValueMatchesPMI'] += u in ref
                    if ann or not tests(v,label,True):
                        q['qualifiedRadiusScalars'] += 1
                        if at>p:
                            fields.append([p,at,'scalarPrefixZerosUnknown'])
                        fields.append([at,at+8,'radiusMetres'])
                    else:
                        q['ambiguousLabelFactorLeftUntyped'] += 1
                elif label or ref:
                    q['labelOrPMIWithoutUniqueValue'] += 1
                rows.append([digest[:8],s['id'],fields])
    rows.sort(key=lambda r:(r[0],r[1],r[2][0][0]))
    payload = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if target:
        target.write_bytes(lzma.compress(payload))
    print(json.dumps(dict(counts=q,byRelease=by,rangesSHA256=hashlib.sha256(payload).hexdigest()),
                     indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for name in ('root','maps'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--out',type=Path)
    a = ap.parse_args()
    run(a.root,a.maps,a.out)
