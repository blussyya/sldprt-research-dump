"""EXP-512. Compare the annotation character records with the saved Unicode caption."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203)]
from arrays import inputs,u16
from feature_nodes import string


def declaration(name):
    value=name.encode('ascii')
    return struct.pack('<HHH',65535,1,len(value))+value


CAPTION=declaration('moGenericText_c')
CONTAINER=declaration('moGenTextDataList_c')+declaration('suObArray')
HEAD=declaration('moTextDataLineHead_c')
CHAR=declaration('moTextDataChar_c')
SEPARATORS=[declaration(name) for name in ('moGenericText_c','moAttachPointData_c',
                                          'moTextDataCustomProperty_c','moTextDataInsertAnno_c')]
WIDE=b'\xff\xfe\xff'


def run(root,maps):
    counts=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        g=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            for hit in re.compile(re.escape(CAPTION)).finditer(b):
                a,p=hit.span()
                g['captionDeclarations']+=1
                if not b.startswith(WIDE,p):
                    continue
                try:
                    q,caption=string(b,p)
                except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                    continue
                start=b.find(CONTAINER,q,min(q+3000,len(b)))
                if start<0:
                    continue
                arr_end=start+len(CONTAINER)
                n=u16(b,arr_end)
                if not b.startswith(HEAD,arr_end+2):
                    continue
                head=arr_end+2
                first=b.find(CHAR,head+len(HEAD),min(head+5000,len(b)))
                if first<0:
                    continue
                source=caption.encode('utf-16le')
                units=len(source)//2
                cc=first+len(CHAR)
                widths=Counter()
                extents=[]
                g['captionsWithCharacterClass']+=1
                g['captionUnits']+=units
                g['listCount']+=n
                g['captionToTextList'+str(start-q)]+=1
                end=min([min(cc+max(10,n)*200,len(b)),
                         *[k for token in SEPARATORS if (k:=b.find(token,cc))>=0]])
                tt=u16(b,cc+38)
                repeated=[]
                if 0x8000<=tt<0xffff:
                    repeated=[(m.start(),m.start()+2) for m in re.compile(re.escape(
                        struct.pack('<H',tt))).finditer(b,cc+38,end)]
                bank=defaultdict(list)
                for j,r in [(first,cc),*repeated]:
                    x,y=struct.unpack_from('<2I',b,r)
                    dims=struct.unpack_from('<4f',b,r+8)
                    if j!=first and not (x==y and x<units
                                         and all(math.isfinite(v) and abs(v)<=1000 for v in dims)):
                        continue
                    g['rowCandidates']+=1
                    g['literalRows']+=j==first
                    if x!=y or x>=units:
                        g['sourceIndexUnavailable']+=1
                        continue
                    w=source[2*x:2*x+2]
                    for off in (34,36,38):
                        g['matchedWordAt'+str(off)]+=b[r+off:r+off+2]==w
                    if b[r+36:r+38]!=w:
                        g['characterMismatch']+=1
                        continue
                    g['verifiedGlyphs']+=1
                    g['visibleGlyphStartsAtZero']+=x==0
                    if j!=first:
                        g['shortReuseMatches']+=1
                    if extents:
                        widths[r-extents[-1][1]]+=1
                    extents.append([j,r,r+38,x])
                    f0,f1,f2,f3=struct.unpack_from('<4I',b,r+8)
                    bank[f0,f2,f3,w].append(f1)
                for vals in bank.values():
                    if len(vals)>1:
                        g['repeatedGlyphStyleGroups']+=1
                        g['repeatedStyleSecondWordConstant']+=len(set(vals))==1
                # Do not include note text or glyph values in the published offsets.
                rows.append([d,i,code,a,p,q,start,arr_end,n,head,first,cc,extents,
                             [[k,v] for k,v in sorted(widths.items())]])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},annotations=sorted(rows))


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
