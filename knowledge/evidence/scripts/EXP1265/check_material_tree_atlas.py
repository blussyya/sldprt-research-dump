"""Identify the existing whole-stream gaps for MATERIALTREE."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json
import lzma
import sys


def main(prior,out):
    spec=spec_from_file_location('prior_coverage',prior)
    atlas=module_from_spec(spec)
    spec.loader.exec_module(atlas)
    wanted={}
    for sha,(code,_,_,_,streams) in atlas.read(186,'atlas').items():
        for i,(kind,size,_) in enumerate(streams):
            if kind.upper()=='MATERIALTREE':
                wanted[sha[:8],i]=(sha,code,size)
    ledger={(sha,i):x for sha,i,x in atlas.read(186,'ledger') if (sha,i) in wanted}
    for code in atlas.ATLAS_DELTAS:
        for sha,i,j,patch in atlas.checked(code,'delta'):
            key=(sha,i)
            if j is None and key in wanted:
                ledger[key]=atlas.merge(ledger[key],patch,wanted[key][2])
    rows=[]
    for key,(h,c,n) in wanted.items():
        assert ledger[key]==[[0,n,'outside',169]] or all(
            r[2]=='outside' for r in ledger[key])
        assert sum(z-a for a,z,_,*_ in ledger[key])==n
        rows.append([h,key[1],c,0,n])
    out.write_bytes(lzma.compress((json.dumps(sorted(rows),separators=(',',':'))+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
