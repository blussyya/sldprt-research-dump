"""EXP-569. Read item counts and slot tables after downstream references."""
import gzip
import hashlib
import json
import lzma
import struct
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 203, 268)]
from arrays import u16, u32
from feature_nodes import history, inputs, xml
from topology_naming_rows import indexed_seconds, naming

KIND = 'Config-N-DownstreamIdData'
ERROR = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def tokenise(b,p,z,n,ids):
    @lru_cache(None)
    def walk(a,k):
        if k==0:
            return ((),) if a==z else ()
        if not 2*k<=z-a<=28*k:
            return ()
        v=u16(b,a)
        if v<0x8000:
            return tuple(((a,a+2,'slot',v),)+r for r in walk(a+2,k-1))
        hit=naming(b,a)
        if not hit or a+20>z or hit[2] not in ids or not 700_000_000<=hit[3]<=2_000_000_000:
            return ()
        if u32(b,a+16)>1_000_000:
            return ()
        rows=[]
        for width,suffix in ((20,b''),(24,bytes(4)),(28,b'\xff'*4+bytes(4))):
            end=a+width
            if end<=z and b[a+20:end]==suffix:
                rows.extend(((a,end,'link',hit[2]),)+r for r in walk(end,k-1))
                if len(rows)>1:
                    return tuple(rows[:2])
        return tuple(rows)
    return walk(p,n) if 0<=n<=200 else ()


def table(b,q,z,n,release):
    if q+12>z or b[q-8:q]!=bytes(8) or u32(b,q)!=release or u32(b,q+4)!=1:
        return None
    count=u32(b,q+8)
    end=q+12+8*count
    if count>n or end>z:
        return None
    pairs=list(struct.iter_unpack('<II',b[q+12:end]))
    if any(i>=n for i,_ in pairs) or len({i for i,_ in pairs})!=count:
        return None
    return end,pairs


def checked_candidates(b,p,z,n,ids,release):
    if n>200:
        return
    for q in range(p+8+2*n,min(z-11,p+9+28*n),2):
        v=table(b,q,z,n,release)
        if v is None:
            continue
        tokens=tokenise(b,p,q-8,n,ids)
        if len(tokens)==1:
            yield q,*v,tokens[0]


def annotations(p,q,e,z,tokens,b):
    rows = [[p-30,p-26,'itemCount']]
    for a,end,kind,_ in tokens:
        if kind=='slot':
            rows.append([a,end,'itemSlot'])
        else:
            for x,y,k in ((0,2,'itemLinkTag'),(2,4,'itemLinkZeroContext'),
                          (4,6,'itemFeatureTag'),(6,8,'itemDocumentWordUnknown'),
                          (8,12,'itemFeatureId'),(12,16,'itemSavedSecond'),
                          (16,20,'itemLinkOrdinalUnknown')):
                rows.append([a+x,a+y,k])
            if end>a+20:
                rows.append([a+20,end,'itemLinkTailUnknown'])
    rows += [[q-8,q,'beforeReleaseZerosUnknown'],
             [q,q+4,'releaseCode'],[q+4,q+8,'releaseOneWord'],[q+8,q+12,'pairCount']]
    for a in range(q+12,e,8):
        rows.extend([[a,a+4,'pairItemIndex'],[a+4,a+8,'pairLocalId']])
    zero=e
    while zero<z and b[zero]==0:
        zero+=1
    if zero>e:
        rows.append([e,zero,'afterPairsZerosUnknown'])
    return rows


