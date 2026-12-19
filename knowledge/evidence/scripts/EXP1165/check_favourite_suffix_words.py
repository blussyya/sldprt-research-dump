"""Check the isolated trailing word before the next typed display record."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,330)]
from arrays import inputs
from external_document_spans import declaration

M=declaration('moVisualProperties_c')
EMPTY=bytes.fromhex('fffeff00')


def main(root,maps,bounds,stats,proof):
    jobs=defaultdict(list)
    for h,i,c,a,z,kind in json.loads(bounds.read_text())['scopes']:
        jobs[h,i].append((c,a,z,kind))
    out=[]
    counts=Counter()
    modes=Counter()
    ends=Counter()
    color=Counter()
    for f in inputs(root,maps):
        h=f['sha']
        values={}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            a=s['data'].find(M)
            if a>=0 and a+len(M)+4<=len(s['data']):
                values[s['name']]=struct.unpack_from('<I',s['data'],a+len(M))[0]&0xffffff
        for s in f['streams']:
            i,b=s['id'],s['data']
            material=values.get(s['name'].removesuffix('-ResolvedFeatures'))
            for c,a,z,kind in jobs.pop((h,i),[]):
                first=a+(374 if c>=11000 else 330 if c>=9000 else 314)
                p=z-(10 if c>=15000 else 6)
                assert b[first-4:first]==EMPTY and first<=z-16 and z-16<=p<p+4<=z
                counts['frames']+=1
                if b[z-16:p]+b[p+4:z]!=bytes(12):
                    counts['rejectedLast16']+=1
                    continue
                counts['isolatedWord']+=1
                v=struct.unpack_from('<I',b,p)[0]
                if v:
                    counts['nonzeroWord']+=1
                    shift=[k for k in (-4,-2,2,4)if b[z-16:p+k]+b[p+k+4:z]==bytes(12)]
                    for dx in shift:counts['shift'+str(dx)]+=1
                    counts['nonzeroWithNoShift']+=not shift
                    if material is not None:
                        color['matched']+=v&0xffffff==material
                        color['checked']+=1
                modes['leadingRunAllZero']+=b[first:z-16]==bytes(z-16-first)
                ends[kind]+=1
                out.append([h[:8],i,c,first,z,p,v])
    assert not jobs
    stats.write_text(json.dumps(dict(counts=counts,leadingModes=modes,nextRecords=ends,
                                 partColorControl=color),indent=1,sort_keys=True)+'\n')
    proof.write_bytes(lzma.compress(json.dumps(sorted(out),separators=(',',':')).encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
