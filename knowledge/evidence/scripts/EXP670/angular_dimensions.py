import collections,json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192,537)]
from arrays import arrays,inputs
from virtual import recover
from tolerance_in_sketch_lists import newwalk

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
rows=[]
stats=collections.Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        try:
            a=list(arrays(b,c))
            extra,_=recover(b,c,a)
        except BAD:
            continue
        sketches=sorted(a+[r[0] for r in extra],key=lambda x:x[0])
        for j,(a,z,*_) in enumerate(sketches):
            end=sketches[j+1][0] if j+1<len(sketches) else len(b)
            if z+38>=end or b[z:z+30]!=bytes(30) or b[z+30:z+38]==bytes(8):
                continue
            try:
                _,groups,_=newwalk(b,z+30,c,end)
            except BAD:
                continue
            for _,_,rs in groups:
                for R in rs:
                    st,h,v,o,f,end,kind,ty,mode,flag,_,handles,tol=R
                    if ty!=2 or kind not in (None,'sgAnglDim') or tol or len(handles)!=2:
                        continue
                    stats['candidate']+=1
                    rows.append([d,s['id'],c,a,st,h,v,o,f,end,kind,mode,flag,handles])
Path(sys.argv[3]).write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')
print(dict(stats))
