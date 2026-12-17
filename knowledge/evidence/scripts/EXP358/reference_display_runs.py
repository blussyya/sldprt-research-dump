"""EXP-358. Locate repeated display suffixes near an older reference dimension."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,271,336)]
from display_handle_repeats import inputs,short,u16
from post_favourite_settings import IDENTITY,WIDE_EMPTY,literal_class

WORDS=bytes.fromhex('00000000ffffffff')
CSTRINGS=WIDE_EMPTY*4
POST=(198,202,206,210,306,310)


def checked_shape(b,p):
    a=p+10
    return (p>=326 and a+314<=len(b) and short(b,p)
            and b[p+2:a]==WORDS and b[p-326:p-310]==CSTRINGS
            and b[a+70:a+142]==IDENTITY
            and all(b[a+k:a+k+4]==WIDE_EMPTY for k in POST)
            and b[a+20:a+28]==b[a+36:a+44]
            and math.isfinite(struct.unpack_from('<d',b,a+20)[0]))


def main(root,maps,refs,prior,dest):
    seeds=defaultdict(list)
    for d,i,c,a,p,q,n,mode,small in json.loads(gzip.decompress(refs.read_bytes())):
        if c==7000 and mode==2:
            seeds[d,i].append(small[-1])
    previously={(d,i,a) for d,i,c,a,z,ss in json.loads(gzip.decompress(prior.read_bytes()))}
    rows=[]
    origins=set()
    c=Counter()
    spacing=Counter()
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if code!=7000:
            continue
        for s in f['streams']:
            i=s['id']
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            c['olderArchives']+=1
            b=s['data']
            tags=set()
            for a in seeds.pop((d,i),[]):
                found=[p for hit in re.finditer(re.escape(WORDS),b[a:a+1024])
                       if checked_shape(b,(p:=a+hit.start()-2))]
                if len(found)==1:
                    tags.add(u16(b,found[0]))
                    c['seedChecks']+=1
            for tag in tags:
                pattern=struct.pack('<H',tag)+WORDS
                found=[]
                for hit in re.finditer(re.escape(pattern),b):
                    p=hit.start()
                    if not checked_shape(b,p):
                        continue
                    a=p+10
                    found.append(p)
                    c['matchingSuffixes']+=1
                    c['foundByOrdinaryTailReader']+=(d,i,a) in previously
                    origins.add(d)
                    c['shiftedShapeMatches']+=sum(checked_shape(b,p+k) for k in (-2,2))
                    spans=[(p-326,p-310,'fourCStrings'),(p-310,p,'beforeFavouriteUnknown'),
                           (p,p+2,'favouriteTag'),(p+2,a,'favouriteWords'),
                           (a+20,a+28,'f64Value'),(a+36,a+44,'f64ValueCopy'),
                           (a+70,a+142,'identity')]
                    spans.extend((a+k,a+k+4,'emptyCString') for k in POST)
                    if not literal_class(b,p-310,p):
                        rows.append([d,i,code,p,spans])
                    else:
                        c['literalBetweenStringsAndFavourite']+=1
                spacing.update(q-p for p,q in zip(found,found[1:]))
    assert not seeds
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(totals=c,spacings=spacing,filesWithMatches=len(origins),rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
