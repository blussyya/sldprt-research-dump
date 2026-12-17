"""EXP-257. Check displayed dimension headers against their handle declarations."""
import collections
import gzip
import hashlib
import json
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'EXP250'),str(BASE/'EXP203')]
from folder_boundaries import inputs, declarations, features_tag, u32

FIXED={4700:370,7000:392,8000:396,9000:396,10000:396,11000:400,12000:400,13000:400,
       14000:552,15000:552,16000:552,17000:552,18000:552,19000:552}


def main(root,maps,views_path,dest):
    raw=gzip.decompress(views_path.read_bytes())
    views={(d,i):set(r[7] for r in rs) for d,i,_,_,rs,*_ in json.loads(raw)}
    counts=collections.Counter()
    by_code=collections.defaultdict(collections.Counter)
    widths=collections.Counter()
    rows=[]
    no_view_matches=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        cfg={s['name'].lower():s['id'] for s in f['streams'] if s['type']=='Config-N'}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            ds=list(declarations(b,features_tag(b)))
            vi=views.get((d,cfg.get(s['name'].lower().removesuffix('-resolvedfeatures'))))
            for (a,z,k,_),(next_a,next_z,following,_) in zip(ds,ds[1:]):
                if not k.startswith('moDisplay') or not k.endswith('Dim_c'):
                    continue
                counts['dimensionDeclarations']+=1
                c=by_code[code]
                c['dimensionDeclarations']+=1
                if not (following.startswith('moSkDimHandle') or following=='moFeatureDimHandle_c'):
                    continue
                if next_a-z<240 or next_a-z>800:
                    c['otherSizeWithFollowingHandle']+=1
                    continue
                if code not in FIXED:
                    c['noWidthRule']+=1
                    continue
                n=u32(b,z+151)
                if n>64:
                    c['unmatchedCount']+=1
                    continue
                p=z+155+4*n
                want=z+FIXED[code]+4*n
                c['withHandleDeclaration']+=1
                if want!=next_a:
                    c['didNotClose']+=1
                    continue
                c['closed']+=1
                c['zeroViews']+=n==0
                c['oneView']+=n==1
                c['twoViews']+=n==2
                c['forcedLegacyWouldClose']+=z+370+4*n==next_a
                c['forcedModernWouldClose']+=z+552+4*n==next_a
                c['nextDeclarationPlusTwoMatches']+=b[want+2:want+6]==b[want:want+4]
                widths[code,FIXED[code],n]+=1
                ids=struct.unpack_from(f'<{n}I',b,z+155)
                c['viewReferences']+=n
                c['viewIdsComparable']+=n if vi is not None else 0
                if vi is not None:
                    good=[j in vi for j in ids]
                    c['viewIdsMatch']+=sum(good)
                    c['viewRecordsAllMatch']+=all(good) and bool(ids)
                    c['shiftedViewIdsMatch']+=sum(j+1 in vi for j in ids)
                    c['viewIds199']+=sum(j==199 for j in ids)
                    if not all(good):
                        no_view_matches.append([d[:8],i,code,a,[j for j,m in zip(ids,good) if not m]])
                elif n:
                    c['viewGroupsUnavailable']+=1
                rows.append([d,i,code,a,z,z+151,z+155,p,want,next_z,k,following,n])
    for c in by_code.values():
        counts.update({k:v for k,v in c.items() if k!='dimensionDeclarations'})
    data=json.dumps(rows,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=counts,byCode=by_code,widths=[[*k,x] for k,x in sorted(widths.items())],
                          absentViewIds=no_view_matches,rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
