"""EXP-505. Check dimension footers and the sketch trailer before its regions."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (336, 342, 486)]
from post_favourite_settings import FIXED, IDENTITY, WIDE_EMPTY
from dimension_direction_tails import read_directions
from regions import R, group, inputs, u16

HEADER_EXTENSION = struct.pack('<dII', 1, 0, 1)
SKETCH_WORDS = struct.pack('<HH', 2, 1)
EMPTY_OFFSETS = (198, 202, 206, 210, 306, 310, 326)


def loaded(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def region_starts():
    old = {}
    for n, name in ((486,'original'),(486,'independent'),(499,'original'),
                    (499,'earlier-holdout'),(499,'sldprt-net')):
        for d,i,c,a,z,*_ in loaded(BASE/f'EXP{n}/{name}.json.xz')['tables']:
            prior=old.setdefault((d,i,a),z)
            assert prior==z
    return old


def report(root,maps,offsets):
    by = defaultdict(list)
    for row in loaded(offsets)['lists']:
        by[row[0],row[1]].append(row)
    old = region_starts()
    result = []
    totals = Counter()
    codes = defaultdict(Counter)
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            for row in by.pop((d,i),[]):
                g=codes[code]
                a,n,rows=row[3:]
                g['lists']+=1
                fav_end=rows[-1][-1]
                short=FIXED[code]
                long=459 if code==10000 else 463
                endings=[]
                for stride in (short,long):
                    z=fav_end+stride
                    assert z+174<=len(b)
                    for shift in (-2,2):
                        g['shiftedSuffix']+=b.startswith(SKETCH_WORDS,z+12+shift) and b.startswith(WIDE_EMPTY,z+88+shift)
                    if not (b.startswith(SKETCH_WORDS,z+12) and b.startswith(WIDE_EMPTY,z+88)):
                        continue
                    region=z+170
                    v=u16(b,region)
                    count=None if not v else u16(b,region+2)
                    g['regionNullTag']+=not v
                    g['regionNonNullTag']+=bool(v)
                    if v:
                        r0=u16(b,region+4)
                        g['regionListLiteral']+=b.startswith(R,region+4)
                        try:
                            end,_,_,_=group(b,region,code,None if r0==0xffff else r0)
                        except (AssertionError,ValueError,UnicodeError,struct.error,IndexError):
                            g['regionUnclosed']+=1
                            end=None
                        g['regionCounted']+=end is not None
                        witnessed=old.get((d,i,region))
                        g['regionPriorStart']+=witnessed is not None
                        g['regionPriorEndAgrees']+=witnessed is not None and witnessed==end
                    endings.append((z,region,count))
                assert len(endings)==1
                z,region,nregion=endings[0]
                g['finalFooter'+str(z-fav_end)]+=1
                spans=[]
                for idx,r in enumerate(rows):
                    j,p,name,nv,h0,h,k,child,extra,t,fav,end=r
                    stop=rows[idx+1][0] if idx+1<len(rows) else z
                    g['items']+=1
                    g['identity']+=b[end+70:end+142]==IDENTITY
                    g['shiftedIdentity']+=sum(b[end+70+dx:end+142+dx]==IDENTITY for dx in (-2,2))
                    positions=list(EMPTY_OFFSETS)+([370] if code>=11000 else [])
                    g['allEmptyStrings']+=all(b.startswith(WIDE_EMPTY,end+x) for x in positions)
                    g['headerExtended']+=h==h0+10
                    g['headerExtensionMatches']+=h==h0+10 and b[h-16:h]==HEADER_EXTENSION
                    direction=read_directions(b,end+(370 if code<11000 else 374),stop)
                    g['directionForms']+=bool(direction)
                    g['longFooters']+=stop-end!=short
                    g['shortWithDirections']+=bool(direction) and stop-end==short
                    spans.append([h-16 if h==h0+10 else None,end,stop,positions,direction])
                assert b[z:z+4]==bytes(4)
                result.append([d,i,code,a,z,region,nregion,spans])
    assert not by
    for g in codes.values():
        totals.update(g)
    return dict(totals=totals,byCode=codes,lists=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
