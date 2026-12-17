"""EXP-210. Follow document header logs and compare their stamps and names."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (170,183,191,203):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import inputs,u16,u32
from feature_nodes import history,xml
from manager import headers,string

TYPES={'Header2','Config-N-ModelHeader'}
EVENT={'Created':0,'Modified':1,'Deleted':2}
EPOCH=(315532800,2082758400)  # 1980-01-01 through 2036-01-01, UTC, Unix seconds


def declare(name,schema=1):
    return struct.pack('<HHH',65535,schema,len(name))+name.encode('ascii')


def count(b,p):
    n=u16(b,p)
    return (p+2,n) if n!=65535 else (p+6,u32(b,p+2))


def read(b,code):
    ranges=[]

    def mark(p,z,k):
        assert 0<=p<z<=len(b)
        ranges.append([p,z,k])
        return z

    def cls(p,name,schema=1):
        d=declare(name,schema)
        assert b.startswith(d,p),(p,name)
        return mark(p,p+len(d),'classDeclaration')

    def tag(p,v):
        assert u16(b,p)==v,(p,v)
        return mark(p,p+2,'classReference')

    def cnt(p,kind):
        z,n=count(b,p)
        assert n<len(b)
        return mark(p,z,kind),n

    def text(p,kind):
        z,s=string(b,p)
        return mark(p,z,kind),s

    p=cls(0,'moHeader_c')
    if code>=15000:
        assert u32(b,p)==1
        p=mark(p,p+4,'headerWordUnknown')
    p=cls(p,'su_CStringArray',0)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=text(p,'string')
    p=tag(p,0x8003)
    p,n=cnt(p,'stringCount')
    for _ in range(n):
        p,_=text(p,'string')
    p,n=cnt(cls(p,'suObList'),'logCount')
    logs=[]
    for i in range(n):
        p=cls(p,'moLogs_c') if i==0 else tag(p,0x8008)
        p,nst=cnt(p,'stampCount')
        stamps=[]
        for j in range(nst):
            p=cls(p,'moStamp_c') if i==j==0 else tag(p,0x800a)
            a=p
            event,high,unk,sec=struct.unpack_from('<HHHI',b,p)
            p=mark(p,p+2,'eventCode')
            p=mark(p,p+4,'stampWordsUnknown')
            p=mark(p,p+4,'stampSeconds')
            p,what=text(p,'eventName')
            stamps.append([a,event,high,unk,sec,what])
        iword=u32(b,p)
        p=mark(p,p+4,'logWord')
        p,name=text(p,'featureName')
        logs.append([iword,name,stamps])
    log_end=p
    p=mark(p,p+8,'afterLogWordsUnknown')
    if b.startswith(declare('moExtObjectList_c'),p):
        p,n=cnt(cls(p,'moExtObjectList_c'),'externalObjectCount')
        assert 0<n<4
    else:
        p=mark(p,p+6,'beforeExternalObjectUnknown')
    p=cls(p,'moExtObject_c')
    if b.startswith(declare('moObjFileDef_c'),p):
        p=cls(p,'moObjFileDef_c')
    p=cls(p,'moCStringHandle_c')
    p,_=text(p,'fileDefinitionString')
    assert all(x[1]==y[0] for x,y in zip(ranges,ranges[1:]))
    return p,log_end,logs,ranges


def checked(root,maps):
    seen=set()
    g=Counter()
    by=defaultdict(Counter)
    event=defaultdict(Counter)
    stats=Counter()
    ranges=[]
    pairs=[]
    misses=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        ss={s['type']:s for s in f['streams']}
        key={(int(x.get('id')),x.get('Name'))
             for x in xml(ss.get('KeyWords',ss.get('KeyWords__ZLB')))
             if x.get('Name') and x.get('id')}
        dates={int(x.get('swCreationTime')) for x in xml(ss.get('Features',ss.get('Features__ZLB')))
               if x.get('swCreationTime')}
        words={x[1] for x in key}
        past=history(ss['History'])[1] if 'History' in ss else set()
        history_max=max(past,default=0)
        match_active=[]
        if 'CMgrHdr2' in ss:
            match_active=[r[4] for r in headers(ss['CMgrHdr2']['data'],code)[0] if r[3]]
        read_by_name={}
        for s in f['streams']:
            if s['type'] not in TYPES:
                continue
            b=s['data']
            p,log_end,logs,spans=read(b,code)
            read_by_name[s['name'].rsplit('/',1)[-1]]=(b,log_end)
            for a,z,k in spans:
                stats[k]+=z-a
            ranges.append([d,s['id'],spans])
            by[code][s['type']]+=1
            by[code]['bytes']+=p
            g['streams']+=1
            g['logs']+=len(logs)
            g['mappedBytes']+=p
            g['unmappedTail']+=len(b)-p
            g['logSectionBytes']+=log_end
            g['logWordsNonZero']+=sum(i!=0 for i,_,_ in logs)
            for lw,name,stamps in logs:
                if words:
                    g['logsWithKeywords']+=1
                    g['nameInKeywords']+=name in words
                    g['logWordAndNameInKeywords']+=(lw,name) in key
                g['logsWithoutCreated']+=not any(r[-1]=='Created' for r in stamps)
                g['logsMultipleCreated']+=sum(r[-1]=='Created' for r in stamps)>1
                for at,num,high,unk,sec,what in stamps:
                    val=EVENT.get(what,-1)
                    event[what]['stamps']+=1
                    event[what]['lowWordMatches']+=num==val
                    event[what]['highWordMatches']+=high==val
                    event[what]['followingWordMatches']+=unk==val
                    event[what]['inObservedTimeRange']+=EPOCH[0]<=sec<EPOCH[1]
                    event[what]['matchesSaveHistory']+=sec in past
                    event[what]['matchesFeatureRecordTime']+=sec in dates
                    event[what]['afterLastHistoryTime']+=history_max!=0 and sec>history_max
                    if num!=val or not EPOCH[0]<=sec<EPOCH[1]:
                        misses.append([d[:8],s['id'],at,num,high,unk,sec,what])
        if match_active and 'Header2' in read_by_name:
            cid,=match_active
            choice=f'Config-{cid}-ModelHeader'
            if choice in read_by_name:
                a,i=read_by_name['Header2']
                b,j=read_by_name[choice]
                g['activeHeaderPairs']+=1
                g['activeHeaderPairsWholeEqual']+=a==b
                g['activeHeaderPairsLogPrefixEqual']+=a[:i]==b[:j]
                if a!=b:
                    start=next((k for k in range(min(len(a),len(b))) if a[k]!=b[k]),min(len(a),len(b)))
                    pairs.append([d[:8],code,cid,len(a),len(b),i,j,start])
    g['files']=len(seen)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    return dict(counts=g,bySaveCode=by,events=event,bytesByField=stats,
                differentActivePairs=pairs,mismatches=misses,rangesSHA256=hashlib.sha256(raw).hexdigest()),raw


if __name__=='__main__':
    root,maps,out=sys.argv[1:]
    summary,packed=checked(Path(root),Path(maps))
    Path(out).write_bytes(gzip.compress(packed,mtime=0))
    print(json.dumps(summary,sort_keys=True,indent=2))
