"""EXP-518. Read the inline character format before a display handle."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,336,503,508,510,514)]
from feature_nodes import string
from post_favourite_settings import IDENTITY
from sketch_display_list import CLASS,HANDLE_CLASSES,tag,bounds,u16,inputs
from display_handle_repeats import WIDTH,strings
from display_favourite_spans import WORDS
from sequential_display_lists import checked_member
from ordinary_display_lists import trailer

FONT=b'\xff\xff\x01\x00\x0e\x00utCharFormat_c'
WIDE=b'\xff\xfe\xff'


def payload(b,z,stop):
    if not b.startswith(WIDE,z):
        return
    try:
        q,name=string(b,z)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
        return
    if 1<=len(name)<=80 and q+62<=stop and all(x.isprintable() for x in name):
        return q,q+62


def style(b,p,code,stop,seeds):
    if not (mark:=bounds(b,p,code)):
        return
    h0,n=mark
    at=p+296+4*n
    if at+8>=stop or b[at-4:at]!=bytes((1,0,0,0)):
        return
    try:
        z,t=tag(b,at,stop)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
        return
    if t[2] not in ('class','declaration') or t[2]=='declaration' and t[3]!='utCharFormat_c':
        return
    if not (observed:=payload(b,z,stop)):
        return
    q,body=observed
    if t[2]=='class' and b[z:body] not in seeds:
        return
    h=h0+body-at
    try:
        k,tt=tag(b,h,stop)
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
        return
    if tt[2] not in ('class','declaration') or tt[2]=='declaration' and not tt[3].startswith(HANDLE_CLASSES):
        return
    if not (ts:=strings(b,k+WIDTH[code])):
        return
    f=ts[-1]+310
    if not (f+152<=stop and 0x8000<=u16(b,f)<0xffff and b.startswith(WORDS,f+2)
            and b.startswith(IDENTITY,f+80)):
        return
    j=b.rfind(CLASS,max(0,p-65),p)
    if j<0 or j+6+u16(b,j+4)!=p:
        j=p-2
    if j<2 or j+2>p:
        return
    if j==p-2:
        if not 0x8000<=u16(b,j)<0xffff:
            return
        name=None
    else:
        v=b[j+6:p]
        if not v.startswith(b'moDisplay') or not v.endswith(b'Dim_c'):
            return
        name=v.decode('ascii')
    return [j,p,name,n,h0,h,k,tt[2],0,ts,f,f+2,f+10,[at,z,q,body,t[2]]]


def report(root,maps,offsets):
    by=defaultdict(list)
    for r in json.loads(lzma.decompress(offsets.read_bytes()))['incomplete']:
        by[r[0],r[1]].append(r)
    count=Counter()
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (tasks:=by.pop((d,i),[])):
                continue
            known=set()
            for m in re.compile(re.escape(FONT)).finditer(b):
                if x:=payload(b,m.end(),len(b)):
                    known.add(b[m.end():x[1]])
            for _,_,_,a,p,n,steps in tasks:
                count['remainingLists']+=1
                found=[row+[None] for row in steps]
                while len(found)<n:
                    end=found[-1][-2]
                    candidates=[]
                    for q in range(end+260,min(end+1400,len(b)-540)):
                        if b[q:q+8]!=bytes(8):
                            continue
                        try:
                            y=style(b,q,code,len(b),known)
                            normal=checked_member(b,q,code,len(b))
                        except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                            continue
                        if bool(y)!=bool(normal):
                            candidates.append(y or normal+[None])
                    if len(candidates)!=1:
                        count['unclosed']+=1
                        break
                    found.extend(candidates)
                if len(found)!=n:
                    continue
                last=trailer(b,found[-1][-2],len(b),code)
                count['listsChecked']+=1
                count['members']+=n
                count['followingSketchTrailer']+=bool(last)
                for r in found:
                    if not (span:=r[-1]):
                        continue
                    a0,z,q,e,mode=span
                    count['inlineCharacterFormat']+=1
                    count['literalCharacterFormat']+=mode=='declaration'
                    count['shortTagMatchingLiteralPayload']+=mode=='class'
                    count['stylePayloadLength'+str(e-z)]+=1
                    count['handleShift'+str(r[5]-r[4])]+=1
                    count['shiftedIdentity']+=sum(b.startswith(IDENTITY,r[-2]+70+dx) for dx in (-2,2))
                result.append([d,i,code,a,p,n,found,last])
    assert not by
    return dict(totals=count,lists=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
