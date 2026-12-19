"""Select open bytes after already framed feature owner and stamp words."""
from importlib.util import spec_from_file_location, module_from_spec
import json
import lzma
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent
spec = spec_from_file_location('prior_atlas', BASE/'EXP1180'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183,1160)]
from arrays import inputs
from read_copied_native_word_candidates import name


def main(root, maps, output):
    prior = [{(h,i): rows for h,i,j,rows in atlas.checked(n,'delta') if j is None}
             for n in atlas.ATLAS_DELTAS]
    ledger = {(h,i): rows for h,i,rows in atlas.read(186,'ledger')}
    scopes=[]
    for f in inputs(root,maps):
        h=f['sha']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            chain=ledger[h[:8],i]
            for p in prior:
                if d:=p.get((h[:8],i)):
                    chain=atlas.merge(chain,d,len(b))
            for j,(a,z,label,*_) in enumerate(chain):
                if label!='outside' or z-a<4 or j<4:
                    continue
                if [w[2]for w in chain[j-2:j]]!=['copiedNamingLink.featureId','copiedNamingLink.savedSecond']:
                    continue
                if not name(b,a):
                    continue
                after=chain[j+1][2] if j+1<len(chain) else None
                scopes.append((h,i,a,z,after))
    output.write_bytes(lzma.compress(json.dumps(sorted(scopes),separators=(',',':')).encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
