"""Count the same-outer-tag components after a display suffix."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path[:0]=[str(DUMP/f'EXP{n}') for n in (1220,266,203)]
from check_legacy_release_prefixes import EMPTY,SHIFTS,history_versions,inputs
from feature_nodes import body,candidates,features_tag,xml
from short_reference_prefixes import KEY,body_width,component,short,u16

PAIR=struct.pack('<dd',.5,.5)
PAIRS=re.compile(re.escape(PAIR))
MARK=bytes.fromhex('02020100000000000100000000')
END=bytes.fromhex('010000000000000100000000000000000000000000')
STRINGS={8000:197,9000:197,11000:225,12000:233,13000:237,15000:239,16000:243,17000:247,18000:247}
HEAD_WIDTH={8000:12,9000:12,11000:16,12000:16,13000:16,15000:18,16000:22,17000:22,18000:22}
VALID=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def suffix(b,a,z,anchors):
    if not (a<=z-69 and z in anchors and b[z-69]==1 and short(u16(b,z-68))):
        return False
    if any(b[z-66:z-64]) or u16(b,z-64) not in (0,1,513) or any(b[z-62:z-56]):
        return False
    c=struct.unpack_from('<I',b,z-6)[0]
    return (b[z-56:z-43]==MARK and b[z-43:z-27]==PAIR and b[z-27:z-6]==END
            and 0<c<=4096 and short(u16(b,z-2)))

def independent_components(b,code):
    w=body_width(code)
    rows={}
    if not w:
        return rows
    for m in re.finditer(re.escape(KEY),b):
        p=m.start()-20
        if p<6 or p+38>len(b) or b[p:p+8] not in (bytes.fromhex('0100000000000000'),bytes([255])*8):
            continue
        q=component(b,p,w)
        if q is None or not short(u16(b,p-2)) or not 1<=struct.unpack_from('<I',b,p+8)[0]<=38 or u16(b,p+36):
            continue
        if q<4 or not short(u16(b,q-4)):
            continue
        rows[q-2]=u16(b,q-4)
    return rows

def checked_owners(b,code,keywords):
    try:
        ds=sorted(candidates(b,features_tag(b)))
    except VALID:
        return [],{},set()
    confirmed={}
    indexed=set()
    for j,(a,q,i,name) in enumerate(ds):
        if (i,name) in keywords:
            confirmed[a]=i
            indexed.add(a)
            continue
        end=ds[j+1][0] if j+1<len(ds) else len(b)
        try: decoded,_=body(b,q,end,code)
        except VALID: decoded=None
        if decoded:
            confirmed[a]=i
    return sorted(confirmed),confirmed,indexed

def marker_start(b,a,z,code):
    distance=STRINGS.get(code)
    if distance is None:
        return None
    p=z-distance
    h=HEAD_WIDTH[code]
    if p<a or b[p:p+4]!=EMPTY or not short(u16(b,p+h)) or not short(u16(b,p+h+2)):
        return None
    if u16(b,p+h+4)!=2:
        return None
    if code>=11000:
        mask=63 if code<=13000 else 65 if code==15000 else 69
        if b[p+mask:p+mask+16]!=bytes([255])*16:
            return None
    return p

def main(root,maps,source,out,mode):
    original=mode=='original'
    selected=defaultdict(list)
    originals={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')} if not original else set()
    if original:
        for h,c,i,k,a,z,l,r,_ in load(source)['rows']:
            if (k,l,r)==('Config-N-ResolvedFeatures','parameterDisplayTail.emptyCString','topologyComponent.innerTag'):
                selected[h[:8],i].append((a,z,c))
    files={h for h,_ in selected}
    counts=Counter();codes=defaultdict(Counter);rows=[];missed=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if h in originals or (original and h not in files):
            continue
        s0={s['type']:s for s in f['streams']}
        keys=s0.get('KeyWords') or s0.get('KeyWords__ZLB')
        keywords={(int(v.get('id')),v.get('Name')) for v in xml(keys) if v.get('id') and v.get('Name')}
        releases={v for v in history_versions(s0['History']['data']) if 0<v<=c}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            q=selected.pop((h,i),()) if original else [(0,m.start()+43,c) for m in PAIRS.finditer(b)]
            if not q:
                continue
            anchors=independent_components(b,c)
            positions=sorted(anchors)
            owners,by_id,indexed=checked_owners(b,c,keywords)
            by_sorted=sorted(indexed)
            for a,z,code in q:
                assert c==code
                counts['candidates']+=1
                if not suffix(b,a,z,anchors):
                    continue
                counts['anchored']+=1
                j=bisect_left(owners,z)
                if not j or j==len(owners):
                    counts['ownerStopMissing']+=1
                    continue
                start,stop=owners[j-1:j+1]
                le=bisect_left(positions,z)
                right=bisect_left(positions,stop)
                table=Counter(anchors[p] for p in positions[le:right])
                first=anchors[z]
                references=[p for p in positions[le:right] if anchors[p]==first]
                expected=struct.unpack_from('<I',b,z-6)[0]
                other=any(count==expected for tag,count in table.items() if tag!=first)
                early=bisect_left(positions,start)
                previous=sum(anchors[v]==first for v in positions[early:le])
                future=[p for p in positions[le:bisect_left(positions,by_sorted[bisect_left(by_sorted,z)]
                        if bisect_left(by_sorted,z)<len(by_sorted) else len(b))] if anchors[p]==first]
                shifted=sum(suffix(b,a,z+d,anchors) for d in SHIFTS)
                p=marker_start(b,a,z,c)
                marker_shifts=sum(b[p+d:p+d+4]==EMPTY for d in SHIFTS) if p is not None else 0
                release=struct.unpack_from('<I',b,z-142)[0] if p is not None and c>=17000 else None
                accepted_release=release if release in releases else None
                C=codes[c]
                for D in (counts,C):
                    D['withOwnerStop']+=1
                    D['exactSameTagCount']+=len(references)==expected
                    D['exactUsingOnlyIndexedStop']+=len(future)==expected
                    D['subsetDifferentTagMatches']+=other
                    D['allTagsMatch']+=len(positions[le:right])==expected
                    D['countMinusOneMatches']+=len(references)==expected-1
                    D['countPlusOneMatches']+=len(references)==expected+1
                    D['wholeFeatureWithEarlierMatches']+=len(references)+previous==expected
                    D['earlierPeersInSameFeature']+=bool(previous)
                    D['additionalUnindexedStop']+=stop not in indexed
                    D['shiftedAnchors']+=shifted
                    D['stringAnchor']+=p is not None
                    D['shiftedStringMatches']+=marker_shifts
                    D['checkedRelease']+=accepted_release is not None
                if len(references)!=expected:
                    missed.append(dict(file=h,stream=i,code=c,inner=z,stop=stop,expected=expected,actual=len(references)))
                rows.append(dict(file=h,stream=i,code=c,inner=z,gapStart=a,owner=by_id[start],stop=stop,
                          nextOwner=by_id[stop],nextOwnerIndexed=stop in indexed,expected=expected,
                          observed=len(references),earlierPeers=previous,allTags=right-le,
                          otherTagMatch=other,string=p,release=accepted_release))
    assert not selected,len(selected)
    rows.sort(key=lambda r:(r['file'],r['stream'],r['inner']))
    out.write_text(json.dumps(dict(counts=counts,byCode=codes,rows=rows,missed=sorted(missed,key=lambda r:(r['file'],r['stream'],r['inner']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
