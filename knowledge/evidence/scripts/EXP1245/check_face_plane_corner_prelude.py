"""Locate the saved release and counted strings before a checked world box corner."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path.insert(0,str(DUMP/'EXP1220'))
from check_legacy_release_prefixes import EMPTY,SHIFTS,history_versions,inputs

WIDTHS={4700:222,7000:228,8000:228,9000:228,10000:232,11000:236,12000:236}
FNEG=struct.pack('<f',-1)
FF=bytes([255])

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def framing(b,lo,q,p,releases):
    if q<lo or q+78>p:
        return None
    code,first,second=struct.unpack_from('<III',b,q)
    if code not in releases or first or second or b[q+18:q+22]!=EMPTY:
        return None
    if b[q+28:q+36]!=FF*8 or b[q+36:q+40]!=FNEG or b[q+64:q+68]!=FF*4:
        return None
    if struct.unpack_from('<H',b,q+76)[0]!=2:
        return None
    return code

def main(root,maps,source,out):
    by=defaultdict(list)
    for r in load(source)['rows']:
        by[r['file'],r['stream']].append(r)
    files={h for h,_ in by}
    stats=Counter(); codes=defaultdict(Counter); rows=[]; misses=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if h not in files:
            continue
        releases={v for v in history_versions(next(s['data'] for s in f['streams'] if s['type']=='History')) if 0<v<=c}
        for s in f['streams']:
            i,b=s['id'],s['data']
            for r in by.pop((h,i),()):
                z,p,a=(r[k] for k in ('tag','point','gapStart'))
                stats['readCorner']+=1
                q=z-WIDTHS.get(c,240)
                code=framing(b,a,q,p,releases)
                if code is None:
                    misses.append((h,i,c,a,z))
                    continue
                earlier=q-41
                empty=(earlier>=a and b[earlier:earlier+4]==EMPTY and c>=10000)
                shifted=sum(framing(b,a,q+d,p,releases) is not None for d in SHIFTS)
                shifted_string=sum(b[earlier+d:earlier+d+4]==EMPTY for d in SHIFTS) if empty else 0
                hi,lo=struct.unpack_from('<II',b,q+68)
                clock=(((hi<<32)|lo)//10_000_000)-11644473600
                opposite=(((lo<<32)|hi)//10_000_000)-11644473600
                j=r['nextSourceAt']
                next_second=struct.unpack_from('<I',b,j+4)[0] if j is not None else None
                for C in (stats,codes[c]):
                    C['matched']+=1
                    C['preludeWidth'+str(z-q)]+=1
                    C['earlierReleaseValue']+=code<c
                    C['earlierCString']+=empty
                    C['shiftedFraming']+=shifted
                    C['shiftedString']+=shifted_string
                    C['wordPairAsPlausibleFiletime']+=700_000_000<clock<2_000_000_000
                    C['reversedAsPlausibleFiletime']+=700_000_000<opposite<2_000_000_000
                    C['wordPairZero']+=hi==lo==0
                    C['clockSecondsAgreeWithNextName']+=next_second==clock
                rows.append(dict(file=h,stream=i,code=c,releaseAt=q,release=code,earlierString=earlier if empty else None,
                                 point=p,tag=z,gapStart=a,clockNonzero=bool(hi or lo)))
    assert not by,len(by)
    rows.sort(key=lambda r:(r['file'],r['stream'],r['tag']))
    out.write_text(json.dumps(dict(counts=stats,byCode=codes,rows=rows,missed=sorted(misses)),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(stats,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
