"""Verify a counted sketch-name end against the older Rotation and contour witnesses."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

REV=b'\xff\xff\x01\x00\x0e\x00moRevolution_c'
WIDE_EMPTY=b'\xff\xfe\xff\x00'
BAD=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
SHIFTS=(-4,-2,2,4)
ROTATION_TYPES={'Rotation','Revolve','Cut-Revolve','旋转','切除-旋转'}


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def normalized_contour_names(b,r):
    bases=[]
    dd=set()
    for p in r[-1]:
        long=b[p+19:p+23]==WIDE_EMPTY and b[p+40:p+43]==WIDE_EMPTY[:3]
        q=p+8+64*long
        row=struct.unpack_from('<3I',b,q)
        assert row[0]==r[4]
        bases.append(row)
        dd.add(long)
    assert len(dd)==1
    assert len(bases)==24
    assert bases[:12]==bases[12:]
    return bases


def contour_comparison(b,q,leaves,stop,owner,next_id,c0,c1,stats):
    assert all(c0[k]==v for k,v in ((3,stop),(4,owner),(5,next_id)))
    assert c1['featureTag']==stop-2 and c1['sketch']==owner and c1['feature']==next_id
    box=c0[7][-1]
    assert q-box-32==48
    previous=normalized_contour_names(b,c0)
    pairs={v[:2] for v in previous}
    old_groups=[{k for _,_,k in previous[a:a+4]} for a in (0,4,8)]
    raw=[]
    for a,_,key in leaves:
        ident,sec,k=struct.unpack_from('<3I',b,a+8)
        assert ident==owner and k==key
        raw.append((ident,sec,k))
    matched=[x for x in raw if x in previous]
    shifted=[sum((ident,sec,k+h) in previous for ident,sec,k in raw) for h in (-1,1)]
    misplaced=[sum(struct.unpack_from('<3I',b,a+8+h) in previous for a,_,_ in leaves)
               for h in SHIFTS]
    overlap_groups=[sum(x[-1] in gg for gg in old_groups) for x in matched]
    result=dict(contourPairs=sum(x[:2] in pairs for x in raw),contourTriplets=len(matched),
                count=len(raw),keyMinusOne=shifted[0],keyPlusOne=shifted[1],
                shiftedTriplets=misplaced,edgeGroupMultiplicity=overlap_groups)
    stats['withIndependentContourAndRotation']+=1
    stats['contourLeafPairs']+=result['contourPairs']
    stats['contourLeafTriplets']+=len(matched)
    stats['contourKeyMinusOne']+=shifted[0]
    stats['contourKeyPlusOne']+=shifted[1]
    stats['contourShiftedTriplets']+=sum(misplaced)
    stats['contourTablesWithExactlyThreeCopiedKeys']+=len(matched)==3
    stats['contourTripletsInOneEarlierEdgeGroup']+=sum(n==1 for n in overlap_groups)
    stats['contourTripletsInMultipleEarlierEdgeGroups']+=sum(n>1 for n in overlap_groups)
    return box+32,result



def controls_for_record_ids(b,leaves,array,revolve):
    # The source triangle from EXP-814 is a comparison, not the leaf key's definition.
    wanted={revolve['axisP'],revolve['slopedP'],*revolve['baseP']}
    first,second=defaultdict(list),defaultdict(list)
    for x in array[3]:
        k1,k2=struct.unpack_from('<2I',b,x[1])
        item=k1,bool(old.u32(b,x[4])&1)
        first[k1].append(item)
        second[k2].append(item)
    result=Counter()
    for label,lookup in (('First',first),('Second',second)):
        any_unique=set()
        for _,_,key in leaves:
            options=lookup.get(key,())
            result['sourceLine'+label+'Unique']+=len(options)==1
            if len(options)!=1:
                continue
            v,flag=options[0]
            result['sourceLine'+label+'Flagged']+=flag
            if not flag:
                any_unique.add(v)
        result['sourceLine'+label+'AllProfileRoleIds']+=wanted<=any_unique
        result['sourceLine'+label+'AtLeastOneProfileRoleId']+=bool(wanted&any_unique)
    return result


def read_fixture(f,roles,contours,revolves,c,stats,out):
    h=f['sha']
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        i=s['id']
        try:
            F=[(a,z,j,roles[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in roles]
        except BAD:
            continue
        archive_arrays=None
        stats['featureArchives']+=1
        for j,((p,start,owner,k0),(stop,_,next_id,k1)) in enumerate(zip(F,F[1:])):
            if k0[0]!='Sketch':
                continue
            stats['indexedSketchEndings']+=1
            if k1[1] not in ROTATION_TYPES:
                continue
            stats['indexedSketchToRotation']+=1
            if b.startswith(REV,stop-len(REV)):
                stats['literalRotationStartsNotTested']+=1
                continue
            if not old.high(old.u16(b,stop-2)):
                stats['otherRotationStartsNotTested']+=1
                continue
            stats['shortRotationStarts']+=1
            r=old.close_before(b,start,stop,owner)
            if not r:
                stats['shortRotationWithoutCountedNames']+=1
                continue
            q,n,leaves,sec=r
            stats['closedAtIndexedRotation']+=1
            a,marks=old.report_for(b,r,stop,owner,F[j-1][2] if j else None,next_id,
                                   stats,{},None)
            stats['tablesWithEarlierExtrusionStyleOuterWrapper']+=a is not None
            stats[f'tableCount{n}']+=1
            cinfo={}
            if (c0:=contours.get((h[:8],i,stop))) and (c1:=revolves.get((h,i,stop-2))):
                front,cinfo=contour_comparison(b,q,leaves,stop,owner,next_id,c0,c1,stats)
            else:
                front=None
            if archive_arrays is None:
                try:
                    archive_arrays=list(arrays(b,c))
                    supplemental,_=recover(b,c,archive_arrays)
                    archive_arrays.extend(row[0] for row in supplemental)
                except BAD:
                    archive_arrays=[]
            current=[row for row in archive_arrays if p<row[0]<row[1]<q]
            geom=old.normalized_scope(b,leaves,current[0]) if len(current)==1 else Counter()
            stats['oneSameSketchArray']+=len(current)==1
            stats.update(geom)
            if len(current)==1 and cinfo and c1:
                controls=controls_for_record_ids(b,leaves,current[0],c1)
                stats.update(controls)
                geom.update(controls)
            out.append([h,i,c,p,start,front,q,stop-2,stop,n,cinfo,geom,sorted(marks)])


def main(base,fixtures,maps,out,mode):
    reference=load(base/'EXP814'/'checked-revolve-profiles.json.xz')
    revolutions={(reference['file'],v['stream'],v['featureTag']):v for v in reference['cases']}
    contours={(r[0],r[1],r[3]):r for r in load(base/'EXP804'/'checked-contours.json.xz')['records']}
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
        k=next((s for s in f['streams']if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if k is None:
            continue
        K={(int(v.get('id')),v.get('Name')):(v.tag,v.get('Type')) for v in xml(k)
           if v.get('id') and v.get('Name')}
        read_fixture(f,K,contours,revolutions,c,stat,rows)
    totals=Counter()
    for c in by.values():
        totals.update(c)
    proof=dict(counts=totals,byCode=by,
               rows=sorted(rows,key=lambda r:(r[0],r[1],r[6])))
    out.write_text(json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(proof['counts'],sort_keys=True))


if __name__=='__main__':
    base,root,maps,out=map(Path,sys.argv[1:5])
    sys.path[:0]=[str(base/f'EXP{n}') for n in (183,191,192,203,1290)]
    from arrays import arrays,inputs
    from feature_nodes import candidates,features_tag,xml
    from virtual import recover
    import check_counted_sketch_names as old
    main(base,root,maps,out,sys.argv[5] if len(sys.argv)>5 else 'code9000')
