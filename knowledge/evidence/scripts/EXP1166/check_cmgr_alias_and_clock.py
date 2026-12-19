"""Read the text and FILETIME after the checked CMgr build fields."""
from collections import Counter, defaultdict
import gzip
import json
import lzma
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191)]
from arrays import inputs
from manager import headers, manager, string, u32

PREFIXES = (bytes.fromhex('00ffff000001ffffffffffffffff000080bf'),
         bytes.fromhex('00ffff000003ffffffffffffffff000080bf'))
EPOCH = 11644473600
CONTROLS = ('c14e9fd4', 'd9939775', '9d50b4a4')
ERRORS = (AssertionError, IndexError, KeyError, ValueError, struct.error)


def windows_seconds(b, p, swap=False):
    high, low = struct.unpack_from('<II', b, p)
    if swap:
        high, low = low, high
    return ((high << 32) | low) // 10_000_000 - EPOCH


def object_end(b, p):
    value, = struct.unpack_from('<H', b, p)
    assert value & 0x8000
    return p+6+struct.unpack_from('<H', b, p+4)[0] if value == 65535 else p+2


def history(b):
    p = object_end(b, 0)
    n = u32(b, p)
    assert n <= 1000
    p += 4
    result = []
    for _ in range(n):
        second = u32(b, p+6)
        p, _ = string(b, p+10)
        p = object_end(b, p+4)
        n = u32(b, p)
        assert n <= 100
        created = bool(n and u32(b, p+4) >> 24 == 1)
        p += 4+4*n
        if second:
            result.append((second, created))
    return result


def compare(counts, label, reference, stored):
    if not reference:
        return
    d = min(abs(t-stored) for t in reference)
    counts[label+'Compared'] += 1
    counts[label+'SameSecond'] += d == 0
    counts[label+'Within1s'] += d <= 1


def main(root, maps, ranges, stats, proof):
    scopes = defaultdict(list)
    for h, i, code, cid, j, _, _, _, end, _ in json.loads(gzip.decompress(ranges.read_bytes())):
        scopes[h, i].append((code, cid, j, end))
    counts = Counter()
    by_code = defaultdict(Counter)
    before_node = defaultdict(Counter)
    observed_clock_offsets = Counter()
    results = []
    control = {}
    for f in inputs(root, maps):
        streams = {s['type']:s for s in f['streams']}
        cmgr = streams.get('CMgr')
        if not cmgr or not (wanted := scopes.pop((f['sha'], cmgr['id']), [])):
            continue
        b = cmgr['data']
        node_by_id = {node[3]:node for node in manager(b)}
        hdr = streams['CMgrHdr2']['data']
        hdr_by_id = {row[4]:row for row in headers(hdr, f['version'])[0]}
        stamps = streams.get('ModelStamps', {}).get('data', b'')
        try:
            saved_history = history(streams['History']['data'])
        except ERRORS:
            saved_history = []
        per_config = []
        for code, cid, order, end in wanted:
            c = Counter(rows=1)
            try:
                start = end+43
                p, alias = string(b, start)
                t = p+46
                assert b[p:p+18] in PREFIXES
                assert b[t-4:t] == bytes([255])*4 and b[t+8:t+10] == b'\x02\x00'
                sec = windows_seconds(b,t)
                assert 946684800 <= sec <= 2000000000
            except ERRORS:
                by_code[code].update(c)
                continue
            c['preambleRead'] = 1
            c['shortFlag'+str(b[p+5])] += 1
            c['clockValidSwappedWords'] += 946684800 <= windows_seconds(b,t,True) <= 2000000000
            for dx in (-4,-2,2,4):
                c[f'clockPlausibleShift{dx:+d}'] += 946684800 <= windows_seconds(b,t+dx) <= 2000000000
            hdr_row = hdr_by_id[cid]
            node = node_by_id[cid]
            alias_matches = alias == hdr_row[7]
            # Empty strings in adjacent fields are common and don't prove a match.
            if alias:
                c['nonemptyCompared'] += 1
                c['nonemptyMatchAlias'] += alias_matches
                c['nonemptyMatchName'] += alias == hdr_row[6]
                c['nonemptyMatchNode'] += alias == node[4]
                q, _ = string(hdr,hdr_row[0]+4)
                q, _ = string(hdr,q+8)
                q, label = string(hdr,q+8)
                _, detail = string(hdr,q)
                c['nonemptyMatchLabel'] += alias == label
                c['nonemptyMatchDetail'] += alias == detail
            else:
                c['emptyAliasMatchesHeader'] += alias_matches
                c['emptyAliasDiffersFromHeader'] += not alias_matches
            data = b[t:t+8]
            key = f['sha'][:8]
            if key in CONTROLS:
                assert key not in control
                control[key] = (data, sec-u32(stamps,0))
            a = node[0]
            hits = [dx for dx in (-18,-14,-10) if a+dx>=0 and b[a+dx:a+dx+8]==data]
            clock_copy = a+hits[0] if len(hits)==1 else None
            c['exactClockBeforeOwnNode'] += len(hits)==1
            c['moreThanOneClockBeforeOwnNode'] += len(hits)>1
            for dx in hits:
                before_node[code][dx] += 1
            compare(c,'history',[v for v,_ in saved_history],sec)
            compare(c,'markedHistory',[v for v,created in saved_history if created],sec)
            compare(c,'modelStamps',[u32(stamps,0)] if len(stamps)>=4 else [],sec)
            per_config.append((sec,clock_copy))
            observed_clock_offsets[t-start] += 1
            by_code[code].update(c)
            # A geometry fixture's raw text and wall times stay out of the proof.
            results.append([f['sha'][:8],cmgr['id'],code,cid,order,start,p,t,
                            clock_copy,bool(alias),alias_matches,bool(c['historySameSecond']),
                            bool(c['modelStampsSameSecond'])])
        if len(per_config)>1:
            counts['multiConfigCompared'] += 1
            counts['multiAllSameSecond'] += len({t for t,_ in per_config})==1
    assert not scopes
    counts['partsWithPreamble'] = len({r[0] for r in results})
    for c in by_code.values():
        counts.update(c)
    comparison = {}
    if set(control) == set(CONTROLS):
        first, upgrade, independent = (control[k] for k in CONTROLS)
        comparison = dict(parts=CONTROLS, exactAfterUpgrade=first[0]==upgrade[0],
                          exactIndependent=first[0]==independent[0],
                          clockMinusRebuildSeconds=[first[1],upgrade[1],independent[1]])
    stats.write_text(json.dumps(dict(counts=counts,byCode=by_code,beforeNodeOffsets=before_node,
                                     stringToClockOffsets=observed_clock_offsets,
                                     noRebuildControl=comparison),
                                sort_keys=True,indent=1)+'\n')
    raw = json.dumps(sorted(results),separators=(',',':')).encode()
    proof.write_bytes(lzma.compress(raw))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
