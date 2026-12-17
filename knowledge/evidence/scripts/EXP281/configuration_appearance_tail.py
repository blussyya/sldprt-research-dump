"""EXP-281. Locate the end of appearance in each named CMgr record."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (191, 198, 203, 266)]
from appearance import PLANE, U, V, prefix
from feature_nodes import inputs
from manager import headers, manager, u32
from short_reference_prefixes import short, u16

ZERO = bytes(8)
TAILS = (ZERO, bytes.fromhex('0000100000000000'))


def endings(b, p, last, mark=101):
    try:
        z = prefix(b,p,last)
    except (AssertionError,IndexError,struct.error,UnicodeError,ValueError):
        return []
    ans = []
    for m in re.finditer(re.escape(struct.pack('<I',mark)),b[z+40:min(last,p+2070)]):
        e = z+32+m.start()
        if e+20<=last and u32(b,e) in (0,1) and not u32(b,e+4) and b[e+12:e+20] in TAILS:
            ans.append((z,e))
    return ans


def copies(streams):
    out = {}
    for s in streams:
        if s['type'] != 'Config-N':
            continue
        b = s['data']
        if b.count(V) != 1 or b.count(U) != 1:
            continue
        p = b.index(V)+len(V)
        z = b.index(U)
        if not p<z<=p+2048 or b.find(PLANE,p,z)>=0:
            continue
        key = int(s['name'].rsplit('-',1)[-1])
        out[key] = b[p:z]
    return out


def main(root,maps,out):
    C = Counter()
    by_code = defaultdict(Counter)
    rows = []
    exceptions = []
    for f in inputs(root,maps):
        d, code = f['sha'], f['version']
        c = by_code[code]
        streams = {s['type']: s for s in f['streams']}
        if 'CMgr' not in streams or 'CMgrHdr2' not in streams:
            continue
        s = streams['CMgr']
        b, i = s['data'], s['id']
        try:
            nodes = manager(b)
            hd, _ = headers(streams['CMgrHdr2']['data'],code)
        except (AssertionError,IndexError,UnicodeError,struct.error,ValueError):
            continue
        known = {(r[4],r[6]) for r in hd}
        other = copies(f['streams'])
        for j,(a,q,z,ident,name,*_) in enumerate(nodes):
            if (ident,name) not in known:
                continue
            last = nodes[j+1][0] if j+1<len(nodes) else len(b)
            if j==0:
                tag = b.find(V,z,min(last,z+68))
                if tag<0:
                    continue
                p = tag+len(V)
            else:
                p = z+(10 if code<=9000 else 14)
                tag = p-2
                if tag+2>last or not short(u16(b,tag)):
                    continue
            c['initialCandidates' if j==0 else 'laterCandidates'] += 1
            opts = endings(b,p,last)
            exact = other.get(ident)
            need = p+len(exact) if exact and b.startswith(exact,p) else None
            c['marker100Candidates'] += len(endings(b,p,last,100))
            c['marker102Candidates'] += len(endings(b,p,last,102))
            if need is not None:
                c['exactCopyWitnesses'] += 1
                c['exactAmongCandidateEnds'] += any(e==need for _,e in opts)
                c['copyEndFirst'] += bool(opts) and opts[0][1]==need
                c['shiftedMarkerMinusTwo'] += bool(opts) and b[need+6:need+10]==struct.pack('<I',101)
                c['shiftedMarkerPlusTwo'] += bool(opts) and b[need+10:need+14]==struct.pack('<I',101)
            if len(opts) != 1:
                c['nonUniqueBoundary'] += 1
                exceptions.append([d[:8],i,code,ident,p,[e for _,e in opts],need])
                opts = [(end_text,e) for end_text,e in opts if e==need]
            if not opts:
                continue
            (text_end,end), = opts
            c['accepted'] += 1
            c['acceptedLater'] += j>0
            match = need==end
            c['noSameConfigBody'] += exact is None
            c['sameConfigBodyDiffers'] += exact is not None and not match
            c['firstFlagAgreesWithLaterPosition'] += u32(b,end) == (j>0)
            c['recordBytes'] += end-tag
            c['bytesInLaterRecords'] += end-tag if j else 0
            rows.append([d,i,code,ident,j,tag,p,text_end,end,match])
    for c in by_code.values():
        C.update(c)
    raw = json.dumps(sorted(rows),separators=(',',':')).encode()
    out.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=C,byCode=by_code,exceptions=exceptions,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
