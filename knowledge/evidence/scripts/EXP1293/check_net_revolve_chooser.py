"""Check the literal contour chooser paired with the Net revolve name table."""
from collections import Counter
from pathlib import Path
import json
import lzma
import re
import struct
import sys

CHOOSER=b'\xff\xff\x01\x00\x12\x00moContourChooser_c'
SHIFT=(-4,-2,2,4)


def chooser(b,p,q,owner,sec,*,move=0,move_count=0,alternate=0):
    if not b.startswith(CHOOSER,p+move):
        return
    d=p+len(CHOOSER)
    n=u16(b,d+move_count)+alternate
    if not 1<=n<=32:
        return
    a=d+2
    groups=[]
    items=[]
    for j in range(n):
        if not high(u16(b,a)):
            return
        count=u16(b,a+2)
        if not 1<=count<=64:
            return
        current=a
        a+=4
        group=[]
        for _ in range(count):
            if a+142>q or not high(u16(b,a)) or b[a+2:a+14]!=PFX:
                return
            if b[a+22:a+38]!=KEY or b[a+38:a+40]!=bytes(2) or b[a+134:a+142]!=bytes(8):
                return
            p0=a+40
            for k,w in enumerate((22,24,24,24)):
                tag,context,fr,doc=struct.unpack_from('<4H',b,p0)
                if not (high(tag) and context<0x7fff and high(fr) and 0<doc<0x7fff):
                    return
                v,s,key=struct.unpack_from('<3I',b,p0+8)
                if v!=owner or s!=sec or b[p0+20:p0+w]!=bytes(w-20):
                    return
                group.append(p0+8)
                items.append((p0+8,v,s,key))
                p0+=w
            a+=142
        if a+66>q or u16(b,a)!=1 or not high(u16(b,a+2)) or u32(b,a+4)!=1:
            return
        if u32(b,a+40)!=1 or u32(b,a+46)!=j+1:
            return
        groups.append([current,count,a,a+66,group])
        a+=66
    if q-a!=22 or u32(b,a)!=1:
        return
    return groups,items,a


def main(base,fixtures,maps,prior,out):
    wanted={(r[0],r[1]):r for r in json.loads(lzma.decompress(prior.read_bytes()))['rows']}
    counts=Counter()
    result=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            i=s['id']
            if (h,i) not in wanted:
                continue
            _,_,_,sketch,start,q,z,stop,n=wanted.pop((h,i))
            b=s['data']
            kw=next(v for v in f['streams'] if v['type'] in ('KeyWords','KeyWords__ZLB'))
            K={(int(v.get('id')),v.get('Name')):(v.tag,v.get('Type')) for v in xml(kw)
               if v.get('id') and v.get('Name')}
            F={a:(w,k,K[k,name])for a,w,k,name in candidates(b,features_tag(b)) if (k,name)in K}
            body,owner,kind=F[sketch]
            _,next_id,next_kind=F[stop]
            assert body==start and kind[0]=='Sketch' and next_kind[1] in ROTATION_TYPES
            r=counted(b,start,z,owner)
            assert r and r[0]==q and len(r[1])==n
            _,leaf=r
            sec=u32(b,q+12)
            choices=[]
            for m in re.compile(re.escape(CHOOSER)).finditer(b,start,q):
                counts['literalChooserCandidates']+=1
                p=m.start()
                if (v:=chooser(b,p,q,owner,sec)):
                    choices.append([p,v])
            counts['ambiguousChooserCandidates']+=len(choices)>1
            if len(choices)!=1:
                continue
            p,(groups,items,end)=choices[0]
            counts['closedChoosers']+=1
            counts['countedContourGroups']+=len(groups)
            counts['countedEdges']+=sum(x[1] for x in groups)
            counts['sameSketchContourNames']+=len(items)
            counts['movedChooserStarts']+=sum(bool(chooser(b,p,q,owner,sec,move=x)) for x in SHIFT)
            counts['movedChooserCounts']+=sum(bool(chooser(b,p,q,owner,sec,move_count=x)) for x in SHIFT)
            counts['changedChooserCounts']+=sum(bool(chooser(b,p,q,owner,sec,alternate=x)) for x in (-1,1))
            counts['wrongChooserOwner']+=bool(chooser(b,p,q,next_id,sec))
            counts['shiftedNameOwnerSeconds']+=sum(struct.unpack_from('<2I',b,a+x)==(ident,second)
                                                   for a,ident,second,_ in items for x in SHIFT)
            keys={key for _,_,_,key in items}
            counts['distinctContourKeys']+=len(keys)
            counts['tableLeavesCompared']+=len(leaf)
            counts['tableLeavesCopyingContourKeys']+=sum(k in keys for _,_,k in leaf)
            counts['tableKeysMinusOneHit']+=sum(k-1 in keys for _,_,k in leaf)
            counts['tableKeysPlusOneHit']+=sum(k+1 in keys for _,_,k in leaf)
            counts['tableKeyInMultipleContourGroups']+=sum(
                sum(any(o in offsets and v==k for o,_,_,v in items) for *_,offsets in groups)>1
                for _,_,k in leaf)
            result.append([h,i,c,sketch,start,p,end,q,z,stop,groups])
    assert not wanted
    assert len(result)==1 and counts["sameSketchContourNames"]==140
    out.write_text(json.dumps(dict(counts=counts,rows=sorted(result)),sort_keys=True,
                              separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':
    base,fixtures,maps,prior,out=map(Path,sys.argv[1:])
    sys.path[:0]=[str(base/f'EXP{n}')for n in (183,191,192,203,804,1290)]
    from arrays import inputs,u16,u32
    from feature_nodes import xml,candidates,features_tag
    from read_repeated_contours import PFX,KEY
    from check_counted_sketch_names import high
    import check_counted_sketch_names as old
    import check_literal_revolve_transfer as literal
    from check_revolve_sketch_names import ROTATION_TYPES
    literal.old=old
    counted=literal.counted
    main(base,fixtures,maps,prior,out)
