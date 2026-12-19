"""Check the same sketch-name counts before a literal, rather than short, Rotation tag."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

CL=re.compile(rb'\xff\xff\x01\x00(..)(mo[A-Za-z]*(?:Revol|ReV)[A-Za-z_]+)')
SHIFTS=(-4,-2,2,4)


def literal_boundary(b,z):
    for h in CL.finditer(b,max(0,z-64),z):
        if h.start(2)+struct.unpack('<H',h[1])[0]==z and h.end()==z:
            return h.start()


def counted(b,start,z,owner,*,shift_count=0,shift_pair=0,shift_count_value=0):
    for n in range(1,min((z-start-22)//24,512)+1):
        p=z-24*n
        tag,ctx,fr,doc,ident,t,key,w=old.RECORD.unpack_from(b,p)
        if not (old.high(tag) and ctx<0x7fff and old.high(fr) and 0<doc<0x7fff and
                ident==owner and old.second(t) and 0<key<100000 and w==0):
            return
        q=p-22
        if n<3 or old.u32(b,q+16) or old.u16(b,q+20+shift_count)+shift_count_value!=n:
            continue
        if struct.unpack_from('<2I',b,q+8+shift_pair)!=(owner,t):
            continue
        rows=[]
        for a in range(p,z,24):
            tg,c0,f,d,i0,t0,k,flag=old.RECORD.unpack_from(b,a)
            if shift_pair:
                i0,t0=struct.unpack_from('<2I',b,a+8+shift_pair)
            if not (c0,f,d,i0,t0)==(ctx,fr,doc,owner,t) or not 0<k<100000 or flag or not old.high(tg):
                break
            rows.append([a,tg,k])
        if len(rows)==n:
            return q,rows


def run(fixtures,maps,out,mode):
    by=defaultdict(Counter)
    seen=set()
    rows=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if h in seen or mode=='code9000' and c!=9000:
            continue
        seen.add(h)
        stat=by[c]
        stat['parts']+=1
        k=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if not k:
            continue
        K={(int(v.get('id')),v.get('Name')):(v.tag,v.get('Type'))for v in xml(k)
           if v.get('id') and v.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            try:
                F=[(a,z,k,K[k,n]) for a,z,k,n in candidates(b,features_tag(b))if (k,n)in K]
            except BAD:
                continue
            for (a,start,owner,t0),(stop,_,next_id,t1) in zip(F,F[1:]):
                if t0[0]!='Sketch' or t1[1] not in ROTATION_TYPES:
                    continue
                z=literal_boundary(b,stop)
                if z is None:
                    continue
                stat['literalStarts']+=1
                q=counted(b,start,z,owner)
                if q is None:
                    continue
                header,leaf=q
                stat['literalStartsWithCountedNames']+=1
                stat['literalLeafRows']+=len(leaf)
                args=(b,start,z,owner)
                stat['shiftedCount']+=sum(bool(counted(*args,shift_count=x))for x in SHIFTS)
                stat['shiftedOwnerPair']+=sum(bool(counted(*args,shift_pair=x))for x in SHIFTS)
                stat['changedCount']+=sum(bool(counted(*args,shift_count_value=x))for x in (-1,1))
                stat['adjacentFeatureOwner']+=bool(counted(b,start,z,next_id))
                rows.append([h,s['id'],c,a,start,header,z,stop,len(leaf)])
    totals=Counter()
    for stat in by.values():
        totals.update(stat)
    d=dict(counts=totals,byCode=by,rows=sorted(rows))
    out.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(totals,sort_keys=True))


if __name__=='__main__':
    base,root,maps,out=map(Path,sys.argv[1:5])
    sys.path[:0]=[str(base/f'EXP{n}')for n in (183,191,203,1290)]
    from arrays import inputs
    from feature_nodes import xml,candidates,features_tag
    import check_counted_sketch_names as old
    from check_revolve_sketch_names import BAD,ROTATION_TYPES
    run(root,maps,out,sys.argv[5] if len(sys.argv)>5 else 'code9000')
