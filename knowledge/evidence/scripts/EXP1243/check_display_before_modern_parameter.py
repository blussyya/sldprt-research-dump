"""Read display settings that extend into the modern parameter block."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path[:0]=[str(DUMP/f'EXP{n}') for n in (1220,237)]
from check_legacy_release_prefixes import EMPTY,ONE,PAIR,SHIFTS,history_versions,inputs
from annotation_views import A,group,trailer

DISPLAY=re.compile(rb'\xff\xff\x01\x00..(moDisplay[A-Za-z]+Dim_c)')
SUFFIX=bytes.fromhex('000000000000f0bf00000000010000000000000080bf00000000010000000000000080bf0000000000000000')

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def choices(b, lower, z, code, releases):
    end=z+(447 if code<17000 else 451)
    if code<14000 or end>len(b) or z<260:
        return []
    if not (b[z:z+8]==b[z+374:z+382]==PAIR and b[z+198:z+202]==EMPTY
            and all(b[z+d:z+d+8]==ONE for d in (158,182,260,318))):
        return []
    if b[z-44:z]!=SUFFIX or any(b[z-63:z-44]):
        return []
    handle=z+334
    if not (0x8000<=struct.unpack_from('<H',b,handle)[0]<65535 and not any(b[handle+2:handle+24])):
        return []
    out=[]
    for depth in (76,80):
        first=z-depth
        body=first-142
        release_at=first-95
        if body<lower or b[first:first+8]!=ONE or b[first+8] or any(b[body:body+8]) or b[body+16:body+20]!=b'\xff\xff\0\0':
            continue
        release,zero,flag=struct.unpack_from('<III',b,release_at)
        if release not in releases or zero or flag not in (0,128,524416) or any(b[release_at+12:release_at+48]):
            continue
        views=struct.unpack_from('<I',b,body+151)[0]
        if views != (depth-76)//4 or body+552+4*views!=handle:
            continue
        ids=struct.unpack_from(f'<{views}I',b,body+155)
        if any(not 199<=i<=4096 for i in ids):
            continue
        names=[(m.start(),m[1].decode()) for m in DISPLAY.finditer(b,max(lower,body-70),body)
               if m.end()==body and m.end()-m.start()-6==int.from_bytes(b[m.start()+4:m.start()+6],'little')]
        if len(names)==1:
            declared,name=names[0]
        elif not names and body-2>=lower and 0x8000<=struct.unpack_from('<H',b,body-2)[0]<65535:
            declared,name=body-2,None
        else:
            continue
        out.append(dict(start=declared,body=body,releaseAt=release_at,release=release,releaseFlag=flag,first=first,
                        leadEnd=z,handle=handle,viewCount=views,viewIds=ids,literal=name))
    return out

def annotated_views(f):
    answer={}
    code=f['version']
    for s in f['streams']:
        if s['type']!='Config-N':
            continue
        b=s['data']
        a=b.find(A)
        if a<2:
            continue
        try:
            n=struct.unpack_from('<H',b,a-2)[0]
            assert 1<=n<=250
            rows,p=group(b,a,code,n,48)
            ids={r[-1] for r in rows}
            form,_,_=trailer(b,p,code,max(ids),n)
            assert form
        except (AssertionError,IndexError,ValueError,struct.error):
            continue
        answer[s['name'].casefold()]=ids
    return answer

def main(root,maps,source,out,mode):
    original=mode=='original'
    selected=defaultdict(list)
    originals={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')} if not original else set()
    if original:
        for h,c,i,k,a,z,l,r,_ in load(source)['rows']:
            if (k,l,r)==('Config-N-ResolvedFeatures','parameterDisplayTail.emptyCString','longParameterBlock.firstMarkerUnknown'):
                selected[h[:8],i].append((a,z,c))
    else:
        for h,i,c,n,z,*_ in load(source)['rows']:
            if h not in originals:
                selected[h,i].append((max(0,z-340),z,c))
    counts=Counter()
    codes=defaultdict(Counter)
    rows,missed=[],[]
    files={h for h,_ in selected}
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if h not in files:
            continue
        flags=annotated_views(f)
        releases={v for v in history_versions(next(s['data'] for s in f['streams'] if s['type']=='History')) if 0<v<=c}
        for s in f['streams']:
            i,b=s['id'],s['data']
            key=s['name'].casefold().removesuffix('-resolvedfeatures')
            view_table=flags.get(key)
            for a,z,code in selected.pop((h,i),()):
                assert code==c
                counts['candidates']+=1
                candidates=choices(b,a,z,c,releases)
                if len(candidates)!=1:
                    counts['ambiguous']+=len(candidates)>1
                    missed.append((h,i,c,a,z,len(candidates)))
                    continue
                r=candidates[0]
                shifts=sum(len(choices(b,a,z+d,c,releases)) for d in SHIFTS)
                offset_controls=sum(struct.unpack_from('<I',b,r['releaseAt']+d)[0] in releases for d in SHIFTS)
                ids=tuple(r['viewIds'])
                own=tuple(bool(view_table and member in view_table) for member in ids)
                minus=tuple(bool(view_table and member-1 in view_table) for member in ids)
                plus=tuple(bool(view_table and member+1 in view_table) for member in ids)
                other=[values for name,values in flags.items() if name!=key]
                other_matches=tuple(any(v in values for values in other) for v in ids)
                for C in (counts,codes[c]):
                    C['matched']+=1
                    C['leadWidth'+str(z-r['first'])]+=1
                    C['releaseEarlier']+=r['release']<c
                    C['literal']+=bool(r['literal'])
                    C['shiftedAnchors']+=shifts
                    C['shiftedReleaseValues']+=offset_controls
                    C['viewMembers']+=len(ids)
                    C['viewMembersComparable']+=len(ids) if view_table is not None else 0
                    C['viewMembersExact']+=sum(own)
                    C['viewMembersMinus1']+=sum(minus)
                    C['viewMembersPlus1']+=sum(plus)
                    C['viewMembersOtherTablesInFile']+=sum(other_matches)
                    C['otherTablesInFileComparable']+=len(ids) if other else 0
                rows.append(dict(file=h,code=c,stream=i,gapStart=a,viewMatches=own,viewTableReadable=view_table is not None,
                                 otherViewMatches=other_matches,**r))
    assert not selected, len(selected)
    rows.sort(key=lambda r:(r['file'],r['stream'],r['start']))
    out.write_text(json.dumps(dict(counts=counts,byCode=codes,rows=rows,missed=sorted(missed)),
                               sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
