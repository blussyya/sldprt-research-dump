"""Select Net topology runs before checking native names."""
from collections import defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP1235'))
from check_direct_name_run_continuations import inputs, package


def main(fixtures,maps,out):
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    rows=defaultdict(set)
    for f in inputs(fixtures,maps):
        digest,code=f['sha'],f['version']
        if digest in original or int(digest[:2],16)>=16:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            anchors,_,_=package(s['data'])
            for run in anchors.values():
                a,z=run[0][0]+16,run[-1][0]+16
                if a<z:
                    rows[digest,code,s['id']].add((a,z))
    gaps=[[d,c,i,'Config-N-ResolvedFeatures',a,z,'topologyReference.namingSavedSecond',
           'directNameCopyFrame.precedingWordsUnknown',None]
          for (d,c,i),pairs in sorted(rows.items()) for a,z in sorted(pairs)]
    out.write_text(json.dumps({'rows':gaps},separators=(',',':'))+'\n')
    print(len({d for d,_,_ in rows}),len(rows),len(gaps),sum((z-a)//20 for _,_,_,_,a,z,*_ in gaps))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
