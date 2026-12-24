import base64,collections,datetime,hashlib,json,lzma,struct,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP1166'))
from check_cmgr_alias_and_clock import object_end,string,u32,windows_seconds,PREFIXES
d=json.loads(Path(sys.argv[3]).read_text())
W={(h,i):(c,z,n)for h,i,c,a,z,_,_,n,_ in d['rows']}if mode=='original' else {}
P=collections.defaultdict(list)
source=(S/'EXP1166'/f'{mode}-cmgr-clocks.json.xz').read_bytes()
assert hashlib.sha256(source).hexdigest()=={'original':'8b8131aacade1c9064477f229778f2c44435ef146d15ce3d17495e1332e3a9b2','net':'6dd14da6fd9eeb3822591fb8529596707839a658e1cfe6fc0988572784b8c269'}[mode]
for row in json.loads(lzma.decompress(source)):
    if row[8]is not None:P[row[0],row[1]].append(row)
C=collections.Counter()
rows=[]
seen=set()
def history(b):
    q=object_end(b,0)
    n=u32(b,q);q+=4
    assert n<=1000
    rows=[]
    for _ in range(n):
        seconds=u32(b,q+6)
        q,_=string(b,q+10)
        release=u32(b,q)
        q=object_end(b,q+4)
        n=u32(b,q);q+=4
        assert n<=100
        words=[u32(b,q+4*j)for j in range(n)]
        q+=4*n
        date=words[-1]&0xffffff if words else 0
        rows.append((release,seconds or None,bool(words and words[0]>>24==1),date or None))
    return rows
for ln in sys.stdin:
    h,c,rr,Hjs=json.loads(ln)
    assert h[:8]not in seen;seen.add(h[:8])
    H=[(v,int(datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp())if t else None,created,day)for v,t,created,day in Hjs]
    data={i:(n,base64.b64decode(v))for i,n,v in rr}
    for i,(name,b)in data.items():
        if not name.endswith('CMgr'):continue
        if mode=='original' and (h,i)not in W:continue
        source=P.get((h[:8],i),[])
        if not source:continue
        if mode=='original':
            cc,z,n=W.pop((h,i))
            source=[r for r in source if r[8]==z]
            assert len(source)==1 and c==cc and len(b)==n
        hh=[v for _,(name,v)in data.items()if name.endswith('History')]
        assert len(hh)==1 and history(hh[0])==H
        for r in source:
            cid,order,p,t,z=r[3],r[4],r[6],r[7],r[8]
            if z not in (139,143,147,199):
                C['widthOther']+=1
                continue
            assert b.startswith(bytes.fromhex('ffff01001400')+b'moConfigurationMgr_c')
            assert p+46==t and b[p:p+18] in PREFIXES
            assert b[t-4:t]==b'\xff'*4 and b[t+8:t+10]==bytes((2,0))
            assert b[z:z+8]==b[t:t+8] and b[z-72:z-68]==bytes(4) and b[z-64:z-60]==bytes(4)
            assert H
            v,day=u32(b,z-68),u32(b,z-56)
            first=H[0];latest=H[-1]
            ver=v==first[0]
            build=ver and day==first[3]
            C['scope']+=1
            C['current']+=v==c
            C['historyAny']+=v in {q[0]for q in H}
            C['firstVersionMatch']+=ver
            C['firstPairMatch']+=build
            C['firstPairVersionDiffersLatest']+=build and latest[0]!=v
            C['samePairLater']+=build and any((q[0],q[3])==(v,day)for q in H[1:])
            C['firstPairDifferentCreation']+=build and any(q[2] and (q[0],q[3])!=(v,day)for q in H)
            C['firstVersionNotLatest']+=ver and latest[0]!=v
            C['otherPairWithoutFirst']+=not build and any((q[0],q[3])==(v,day)for q in H[1:])
            C['shiftedFirstVersion']+=sum(u32(b,z-68+s)==first[0]for s in(-4,-2,2,4))
            C['shiftedFirstBuildDay']+=sum(u32(b,z-56+s)==first[3]for s in(-4,-2,2,4))
            sec=windows_seconds(b,z)
            R=[q for q in H if q[1]==sec]
            C['clockExact']+=bool(R)
            C['sameVersionClock']+=any(q[0]==v for q in R)
            C['versionOtherEntry']+=bool(R)and all(q[0]!=v for q in R)and any(q[0]==v for q in H)
            C['firstEqualsMinimumVersion']+=first[0]==min(q[0]for q in H)
            C['buildDayPlausible']+=1900<=day//1000<=2100 and 1<=day%1000<=366
            rows.append([h,i,c,z,hashlib.sha256(b).hexdigest(),hashlib.sha256(hh[0]).hexdigest(),cid,order,t,ver,build,v in {q[0]for q in H},bool(R),any(q[0]==v for q in R)])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
