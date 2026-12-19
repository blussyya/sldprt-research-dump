"""Compare the old forward-reference body after three native naming words."""
from collections import Counter,defaultdict
from bisect import bisect_right
import json
import lzma
from pathlib import Path
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}') for n in (183,203,1160)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from read_copied_native_word_candidates import name

UINT=struct.Struct('<I')
TAGS=struct.Struct('<3H')
CONFIG=re.compile(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures$',re.I)
SHIFT=(-4,-2,2,4)

def run(root,maps,source,out):
    original=source.name!='-'
    prior=json.loads((S/'EXP1195'/'original-forward-reference-checks.json').read_text())['rows']
    existing=defaultdict(set)
    for h,i,_,_,_,_,_,target,_,_,cfg,_ in prior:
        existing[h,i,cfg].add(target)
    native={(h,i,a):(ty,width,seq) for h,i,a,ty,width,seq,_ in
            json.loads(lzma.decompress((S/'EXP1160'/'original-copied-native-words.json.xz').read_bytes()))}
    wanted=defaultdict(list)
    if original:
        for h,i,a,z in json.load(source.open()):
            wanted[h,i].append((a,z))
    C=Counter();result=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if not 4700<=code<=19000 or (not original and h.startswith('118a3cb0')):
            continue
        marker=struct.pack('<iiII',-12345,-12345,0,code)
        pattern=re.compile(re.escape(marker))
        kw=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        keys={(int(q.get('id')),q.get('Name')):q.tag for q in xml(kw) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            cand=wanted.pop((h,i),[]) if original else [(r.start()-90,r.start()+32) for r in pattern.finditer(b)]
            if not cand:
                continue
            spec=CONFIG.fullmatch(s['name'])
            if not spec:
                continue
            cfg=int(spec[1])
            try:N=[(a,j,keys[j,n]) for a,z,j,n in candidates(b,features_tag(b))if(j,n)in keys]
            except (AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error):
                continue
            index={j:(a,kind) for a,j,kind in N};at=[a for a,j,kind in N]
            for a,z in cand:
                C['candidate']+=1
                if a<28 or z+4>len(b) or z-a!=122 or b[a+90:a+106]!=marker:
                    continue
                if b[a:a+74]!=bytes(74) or b[a+106:a+118]!=bytes(12):
                    continue
                C['zeroBrackets']+=1
                if not all(0x8000<=x<0xffff for x in TAGS.unpack_from(b,a+118)):
                    continue
                prev=name(b,a-12)
                if not prev or prev['owner'] not in index:
                    continue
                src=prev['owner']
                q=bisect_right(at,a)-1
                if q<0 or N[q][2]!='Sketch':
                    continue
                own=N[q][1]
                target=UINT.unpack_from(b,a+74)[0]
                if target not in index or index[target][0]<=a or UINT.unpack_from(b,a+82)[0]!=cfg:
                    continue
                if any(UINT.unpack_from(b,a+74+d)[0]in index for d in SHIFT):
                    continue
                C['sameConfigForward']+=1
                old=native.get((h[:8],i,a-12))
                words=struct.unpack_from('<3i',b,a-12)
                type83=bool(old and old[0]==83 and old[1]==3 and tuple(old[2])==words)
                same=existing[h[:8],i,cfg]=={target}
                C['sameExp1195Target']+=same
                C['sameExp1160Type83']+=type83
                cfgShift=sum(UINT.unpack_from(b,a+82+d)[0]==cfg for d in SHIFT)
                C['cfgShiftNonzero']+=bool(cfg and cfgShift)
                r=dict(file=h,stream=i,code=code,at=a,end=z,owner=src,sketch=own,config=cfg,
                       target=target,targetKind=index[target][1],distance=index[target][0]-a,
                       sameExp1195Target=same,sameExp1160Type83=type83,nativeWords=words if type83 else None,
                       configurationShifted=cfgShift)
                result.append(r)
    assert not wanted
    out.write_text(json.dumps(dict(counts=C,rows=sorted(result,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
