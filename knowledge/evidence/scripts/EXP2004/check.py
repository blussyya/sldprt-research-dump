from collections import Counter,defaultdict
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import base64,json,lzma,re,struct,sys

s=Path(sys.argv[1]);mode=sys.argv[2]
sys.path.insert(0,str(s/"EXP1160"))
M=import_module("read_copied_native_word_candidates")
source=defaultdict(list); W=defaultdict(list)
raw=lzma.decompress((s/"EXP1160"/f"{mode}-copied-native-words.json.xz").read_bytes())
for h,i,a,t,w,words,owners in json.loads(raw):
    source[h,i].append((a,t,w,tuple(words),owners))
scope=Path(sys.argv[3])
for h,i,c,a,z,*_ in json.loads(scope.read_bytes())["rows"]:
    W[h,i].append((a,z,c))
C=Counter();out=[];refused=[]
for line in sys.stdin:
    h,c,streams=json.loads(line)
    for i,name,b in streams:
        if (h,i)not in W:continue
        b=base64.b64decode(b)
        source_rows=source[h[:8],i]
        keys=defaultdict(list);by=defaultdict(list)
        for a,t,w,words,owners in source_rows:
            k=struct.unpack_from("<4H2I",b,a-16)
            assert M.name(b,a) and struct.unpack_from(f"<{w}i",b,a)==words
            keys[k].append((a,t,w,words));by[t,w].append((k,a,words))
        if mode=="net":
            q=[(a,z,c)for a,z,_ in M.edges(b,{k[-2]for k in keys})]
        else:
            q=sorted(W[h,i])
        del W[h,i]
        sources={x[0]for x in source_rows}
        for a,z,code in q:
            assert c==code
            if a in sources:
                C["alreadyTyped"]+=1
                continue
            C["tests"]+=1
            assert a+4<=z and z+40<=len(b)
            k=struct.unpack_from("<4H2I",b,a-16)
            P=keys[k];C["fullHeaderWitness"]+=bool(P)
            if not P: continue
            if not M.name(b,a):
                C["invalidLeftFrame"]+=1
                continue
            end=list(M.MARK.finditer(b,z+22,z+38))
            r,first,second,typ=M.H.unpack_from(b,z)
            safe=(len(end)==1 and end[0].start()==z+22 and b[z+38:z+40]==bytes(2) and
                  0x8000<=r<0xffff and (first,second)in ((1,0),(0xffffffff,0xffffffff)) and 1<=typ<=4096)
            if not safe:
                C["independentRightFrameRejected"]+=1
                continue
            exact=[(p,t,w,words)for p,t,w,words in P if a+w*4<=z and
                    any(words)and struct.unpack_from(f"<{w}i",b,a)==words]
            if not exact:continue
            C["nonzeroTypedCopies"]+=1
            shape={(t,w)for _,t,w,_ in exact}
            if len(shape)!=1:
                C["mixedWidthOrType"]+=1
                continue
            t,w=next(iter(shape))
            words=struct.unpack_from(f"<{w}i",b,a)
            target=[p for p,t0,w0,v in exact if (t0,w0)==(t,w)and v==words]
            shifts=sum(struct.unpack_from(f"<{w}i",b,a+j)==v for _,t0,w0,v in P for j in (-4,-2,2,4)
                       if w0==w and a+j+4*w<=z)
            same_context_foreign=sum(v==words and q0[:4]==k[:4] and q0[-2:]!=k[-2:]for q0,_,v in by[t,w])
            foreign=sum(v==words and q0[-2:]!=k[-2:]for q0,_,v in by[t,w])
            C["shiftedMatches"]+=bool(shifts)
            C["otherFeatureContextMatches"]+=bool(foreign)
            C["foreignOwnerMatchingTags"]+=bool(same_context_foreign)
            row=[h,i,c,a,z,t,w,min(target),len(target),int(any(p<a for p in target)),shifts,same_context_foreign,foreign,
                 sha256(b[a:a+4*w]).hexdigest(),sha256(b[a-16:a]).hexdigest()]
            if shifts or same_context_foreign or (t,w)!=(74,1):
                refused.append(row);continue
            out.append(row);C["confirmedCopies"]+=1
assert not W
print(json.dumps(dict(inputSHA256=sha256(raw).hexdigest(),counts=C,rows=sorted(out),refused=sorted(refused)),
                 sort_keys=True,separators=(",",":")))
