from collections import Counter,defaultdict
from pathlib import Path
from struct import pack,unpack_from
import base64,gzip,json,lzma,math,re,sys

s,mode,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
sys.path.insert(0,str(s/'EXP195'))
from parameters import features_tag,short

empty=bytes.fromhex("fffeff00")
middle=empty+bytes(4)+b"\xff"*4
flags=pack("<4I",8,16,1,1)
favorite=bytes(4)+b"\xff"*4
left=pack("<d",-1)+bytes(96)
known=defaultdict(list)
if mode=="original":
    for h,i,c,a,z,*_ in json.loads(scope.read_bytes())["rows"]:
        known[h,i].append((c,a,z))
    old={(r["file"],r["stream"],r["at"])for r in
         json.load(lzma.open(s/"EXP1010/checked.json.xz","rt"))["rows"]
         if r["width"]==282 and r["fourZeroPoints"] and r["minusOne"]}
    assert sum(map(len,known.values()))==211
    assert all((h,i,a-152)in old for (h,i),l in known.items() for _,a,_ in l)
else:
    assert mode=="net"
typed={(h,i):{p:(v,t)for p,_,v,t in rows if t}for h,i,rows in
       json.load(gzip.open(s/"EXP195/ranges.json.gz","rt"))}
def closed(b,a):
    z=a+130
    return (a>=156 and z+10<=len(b) and b[a-156:a-152]==empty and
            b[a-104:a]==left and b[a+82:a+94]==middle and b[a+102:a+118]==flags and
            b[z-4:z]==empty and 0x8000<=unpack_from("<H",b,z)[0]<0xffff and
            b[z+2:z+10]==favorite)
def read(b,a,fmt):
    return unpack_from(fmt,b,a)[0]
def finite(b,a):
    x=read(b,a,"<d")
    return x if math.isfinite(x)else None
def positive_pair(b,a):
    x,y=(finite(b,a+j) for j in (94,118))
    return x if x is not None and x>0 and x==y and b[a+94:a+102]==b[a+118:a+126]else None
C=Counter()
cert=[];missing=[];other=[];observed=Counter();codes=set()
controls=(-4,-2,2,4)
seen=set();targetfiles=set();targetstreams=set()
for line in sys.stdin:
    h,c,streams=json.loads(line)
    assert h not in seen;seen.add(h)
    for i,n,text in streams:
        b=base64.b64decode(text)
        assert n.endswith("-ResolvedFeatures")
        wants=sorted(known.pop((h,i),[])) if mode=="original"else [
            (c,m.start()-82,m.start()+48)for m in re.finditer(re.escape(middle),b) if closed(b,m.start()-82)]
        if not wants:
            continue
        targetfiles.add(h);targetstreams.add((h,i));codes.add(c)
        try:
            params=list(short(b,features_tag(b),c))
        except (AssertionError,IndexError,ValueError,UnicodeError):
            if mode!="net":
                raise
            C["unsupportedParameterArchiveStreams"]+=1
            C["boundedWithoutParameterGrammar"]+=len(wants)
            params=[]
        typed_here=typed.get((h,i),{})
        for code,a,z in wants:
            assert c==code and z-a==130 and closed(b,a)
            assert not any(closed(b,a+j)for j in controls)
            C["bounded"]+=1
            x,y=finite(b,a+94),finite(b,a+118)
            C["bothZero"]+=x==0 and y==0
            C["nonzeroWords"]+=int(x not in (None,0))+int(y not in (None,0))
            val=positive_pair(b,a)
            C["bitEqualPositivePair"]+=val is not None
            P=[(p,q,v,label)for p,q,v,label in params if a-v in (279,280,283,284)]
            C["noLocalParameter"]+=not P
            if len(P)!=1 or val is None:
                if x!=0 or y!=0:
                    other.append([h,i,c,a,int(x!=0),int(y!=0),val is not None])
                continue
            p,q,v,label=P[0]
            hits=[j for j,k in ((4,"<I"),(8,"<d"))if read(b,v,k)==val and label.startswith("D")]
            C["localPair"]+=1
            if len(hits)!=1:
                missing.append([h,i,c,a,v,len(hits)])
                continue
            width=hits[0]
            role=width if typed_here.get(p)==(v,width)else 0
            assert not typed_here.get(p) or role==width
            fmt="<I"if width==4 else "<d"
            srcShift=sum(read(b,v+j,fmt)==val for j in controls)
            copies=[(read(b,a+slot+j,"<d")==val)for slot in (94,118)for j in controls]
            C["shiftedSourceChecks"]+=len(controls)
            C["shiftedTargetChecks"]+=len(copies)
            C["shiftedSourceHits"]+=srcShift
            C["shiftedTargetHits"]+=sum(copies)
            C["matchingWidth"+str(width)]+=1
            if role:
                C["independentPMIWidth"+str(role)]+=1
            observed[(width,role,a-v)]+=1
            row=[h,i,c,a,v,width,role,srcShift,sum(copies)]
            cert.append(row)
assert not known
print(json.dumps(dict(counts=C,files=len(targetfiles),streams=len(targetstreams),codes=sorted(codes),inputFiles=len(seen),
    by=[[list(k),v]for k,v in sorted(observed.items())],matches=sorted(cert),
    silentRefusals=sorted(missing),nonzeroWithoutUniquePair=sorted(other)),
    sort_keys=True,separators=(",",":")))
