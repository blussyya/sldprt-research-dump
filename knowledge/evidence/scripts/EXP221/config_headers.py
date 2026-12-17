"""EXP-221. Read embedded legacy headers and compare their standalone copies."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,191,203,210):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,u16,u32
from feature_nodes import history,xml
from header_logs import EVENT,count,declare,read
from manager import string


def embedded(b,a,shift=2):
    spans=[]

    def add(p,z,k):
        assert 0<=p<z<=len(b)
        spans.append([p,z,k])
        return z

    def declaration(p,n,schema=1):
        d=declare(n,schema)
        assert b.startswith(d,p)
        return add(p,p+len(d),'classDeclaration')

    def tag(p,k):
        assert u16(b,p)==(k+shift)
        return add(p,p+2,'classReference')

    def counted(p,k):
        z,n=count(b,p)
        assert n<len(b)
        return add(p,z,k),n

    def cstring(p,k):
        z,v=string(b,p)
        return add(p,z,k),v

    p=declaration(a,'moHeader_c')
    name='su_CStringArray' if b.startswith(declare('su_CStringArray',0),p) else 'CStringArray'
    arrays0=[]
    for pos in range(2):
        p=declaration(p,name,0) if pos==0 else tag(p,0x8003)
        p,n=counted(p,'stringCount')
        vals=[]
        for _ in range(n):
            p,t=cstring(p,'string')
            vals.append(t)
        arrays0.append(vals)
    p,n=counted(declaration(p,'suObList'),'logCount')
    out=[]
    for i in range(n):
        p=declaration(p,'moLogs_c') if i==0 else tag(p,0x8008)
        p,s=counted(p,'stampCount')
        stamps=[]
        for j in range(s):
            p=declaration(p,'moStamp_c') if i==j==0 else tag(p,0x800a)
            event,high,unk,t=struct.unpack_from('<HHHI',b,p)
            p=add(p,p+2,'eventCode')
            p=add(p,p+4,'stampWordsUnknown')
            p=add(p,p+4,'stampSeconds')
            p,label=cstring(p,'eventName')
            stamps.append((event,high,unk,t,label))
        v=u32(b,p)
        p=add(p,p+4,'logWord')
        p,name0=cstring(p,'featureName')
        out.append((v,name0,tuple(stamps)))
    assert all(x[1]==y[0] for x,y in zip(spans,spans[1:]))
    return p,arrays0,out,spans,name


def main(root,maps,dest):
    done=set()
    totals=Counter()
    by=defaultdict(Counter)
    rows=[]
    diffs=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in done:
            continue
        done.add(d)
        record={x['type']:x for x in f['streams']}
        h=record.get('Header2')
        if h:
            standalone=[(x,n,tuple(tuple(t[1:]) for t in s)) for x,n,s in read(h['data'],code)[2]]
        hx=record.get('History')
        times=history(hx)[1] if hx else set()
        xml_words=record.get('KeyWords',record.get('KeyWords__ZLB'))
        ids={int(x.get('id')) for x in xml(xml_words)
             if x.get('id') and x.get('Name')
             and x.tag.rsplit('}',1)[-1] not in ('Keywords','Configuration','Dimension')}
        for s in f['streams']:
            if s['type']!='Config-N' and not (code==629 and s['type']=='Definition'):
                continue
            b=s['data']
            a=b.find(declare('moHeader_c'))
            if a<0:
                continue
            assert b.count(declare('moHeader_c'))==1
            g=by[code]
            g[s['type']]+=1
            p,_,logs,spans,array_type=embedded(b,a)
            g['bytes']+=p-a
            g['logs']+=len(logs)
            g[array_type]+=1
            g['stampRows']+=sum(len(x[2]) for x in logs)
            g['eventMatches']+=sum(event==EVENT.get(label,-1)
                                   for x in logs for event,_,_,_,label in x[2])
            try:
                embedded(b,a,shift=0)
                g['unshiftedTagAccepted']+=1
            except (AssertionError,IndexError,UnicodeError,struct.error):
                g['unshiftedTagRejected']+=1
            prefix=(a,p)
            if h:
                g['standaloneCompared']+=1
                g['logsEqual']+=logs==standalone
                g['logNamesEqual']+=[x[1] for x in logs]==[x[1] for x in standalone]
                if logs!=standalone:
                    diffs.append([d[:8],s['id'],code,a,p,len(logs),len(standalone)])
            if times:
                g['historyCompared']+=1
                stamp=u32(b,p)
                g['firstWordEqualsAnyHistory']+=stamp in times
                g['firstWordEqualsEarliestHistory']+=stamp==min(times)
                g['secondWordEqualsEarliestHistory']+=u32(b,p+4)==min(times)
            if ids:
                val=u32(b,p+4)
                g['comparedFeatureIds']+=1
                g['secondWordAboveMaxId']+=val>max(ids)
                g['secondWordEqualsMaxIdPlusOne']+=val==max(ids)+1
            lst=b.find(declare('moExtObjectList_c'),p)
            ext=b.find(declare('moExtObject_c'),p)
            node=b.find(declare('moNodeName_c'),p)
            if lst==p+8 and ext==p+33:
                g['externalList']+=1
            elif ext==p+14:
                g['singleExternal']+=1
            else:
                g['noKnownExternalStart']+=1
            assert node>=p+8
            rows.append([d,s['id'],*prefix,spans,p+8,node])
    for c in by.values():
        totals.update(c)
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=totals,bySaveCode=by,disagreements=diffs,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
