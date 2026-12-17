"""EXP-203. Read named feature nodes through the version and timestamp fields."""
import gzip
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

BASE=Path(__file__).resolve().parent.parent
for n in (170,191):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from manager import string
from names import candidates,features_tag,inputs

MARK=bytes.fromhex('fffeff')
EPOCH=11644473600  # seconds from the FILETIME origin to the Unix origin
TICKS=10000000  # FILETIME units per second


def xml(stream):
    if not stream:
        return []
    raw=stream['data']
    if stream['type'].endswith('__ZLB'):
        raw=b''.join(zlib.decompress(raw[a+8:z]) for p in stream['parts']
                     for a,z,*_ in p['chunks'])
    return ET.fromstring(raw if raw.startswith(b'<') else raw[1:]).iter()


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def history(s):
    pairs=set()
    dates=set()
    b=s['data']
    version=0
    for a,z,kind,*_ in s['spans']:
        if kind=='save':
            version=u32(b,z-4)
            stamp=u32(b,a+6)
            if stamp:
                dates.add(stamp)
        elif kind=='dateCodes':
            if b[a:a+2]==b'\xff\xff':
                a+=6+struct.unpack_from('<H',b,a+4)[0]
            else:
                a+=2
            count=u32(b,a)
            assert a+4+count*4==z
            pairs.update((version,u32(b,p)&0xffffff) for p in range(a+4,z,4))
    return pairs,dates


def body(b,start,stop,code):
    q=start+4
    if code>=10000:
        q,_=string(b,q)
        q+=4
    _,n=struct.unpack_from('<HH',b,q)
    q+=4
    if n>1024 or q+2*n>stop:
        return None,'badChildCount'
    if any(tag>=0x7fff for tag in struct.unpack_from(f'<{n}H',b,q)):
        return None,'nestedChildTag'
    q+=2*n
    p=q+(4 if 6000<=code<10000 else 0)
    if p+47>stop or not b.startswith(MARK,p+47):
        return None,'noStringAtExpectedOffset'
    t,_=string(b,p+47)
    end=t+56
    if end>stop or b[t+54:end]!=b'\x02\0' or b[t+42:t+46]!=b'\xff'*4:
        return None,'noExpectedTail'
    return [q,p,t,end,n],None


def clock(b,p,rev=False):
    h,l=struct.unpack_from('<II',b,p)
    if rev:
        h,l=l,h
    return ((h<<32)+l)//TICKS-EPOCH


def main(root,maps,out):
    seen=set()
    codes=defaultdict(Counter)
    fields=Counter()
    rows=[]
    errors=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        g=codes[code]
        ss={s['type']:s for s in f['streams']}
        names={(int(x.get('id')),x.get('Name')) for x in xml(ss.get('KeyWords',ss.get('KeyWords__ZLB')))
               if x.get('id') and x.get('Name')}
        date_index={int(x.get('swCreationTime')) for x in xml(ss.get('Features',ss.get('Features__ZLB')))
                    if x.get('swCreationTime')}
        if not names:
            g['noNameIndex']+=1
            continue
        hp,hd=history(ss['History'])
        known={v for v,_ in hp}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            indexed=[(a,z,i,n) for a,z,i,n in candidates(b,features_tag(b)) if (i,n) in names]
            for j,(a,z,ident,name) in enumerate(indexed):
                limit=indexed[j+1][0] if j+1<len(indexed) else len(b)
                g['indexedNameNodes']+=1
                try:
                    item,error=body(b,z,limit,code)
                except (AssertionError,UnicodeError,IndexError,struct.error):
                    item,error=None,'invalidStringOrShort'
                if not item:
                    g[error]+=1
                    continue
                q,p,t,end,n=item
                g['nodesRead']+=1
                g['bytesAfterId']+=end-z
                g['childReferences']+=n
                c0,build0,c1=struct.unpack_from('<III',b,p+21)
                build1=u32(b,p+41)
                c1pair=(c1,build1)
                g['lastVersionKnownHistory']+=c1 in known
                g['lastPairExact']+=c1pair in hp
                g['firstPairPresent']+=bool(c0)
                g['firstPairExact']+=(c0,build0) in hp
                if c1 not in known:
                    errors.append([sha,s['id'],a,c1,build1])
                tail_time=clock(b,t+46)
                flipped=clock(b,t+46,True)
                g['zeroTime']+=b[t+46:t+54]==bytes(8)
                g['historySecondExact']+=tail_time in hd
                g['historyFlippedExact']+=flipped in hd
                g['featureCreationSecondExact']+=tail_time in date_index
                g['featureCreationFlippedExact']+=flipped in date_index
                g['knownDatesBetween1992And2033']+=700_000_000<=tail_time<=2_000_000_000
                g['flippedDatesBetween1992And2033']+=700_000_000<=flipped<=2_000_000_000
                g['lastVersionAfterLastSave']+=c1>code
                fields['sameVersionPair']+=(c0,build0)==c1pair
                rows.append([sha,s['id'],a,z,q,p,t,end,ident,n,[c0,build0],[c1,build1]])
    total=Counter()
    for x in codes.values():
        total.update(x)
    data=json.dumps(rows,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(files=len(seen),totals=total,byCode=codes,fields=fields,errors=errors,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
