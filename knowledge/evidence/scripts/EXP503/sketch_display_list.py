"""EXP-503. Read the displayed-dimension list after form-3 relation groups."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (188, 271, 305)]
from display_handle_repeats import WIDTH, bounds, inputs, strings, u16
from display_favourite_spans import WORDS
from references import tag

SIGNATURE = re.compile(rb'\0{8}\x40[\x20\x28\x38]\0{6}\xff\xff\0\0\x01\xff\xff')
CLASS = b'\xff\xff\x01\0'
HANDLE_CLASSES = ('moSkDimHandle', 'moFeatureDimHandle')
FOOTERS = {10000: (420,), 11000: (424, 463), 12000: (424,),
           13000: (424,), 14000: (424, 463), 15000: (428, 463),
           16000: (428, 463), 17000: (428, 463), 18000: (428,)}


def display(b, p, code):
    j = b.rfind(CLASS, max(0, p-65), p)
    name = None
    if j >= 0 and j+6+u16(b,j+4) == p:
        name = b[j+6:p].decode('ascii')
        if not (name.startswith('moDisplay') and name.endswith('Dim_c')):
            return
    else:
        j = p-2
        if j < 0 or not 0x8000 <= u16(b,j) < 0xffff:
            return
    if not (q := bounds(b,p,code)):
        return
    h0, nv = q
    options = []
    for extra in (0,10):
        h=h0+extra
        try:
            k,item=tag(b,h,len(b))
        except (AssertionError, IndexError, UnicodeError, struct.error, ValueError):
            continue
        if item[2] not in ('class','declaration'):
            continue
        child=item[3] if item[2]=='declaration' else None
        if child and not child.startswith(HANDLE_CLASSES):
            continue
        for extension in ((0,4) if code==13000 else (0,)):
            text = strings(b,k+WIDTH[code]+extension)
            if not text:
                continue
            f=text[-1]+310
            if not (f+10 <= len(b) and 0x8000 <= u16(b,f) < 0xffff
                    and b.startswith(WORDS,f+2)):
                continue
            options.append([j,p,name,nv,h0,h,k,child,extension,text,f,f+10])
    return options[0] if len(options)==1 else None


def report(root,maps,source):
    by = defaultdict(list)
    for row in json.loads(lzma.decompress(source.read_bytes()))['ranges']:
        by[row[0],row[1]].append(row)
    totals=Counter()
    codes=defaultdict(Counter)
    lists=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            for relation in by.pop((d,i),[]):
                z=relation[4]
                g=codes[code]
                g['tripleEnds']+=1
                for shift in (-2,2):
                    q=z+shift
                    g['shiftedTrailerPrefix']+=b[q:q+10]==bytes(10) and 0x8000<=u16(b,q+10)<0xffff
                assert b[z:z+10]==bytes(10)
                o,n=struct.unpack_from('<HH',b,z+10)
                assert 0x8000<=o<0xffff and 1<=n<128
                first,_=tag(b,z+14,len(b))
                signature=b[first:first+23]
                assert SIGNATURE.fullmatch(signature)
                found=[]
                for hit in re.compile(re.escape(signature)).finditer(b,first,min(z+18000,len(b))):
                    p=hit.start()
                    if found and p-found[-1][1]>2750:
                        break
                    if r:=display(b,p,code):
                        found.append(r)
                assert len(found)==n and found[0][0]==z+14
                g['checkedLists']+=1
                g['listEntries']+=n
                for j,p,name,nv,h0,h,k,child,ext,t,fav,end in found:
                    g['literalOuterClass']+=bool(name)
                    g['literalHandleClass']+=bool(child)
                    g['handlePlusTen']+=h-h0==10
                    g['handlePayloadPlusFour']+=ext==4
                    g['countedViews']+=nv
                    g['shiftedCStrings']+=sum(strings(b,t[0]+shift) is not None for shift in (-2,2))
                    g['shiftedFavourite']+=sum(0x8000<=u16(b,fav+shift)<0xffff
                                                and b.startswith(WORDS,fav+shift+2) for shift in (-2,2))
                for l,r in zip(found,found[1:]):
                    post=r[0]-l[-1]
                    g['siblings']+=1
                    g['siblingFooterWidth'+str(post)]+=1
                    g['siblingFooterNotInCodeTable']+=post not in FOOTERS[code]
                lists.append([d,i,code,z,n,found])
    assert not by
    for g in codes.values():
        totals.update(g)
    return dict(totals=totals,byCode=codes,lists=sorted(lists))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
