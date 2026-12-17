"""EXP-286. Match the content manager's configuration IDs and counted tails."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (191,203,283,284)]
from document_content_lists import pairs
from document_content_strings import CLASS,MARK
from feature_nodes import inputs,xml
from manager import headers,string,u32

ARRAY=bytes.fromhex('ffff00000f00')+b'su_CStringArray'
END_WIDTHS=(20,4,8,4,4)


def cstring(b,a):
    if not b.startswith(MARK,a):
        raise ValueError('expected a Unicode CString')
    return string(b,a)


def attach_group(b,p,n,labels,width,other=False):
    if not 0<=n<=4096:
        return p,[]
    result=[]
    for _ in range(n):
        a=p
        try:
            q,key=cstring(b,p)
            if q+width>len(b) or key not in labels:
                break
            p=q+width
            if other:
                r,other_name=cstring(b,p)
            else:
                r,other_name=p,None
        except (AssertionError,IndexError,struct.error,UnicodeError,ValueError):
            break
        result.append([a,q,p,r,labels[key],other_name])
        p=r
    return p,result


def main(root,maps,dest):
    by=defaultdict(Counter)
    output=[]
    rejects=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        c=by[code]
        T={s['type']:s for s in f['streams']}
        s=T.get('SwDocContentMgrInfo')
        if not s:
            continue
        b,i=s['data'],s['id']
        hd,_=headers(T['CMgrHdr2']['data'],code)
        labels={r[6]:r[4] for r in hd}
        keys=T.get('KeyWords',T.get('KeyWords__ZLB'))
        named={e.get('Name') for e in xml(keys) if e.get('Name')}
        assert b.startswith(CLASS)
        a,_=string(b,len(CLASS))
        q,_=string(b,a+4)
        p,one=pairs(b,q+10,u32(b,q+6),labels)
        z,two=pairs(b,p+4,u32(b,p),labels)
        assert len(one)==u32(b,q+6) and len(two)==u32(b,p)
        n=u32(b,z)
        e,three=attach_group(b,z+4,n,labels,4)
        assert len(three)==n==len(labels) and len({r[4] for r in three})==n
        c['streams']+=1
        c['thirdListEntries']+=len(three)
        c['thirdIdsAgree']+=sum(u32(b,r[1])==r[4] for r in three)
        c['thirdIdsShiftedAgree']+=sum(u32(b,r[1]+2)==r[4] for r in three if r[1]+6<=len(b))
        t0,config=cstring(b,e)
        assert config in labels and b.startswith(ARRAY,t0)
        t=t0+len(ARRAY)
        count=struct.unpack_from('<H',b,t)[0]
        assert count<=4096
        start=t+2
        parsed=[]
        for _ in range(count):
            end,_=cstring(b,start)
            parsed.append([start,end])
            start=end
        q=start
        c['stringArrays']+=1
        c['nonemptyStringArrays']+=count>0
        c['arrayStrings']+=count
        count4=u32(b,q+4)
        tail,four=pairs(b,q+8,count4,labels)
        assert len(four)==count4==len(labels)
        c['postArrayLists']+=1
        c['postArrayPairs']+=count4
        c['nonemptyPostArraySecondStrings']+=sum(bool(r[-1]) for r in four)
        groups=[]
        y=tail
        if tail+16<=len(b):
            n5=u32(b,tail+12)
            e5,five=attach_group(b,tail+16,n5,labels,12,other=True)
            if len(five)==n5:
                c['featurePairLists']+=1
                c['featurePairEntries']+=n5
                c['featurePairEntriesWithNamedFeature']+=sum(r[-1] in named for r in five)
                groups.append([tail+12,e5,[[*r[:-1],r[-1] in named] for r in five]])
                y=e5
                for j,w in enumerate(END_WIDTHS,1):
                    if y+4>len(b):
                        break
                    count=u32(b,y)
                    nxt,items=attach_group(b,y+4,count,labels,w)
                    if len(items)!=count:
                        break
                    c['tailList'+str(j)+'Closed']+=1
                    c['tailList'+str(j)+'Entries']+=count
                    groups.append([y,nxt,[r[:-1] for r in items]])
                    y=nxt
        complete=len(groups)==6 and y==len(b)
        if complete:
            c['complete']+=1
            c['completeBytes']+=len(b)
        else:
            rejects.append([d[:8],i,code,len(groups),y,len(b)])
        output.append([d,i,code,z,e,[r[:-1] for r in three],t0,t,q,parsed,tail,
                       [r[:-1] for r in four],groups,y,len(b)])
    totals=Counter()
    for c in by.values():
        totals.update(c)
    raw=json.dumps(sorted(output),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=totals,byCode=by,unclosed=sorted(rejects),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
