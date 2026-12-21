"""Compare full native bodies only at counted-name fences."""
import base64,hashlib,json,lzma,re,struct,sys
from collections import Counter,defaultdict

def u(b,p):return struct.unpack_from('<H',b,p)[0]
def short(b,p):return 0<=p and p+2<=len(b) and 0x8000<=u(b,p)<0xffff
def right(b,p):
    if not (short(b,p) and short(b,p+2) and b[p+4:p+7]==b'\xff\xfe\xff' and p+8<=len(b)):return False
    n=b[p+7]
    if not 0<n<255 or p+8+2*n>len(b):return False
    try:text=b[p+8:p+8+2*n].decode('utf-16le')
    except UnicodeError:return False
    return bool(text.strip()) and '\x00' not in text

L=b'\xff\xff\x01\x00'
E=b'\xff\xfe\xff\x00'
SEP=bytes(56)
def left(b,p):return p>=4 and b[p-4:p]==E and b[p:p+56]==SEP

def own(m,b):
    a=m.start()
    if a+6>len(b):return None
    n=u(b,a+4);p=a+6+n
    if not 3<=n<=64 or p>len(b):return None
    t=b[a+6:p]
    return (a,p,t.decode('ascii')) if re.fullmatch(rb'(?:mo|uo|sg|su|dm)[A-Za-z0-9_]+',t) else None

def hd(b):return hashlib.sha256(b).hexdigest()

ct=Counter(); metrics=defaultdict(Counter); matches=[]; fingerprints=defaultdict(set); seen=set(); relaxed=defaultdict(Counter); repeatedProfile=defaultdict(set); relaxedSignature=defaultdict(set)
for line in sys.stdin:
    h,i,c,data=json.loads(line); b=base64.b64decode(data,validate=True)
    assert (h,i) not in seen;seen.add((h,i))
    ct['net streams']+=1
    ct['net native bytes']+=len(b)
    T=defaultdict(list)
    for m in re.finditer(re.escape(L),b):
        hit=own(m,b)
        if hit is None:continue
        a,p,t=hit
        if t=='moFromEndSpec_c':
            ct['same-class literal sightings']+=1
            if left(b,a-130):
                w=[k for k in (32,34,36,38,40) if right(b,p+k)]
                ct['left-checked literal width '+str(w)]+=1
        for n in (32,36):
            if not right(b,p+n):continue
            raw=b[p:p+n]
            item=(a,p,p+n,t,left(b,a-130))
            T[raw].append(item)
    for m in re.finditer(re.escape(E),b):
        a=m.start()+4
        for span,tag,n in ((170,130,36),(194,158,32),(162,126,32)):
            k=a+tag;s=k+2;e=s+n
            assert e==a+span-2
            if not(short(b,k) and right(b,e)):continue
            body=b[s:e]
            known=T.get(body,())
            prior=[z for z in known if z[2]<=k]
            if not left(b,a):
                q=relaxed[span]
                q['without zero-prefix guard candidates']+=1
                if any(z[3]=='moFromEndSpec_c' for z in prior):
                    q['earlier full body from-end']+=1
                    relaxedSignature[span].add(hd(body))
                    q['zero prefix and final all-one u32 body']+=not any(body[:-4]) and body[-4:]==b'\xff'*4
                    q['competing earlier class']+=any(z[3]!='moFromEndSpec_c' for z in prior)
                    q['fenced earlier full body from-end']+=any(z[3]=='moFromEndSpec_c' and z[-1]for z in prior)
                continue
            q=metrics[span]
            q['left and right fenced short candidates']+=1
            if not any(body):q['all zero body']+=1
            later=[z for z in known if z[0]>=e]
            q['later full body copy']+=bool(later)
            q['earlier body any literal']+=bool(prior)
            classes=sorted({z[3] for z in prior})
            q['earlier competing class']+=any(t!='moFromEndSpec_c' for t in classes)
            for label in classes:q['class '+label]+=1
            fs=[z for z in prior if z[3]=='moFromEndSpec_c']
            shift=[]
            for hop in (-4,-2,2,4):
                sh=[z for z in T.get(b[s+hop:e+hop],()) if z[2]<=k]
                q['shift checks']+=1
                q['shift full prior copy']+=bool(sh)
                q['shift same-class copy']+=any(z[3]=='moFromEndSpec_c' for z in sh)
                shift.append([hop,sorted({z[3] for z in sh})])
            if not fs:continue
            strict=[z for z in fs if z[-1]]
            q['earlier from-end body']+=1
            q['fenced earlier from-end body']+=bool(strict)
            q['unique class among earlier literal bodies']+=classes==['moFromEndSpec_c']
            q['one earlier source instance']+=len(fs)==1
            q['all zero from-end body']+=not any(body)
            q['nonzero distinct byte positions count '+str(sum(v!=0 for v in body))]+=1
            fingerprints[span].add(hd(body))
            repeatedProfile[span].add(tuple(j for j,v in enumerate(body) if v!=0))
            q['exact single u32 all-one word with all other bytes zero']+=any(
                body[j:j+4]==b'\xff'*4 and not any(body[:j]+body[j+4:]) for j in range(0,n-3,2))
            matches.append([h,i,c,hd(b),a,e+2,s,e,fs,classes,shift])
print(json.dumps({'counts':ct,'candidateCounts':metrics,'relaxedDiagnostic':relaxed,'relaxedDistinctMatches':{k:len(v)for k,v in relaxedSignature.items()},'nonzeroOffsetsWithinMatchedBodies':{k:sorted(v)for k,v in repeatedProfile.items()},'distinctFullBodySignatures':{k:len(v)for k,v in fingerprints.items()},'matches':sorted(matches)},sort_keys=True,separators=(',',':')))