def boundaries(source,counts):
    raw=gzip.decompress(source.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads(counts.read_text())['rangesSHA256']
    result={}
    for sha,i,_,n,_,g in json.loads(raw):
        r=[]
        for kind,first,_,short in g:
            r.append([first[0]-4,first[6],kind])
            r.extend([x[0],x[7],kind] for x in short)
        result[sha[:8],i]=n,sorted(r)
    return result


def main(root,maps,target,*extra):
    p=BASE/'EXP280'
    expected=boundaries(p/'ranges.json.gz',p/'counts.json')
    if extra:
        expected.update(boundaries(*extra))
    found=[]
    unresolved=[]
    corpus=Counter()
    files={}
    for f in inputs(root,maps):
        sha,code=f['sha'][:8],f['version']
        for s in f['streams']:
            if s['type']!=KIND:
                continue
            corpus['streamCount']+=1
            i,b=s['id'],s['data']
            if (sha,i) not in expected:
                corpus['noEarlierBoundaries']+=1
                continue
            n,rows=expected[sha,i]
            hs=next(x for x in f['streams'] if x['type']=='History')
            release=u32(b,12)
            assert release in {v[0] for v in history(hs)[0]}
            keys=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
            names={(int(x.get('id')),x.get('Name')) for x in xml(keys) if x.get('id') and x.get('Name')}
            ids={i for i,_ in names}
            seconds=defaultdict(set)
            for ref in f['streams']:
                if ref['type']!='Config-N-ResolvedFeatures':
                    continue
                try:
                    for ident,tm in indexed_seconds(ref['data'],code,names).items():
                        seconds[ident].update(tm)
                except ERROR:
                    pass
            tally=Counter()
            raw=[]
            future=defaultdict(set)
            joined=defaultdict(set)
            for j,(_,p,kind) in enumerate(rows):
                z=rows[j+1][0] if j+1<len(rows) else len(b)
                count=u32(b,p-30)
                v=list(checked_candidates(b,p,z,count,ids,release))
                if len(v)!=1:
                    tally['unresolvedRecords']+=1
                    unresolved.append([sha,i,p,kind,count,len(v)])
                    continue
                q,e,pairs,tokens=v[0]
                tally['records']+=1
                tally[kind+'Records']+=1
                tally['pairs']+=len(pairs)
                tally[kind+'Pairs']+=len(pairs)
                tally['logicalItems']+=count
                tally['localShortSlots']+=sum(k=='slot' for _,_,k,_ in tokens)
                tally['namingKeys']+=sum(k=='link' for _,_,k,_ in tokens)
                tally['inlineLinkWidths'+str(q-8-p) if q-8-p!=2*count else 'flat']+=1
                tally['closedByFlatWordCount']+=q-8-p==2*count
                tally['matchesCountMinusOne']+=bool(tokenise(b,p,q-8,count-1,ids))
                tally['matchesCountPlusOne']+=bool(tokenise(b,p,q-8,count+1,ids))
                for shift in (-2,2):
                    tally['tableAt'+str(shift)]+=table(b,q+shift,z,count,release) is not None
                for a,y,k,ident in tokens:
                    if k=='link':
                        _,_,_,stamp=naming(b,a)
                        tally['exactIndexedSecond']+=stamp in seconds[ident]
                        tally['namingBytes'+str(y-a)]+=1
                for idx,local in pairs:
                    t=tokens[idx]
                    if t[2]!='slot':
                        tally['pairWithNamingKey']+=1
                        continue
                    joined[local].add(t[3])
                    if kind=='edge':
                        future[local].add(t[3])
                raw.append((kind,tokens,pairs))
                found.append([sha,i,annotations(p,q,e,z,tokens,b)])
            for kind,tokens,pairs in raw:
                if kind!='face':
                    continue
                for idx,local in pairs:
                    want=future.get(local,())
                    if len(want)!=1 or tokens[idx][2]!='slot':
                        continue
                    slot=tokens[idx][-1]
                    tally['facePairsWithUniqueEdgeSlot']+=1
                    tally['facePairsMatchUniqueEdgeSlot']+=slot in want
                    for direction in (-1,1):
                        at=idx+direction
                        if 0<=at<len(tokens) and tokens[at][2]=='slot' and tokens[at][-1]!=slot:
                            tally[f'faceShift{direction}Distinct']+=1
                            tally[f'faceShift{direction}Fit']+=tokens[at][-1] in want
            tally['uniqueIds']=len(joined)
            tally['idsWithConflictingSlots']=sum(len(t)!=1 for t in joined.values())
            tally['denseFromOne']=sorted(joined)==list(range(1,len(joined)+1))
            tally['outerHeaderCount']=n
            files[sha]=dict(savedPartCode=code,releaseCode=release,counts=tally)
    raw=json.dumps(sorted(found),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(inventory=corpus,files=files,unresolved=sorted(unresolved),rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
