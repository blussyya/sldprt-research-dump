"""EXP-522. Read display frames outside the counted sketch display lists."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,237,271,336,514)]
from arrays import inputs,u16
from annotation_views import A,group
from display_handle_repeats import WIDTH
from post_favourite_settings import WIDE_EMPTY
from sequential_display_lists import checked_member

MARK=re.compile(b'\xff\xff\0\0')
ZERO=bytes(8)


def views(f):
    code=f['version']
    tail=30 if code<10000 else 32 if code<12000 else 48
    answer={}
    for s in f['streams']:
        if s['type']!='Config-N':
            continue
        b=s['data']
        p=b.find(A)
        if p<2:
            continue
        n=u16(b,p-2)
        if not 1<=n<=250:
            continue
        try:
            r,_=group(b,p,code,n,tail)
        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
            continue
        answer[s['name'].casefold()]={row[-1] for row in r}
    return answer


def report(root,maps,keys):
    by=defaultdict(set)
    for id in (503,508,510,514,518):
        src=BASE/f'EXP{id}/{keys}.json.xz'
        for r in json.loads(lzma.decompress(src.read_bytes()))['lists']:
            members=r[-1] if id==503 else r[6]
            by[r[0],r[1]].update(row[1] for row in members)
    counts=defaultdict(Counter)
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if code not in WIDTH and code!=5000:
            continue
        g=counts[code]
        ordered=views(f)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            old=by.get((d,i),set())
            vv=ordered.get(s['name'].casefold().removesuffix('-resolvedfeatures'))
            g['knownListMembers']+=len(old)
            g['listMembersWithSignature']+=sum(b.startswith(ZERO,p) and b.startswith(b'\xff\xff\0\0',p+16) for p in old)
            direct=[]
            for m in MARK.finditer(b):
                p=m.start()-16
                if not 12<=p<len(b)-630 or p in old or not b.startswith(ZERO,p):
                    continue
                g['signatureCandidates']+=1
                try:
                    r=checked_member(b,p,code,len(b))
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                if not r:
                    continue
                direct.append(r)
            all_marked=sorted([r[0] for r in direct]+[q-2 for q in old])
            prev=-1
            for r in direct:
                a,p,name,n,h0,h,k,typ,ext,tt,fav,end_tag,footer=r
                if a<prev:
                    g['overlappingRejectedFrames']+=1
                    continue
                prev=footer
                g['outsideCountedLists']+=1
                g['literalDisplayClass']+=bool(name)
                g['literalFavouriteClass']+=end_tag-fav>2
                g['viewsCounted']+=n
                g['zeroViewCount']+=not n
                if vv is not None:
                    ids=struct.unpack_from(f'<{n}I',b,p+155)
                    g['viewIdsComparable']+=n
                    g['viewIdsMatch']+=sum(v in vv for v in ids)
                    g['viewIdsShifted']+=sum(v+1 in vv for v in ids)
                for dx in (-2,2):
                    try:
                        g['shiftedFrame']+=checked_member(b,p+dx,code,len(b)) is not None
                    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                        continue
                distances=[v for v in (198,202,206,210,306,310,326,370)
                           if (v<=310 or (v==326 and code>=9000) or code>=11000)
                           and footer+v+4<=len(b) and b.startswith(WIDE_EMPTY,footer+v)
                           and not any(footer<a0<footer+v+4 for a0 in all_marked)]
                g['confirmedFooterStrings']+=len(distances)
                result.append([d,i,code,r,distances])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},ranges=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]),sort_keys=True,indent=2))
