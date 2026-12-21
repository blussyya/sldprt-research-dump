import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,re,struct,sys,zlib
from pathlib import Path
from xml.etree import ElementTree as ET

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP1281'))
import check_config_light_children as L
mode=sys.argv[2]
scope=json.load(lzma.open(sys.argv[3]))['rows']
widths={r[4]-r[3] for r in scope}
orig=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert len(net)==1000 and not net&orig
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope:W[h,i].append((c,a,z,n))
def keywords(v,n):
    if n.lower().endswith('__zlb'):
        if len(v)<32 or v[:16]!=bytes.fromhex('231dd571da8148a2a85898b21b89ef99'): return None
        a,z=struct.unpack_from('<II',v,16)
        if z+32!=len(v) or any(v[-8:]) or not 0<a<128<<20:return None
        d=zlib.decompressobj()
        t=d.decompress(v[24:24+z],a+1)
        if len(t)!=a or not d.eof or d.unused_data or d.unconsumed_tail:return None
    else:t=v
    return {(int(q.get('id')),q.get('Name'))for q in L.xml(dict(data=t,type='KeyWords'))
            if q.get('id','').isdigit() and q.get('Name')}
hist={(r['file'],r['stream']):{t['nameAt']:t for t in r['rows']}
      for r in json.load(lzma.open(S/'EXP1281/original-lights.json.xz'))['rows']}
C=Counter();entries=[];seen=set();accepted=set();codes=set()
for h,c,R in map(json.loads,sys.stdin):
    assert h not in seen and h in (orig if mode=='original' else net)
    seen.add(h)
    index=set()
    for i,n,v in R:
        if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
            try: index.update(keywords(base64.b64decode(v,validate=True),n) or ())
            except (ET.ParseError,ValueError,zlib.error):pass
    for i,n,v in R:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
        X=W.pop((h,i),[])
        if mode=='original' and not X:continue
        b=base64.b64decode(v,validate=True)
        seq=None
        if index:
            N=L.named_nodes(b,index)
            seq=L.environment(b,N,c)
        lookup={}
        if seq:
            root,stop,rr=seq
            for r,t in zip(rr,rr[1:]):
                a,z=r['nameAt'],t['nodeAt']
                if z-a not in widths:continue
                lookup[a,z]=(r,t)
                if mode=='net': X.append((c,a,z,len(b)))
        for cc,a,z,n in X:
            assert cc==c and n==len(b)
            flags=Counter(keywordIndex=bool(index),closedEnvironment=bool(seq))
            f=None
            if (a,z) in lookup:
                r,t=lookup[a,z]
                y,end=r['nameEnd'],r['end']
                assert t['kind']=='directional' and t['at']==end and a<y<end<z
                flags['exactGapRole']+=1
                flags['nextLiteral']+=b[end:z]==L.D
                flags['recordsNamesEqual']+=r['nodeName']==r['displayName']
                flags['historicalFramesExact']+=all(hist.get((h,i),{}).get(a,{}).get(k)==r[k] for k in ('nameAt','nameEnd','end','kind'))
                for q in (-4,-2,2,4):
                    flags['shiftedLightName']+=L.fields(b,r['bodyAt']+q,stop,r['kind']) is not None
                    flags['shiftedEnvironmentCount']+=L.environment(b,N,c,count_offset=q) is not None
                for q in (-1,1):flags['perturbedEnvironmentCount']+=L.environment(b,N,c,count_adjust=q) is not None
                f=[a,y,end,z,r['kind'],r['ordinal']]
                accepted.add(h);codes.add(c)
            C.update(flags);entries.append([h,i,c,a,z,len(b),dict(flags),f])
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,parts=len(accepted),saveCodes=len(codes),rows=sorted(entries)),
    sort_keys=True,separators=(',',':')))
