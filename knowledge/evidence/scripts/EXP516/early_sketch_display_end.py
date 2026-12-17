"""EXP-516. Locate older sketch trailers using their entity ID bounds."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,192,203)]
from arrays import arrays,inputs,u32
from virtual import recover
from feature_nodes import string

# Offset of the first trailer word, point-ID word and CString.
LAYOUT={4700:(8,16,78),5000:(8,16,78),7000:(12,20,88),8000:(12,20,88)}
WORDS=(struct.pack('<2H',1,1),struct.pack('<2H',2,1))
MARK=re.compile(b'\xff\xfe\xff')


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def max_ids(b,rows,off):
    return max((v for r in rows if 0<(v:=u32(b,r[1]+off))<0xffffffff),default=0)


def report(root,maps,paths):
    by=defaultdict(list)
    seen=set()
    for path in paths:
        for d,i,code,a,p,n,members,footers,last in load(path)['lists']:
            if code not in LAYOUT:
                continue
            assert (d,i,p) not in seen
            seen.add((d,i,p))
            by[d,i].append((a,p,members[-1][-1],last))
    counts=defaultdict(Counter)
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if code not in LAYOUT:
            continue
        flag_at,id_at,cs_at=LAYOUT[code]
        g=counts[code]
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (items:=by.pop((d,i),[])):
                continue
            ordinary=list(arrays(b,code))
            repaired,_=recover(b,code,ordinary)
            lookup={r[0]:r for r in ordinary+[x[0] for x in repaired]}
            for a,p,end,last in items:
                _,_,points,lines,arcs,_=lookup[a]
                mp=max_ids(b,points,6)
                ml=max_ids(b,lines,4)
                g['lists']+=1
                options=[]
                for hit in MARK.finditer(b,end+345,min(end+900,len(b))):
                    q=hit.start()
                    x=q-cs_at
                    if x-end<268:
                        continue
                    try:
                        e,text=string(b,q)
                    except(AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                        continue
                    if len(text)>128 or any(not char.isprintable() for char in text):
                        continue
                    if b[x+flag_at:x+flag_at+4] not in WORDS:
                        continue
                    v,w=struct.unpack_from('<2I',b,x+id_at)
                    if not (1<=v-mp<=4 and 1<=w-ml<=4):
                        continue
                    for shift in (-2,2):
                        g['wordsShifted']+=b[x+flag_at+shift:x+flag_at+shift+4] in WORDS
                        vv,ww=struct.unpack_from('<2I',b,x+id_at+shift)
                        g['idPairShifted']+=1<=vv-mp<=4 and 1<=ww-ml<=4
                    options.append([x,q,e,v-mp,w-ml,len(text),u32(b,x)==0])
                if len(options)==1:
                    x,q,e,dp,dl,nchars,zero=options[0]
                    g['uniqueTrailer']+=1
                    g['pointIdDelta'+str(dp)]+=1
                    g['lineIdDelta'+str(dl)]+=1
                    g['footerSize'+str(x-end)]+=1
                    g['emptySketchCString']+=nchars==0
                    g['firstU32Zero']+=zero
                    g['priorModernTrailer']+=bool(last)
                    g['priorModernTrailerAgrees']+=bool(last and x==last[0] and q==last[1])
                else:
                    g['noTrailer']+=not options
                    g['ambiguousTrailer']+=len(options)>1
                result.append([d,i,code,a,p,end,flag_at,id_at,options])
    assert not by
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},lists=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:3]),list(map(Path,sys.argv[3:]))),
                     sort_keys=True,indent=2))
