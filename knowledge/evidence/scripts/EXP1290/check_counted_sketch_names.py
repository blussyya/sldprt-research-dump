"""Read counted sketch-name rows before the next indexed feature."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BAD=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
SHIFT=(-4,-2,2,4)
ALLOWED={532,756,764}
RECORD=struct.Struct('<4H4I')
NAME_NODE=struct.Struct('<4H2I')
WIDE=b'\xff\xfe\xff'


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def high(x):
    return 0x8000<x<0xffff


def second(x):
    return 725846400<=x<2145916800


def field(out,a,z,k):
    if a<z:
        out.append([a,z,k])


def read_at(b,q,end,owner,*,shift_count=0,change_count=0,shift_name=0):
    """The first 22-byte row precedes counted 24-byte rows and a short tag."""
    if q<0 or q+46>end or end+2>len(b) or not high(u16(b,end)):
        return
    if u32(b,q+16)!=0:
        return
    p=q+22
    count=u16(b,q+20+shift_count)+change_count
    if not 3<=count<=512 or p+24*count!=end:
        return
    j,sec=struct.unpack_from('<2I',b,q+8+shift_name)
    if j!=owner or not second(sec):
        return
    rows=[]
    shared=None
    for _ in range(count):
        tag,ctx,fr,doc,ident,time,key,zero=RECORD.unpack_from(b,p)
        if not high(tag) or not high(fr) or not 0<doc<0x7fff or ctx>=0x7fff:
            return
        if shift_name:
            ident,time=struct.unpack_from('<2I',b,p+8+shift_name)
        if ident!=owner or time!=sec or not 0<key<100000 or zero:
            return
        if shared is None:
            shared=(ctx,fr,doc)
        if (ctx,fr,doc)!=shared:
            return
        rows.append([p,tag,key])
        p+=24
    return q,count,rows,sec


def close_before(b,start,tag,owner):
    end=tag-2
    if not start+70<=end or not high(u16(b,end)):
        return
    for n in range(1,min(512,(end-start)//24)+1):
        p=end-24*n
        if p<start+22:
            return
        c0,ctx,fr,doc,fid,sec,key,tail=RECORD.unpack_from(b,p)
        if not high(c0) or not high(fr) or not 0<doc<0x7fff or ctx>=0x7fff:
            return
        if fid!=owner or not second(sec) or not 0<key<100000 or tail:
            return
        q=p-22
        if candidate:=read_at(b,q,end,owner):
            return candidate


def close_inside(b,start,stop,owner):
    """Try the same counted fields without the following-feature anchor."""
    result=[]
    for m in re.compile(re.escape(struct.pack('<I',owner))).finditer(b,start+8,stop-38):
        q=m.start()-8
        count=u16(b,q+20)
        end=q+22+24*count
        if 3<=count<=512 and end+2<=stop:
            r=read_at(b,q,end,owner)
            if r:
                result.append(r)
    return result


def normalized_scope(b,scope,array):
    ptype={u32(b,x[1]+6) for x in array[2]}
    pfirst={u32(b,x[1]) for x in array[3]+array[4]}
    psecond={u32(b,x[1]+4) for x in array[3]+array[4]}
    keep=[x for x in array[3]+array[4] if not u32(b,x[4])&1]
    first_keep={u32(b,x[1]) for x in keep}
    sec_keep={u32(b,x[1]+4) for x in keep}
    results=Counter()
    for at,tag,key in scope:
        p1=key in pfirst
        p2=key in psecond
        point=key in ptype
        results['leafRowsCompared']+=1
        results['leafPointIdMatch']+=point
        results['leafFirstSegmentIdMatch']+=p1
        results['leafSecondSegmentIdMatch']+=p2
        results['leafFirstKeptSegmentIdMatch']+=key in first_keep
        results['leafSecondKeptSegmentIdMatch']+=key in sec_keep
        results['leafEitherPointOrSegmentMatch']+=point or p1 or p2
        results['leafInAllIdTypes']+=point and p1 and p2
        results['leafZeroBasedPointHit']+=0<=key<len(array[2])
        results['leafOneBasedPointHit']+=1<=key<=len(array[2])
        results['leafFirstColumnShiftedHits']+=int(key-1 in pfirst)+int(key+1 in pfirst)
        results['leafSecondColumnShiftedHits']+=int(key-1 in psecond)+int(key+1 in psecond)
    return results


def strings_before(b,a,q,cfg_names,cfg):
    if q-a==96:
        return [],dict()
    if not (q-a in (176,184) and b.startswith(WIDE,a+115) and b.startswith(WIDE,a+136)):
        return [],dict()
    x,v=string(b,a+115)
    z,n=string(b,a+136)
    if x!=a+119 or v or not n or not n.isprintable() or z+4!=q:
        return [],dict()
    ids=cfg_names.get(n,set())
    out=[[a+115,x,'emptyCString'],[a+136,z,'savedConfigurationCString']]
    return out,dict(known=len(ids)>0,own=cfg in ids,other=bool(ids-{cfg}),
                    shifted=sum(b.startswith(WIDE,a+p+h) for p in (115,136) for h in SHIFT))


def report_for(b,r,tag,owner,before,after,stats,config_ids,cn):
    q,n,leaves,saved=r
    end=tag-2
    rr=[]
    # The first eight bytes differ between the two named wrappers. Leave their role open.
    field(rr,q,q+8,'countHeaderPrefixUnknown')
    field(rr,q+8,q+12,'countHeaderSketchId')
    field(rr,q+12,q+16,'countHeaderSavedSecondCopy')
    field(rr,q+16,q+20,'countHeaderZeroUnknown')
    field(rr,q+20,q+22,'sketchNameCount')
    for a,cl,key in leaves:
        field(rr,a,a+2,'leafShortClassUnknown')
        field(rr,a+2,a+4,'leafContextUnknown')
        field(rr,a+4,a+6,'leafFeatureReferenceCandidateUnknown')
        field(rr,a+6,a+8,'leafDocumentReferenceCandidateUnknown')
        field(rr,a+8,a+12,'leafSketchId')
        field(rr,a+12,a+16,'leafSavedSecondCopy')
        field(rr,a+16,a+20,'leafKeyUnknown')
        field(rr,a+20,a+24,'leafZeroWordUnknown')
    stats['leafRows']+=n
    stats['distinctLeafClassCount'+str(len({k for _,k,_ in leaves}))]+=1
    stats['minimumRowsByForm'+str(n)]+=1
    stats['movedOwnerRead']+=sum(bool(read_at(b,q,end,owner,shift_name=h)) for h in SHIFT)
    stats['movedCountRead']+=sum(bool(read_at(b,q,end,owner,shift_count=h)) for h in SHIFT)
    stats['alteredCountRead']+=sum(bool(read_at(b,q,end,owner,change_count=h)) for h in (-1,1))
    stats['movedFirstRow']+=sum(bool(read_at(b,q+h,end,owner)) for h in SHIFT)
    stats['adjacentFeatureOwnerAccepted']+=sum(bool(read_at(b,q,end,j)) for j in set((before,after))-{owner,None})
    form=None
    for width in ALLOWED:
        a=tag-width+4
        if q-a not in (96,176,184):
            continue
        present=struct.unpack_from('<2I',b,a-12)==(owner,saved)
        if not present:
            continue
        form=width
        stats['earlierNameCopies']+=1
        ss,meta=strings_before(b,a,q,config_ids,cn)
        if meta:
            rr.extend(ss)
            stats['savedConfigStrings']+=1
            stats['stringsInConfigurationIndex']+=meta['known']
            stats['stringsNamingOwnConfiguration']+=meta['own']
            stats['stringsNamingOtherConfiguration']+=meta['other']
            stats['shiftedCStrings']+=meta['shifted']
        break
    stats['withOlderOuterWrapper']+=form is not None
    return form,rr


def run(fixtures,maps,out,mode):
    stats=Counter()
    result=[]
    seen=set()
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if h in seen or (mode!='wide' and c!=9000):
            continue
        seen.add(h)
        ss={s['type']:s for s in f['streams']}
        kw=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        if not kw:
            continue
        stats['parts']+=1
        K={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id')and x.get('Name')}
        config_ids=defaultdict(set)
        try:
            for row in headers(ss['CMgrHdr2']['data'],3400 if c==3800 else c)[0]:
                config_ids[row[6]].add(row[4])
        except BAD:
            pass
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            try:
                F=[(a,z,j,K[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in K]
            except BAD:
                continue
            stats['streams']+=1
            source_arrays=None
            num=re.search(r'Config-(\d+)',s['name'],re.I)
            cn=int(num[1]) if num else None
            for j,((s0,start,ident,kind),(stop,_,nxt,following)) in enumerate(zip(F,F[1:])):
                if kind!='Sketch':
                    continue
                stats['sketchToFeatureScopes']+=1
                stats['sketchToExtrusionScopes']+=following=='Extrusion'
                checked=close_before(b,start,stop,ident)
                if checked:
                    stats['closedTables']+=1
                    stats['closedTablesBeforeExtrusion']+=following=='Extrusion'
                    q,n,leaves,sec=checked
                    form,rs=report_for(b,checked,stop,ident,F[j-1][2] if j else None,nxt,
                                       stats,config_ids,cn)
                    if source_arrays is None:
                        try:
                            source_arrays=list(arrays(b,c))
                            extra,_=recover(b,c,source_arrays)
                            source_arrays.extend(row[0] for row in extra)
                        except BAD:
                            source_arrays=[]
                    local=[a for a in source_arrays if s0<a[0]<a[1]<q]
                    cp=normalized_scope(b,leaves,local[0]) if len(local)==1 else Counter()
                    stats.update(cp)
                    stats['oneLocalArray']+=len(local)==1
                    result.append([h,s['id'],c,form,s0,start,q,stop,n,sorted(cp.items()),sorted(rs)])
                if mode=='wide':
                    inside=close_inside(b,start,stop,ident)
                    extra=[v for v in inside if not checked or v[0]!=checked[0]]
                    stats['otherCountedNameTables']+=len(extra)
                    if extra:
                        stats['otherTableScopes']+=1
    answer=dict(counts=stats,rows=sorted(result,key=lambda r:(r[0],r[1],r[6],r[7])))
    out.write_text(json.dumps(answer,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(stats,sort_keys=True))


if __name__=='__main__':
    base,fixtures,maps,out=map(Path,sys.argv[1:5])
    sys.path[:0]=[str(base/f'EXP{n}') for n in (183,191,192,203)]
    from arrays import arrays, inputs
    from feature_nodes import candidates,features_tag,xml
    from manager import headers,string
    from virtual import recover
    run(fixtures,maps,out,sys.argv[5] if len(sys.argv)>5 else 'code9000')
