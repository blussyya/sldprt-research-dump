"""Audit class-admission evidence separately from a repeated constant body."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,re,struct,sys

S,P,REG,FR=map(Path,sys.argv[1:])
witness=S/'EXP1910/net-proof.json'
# Load EXP1910's documented predicates, not its stdin part scanner.
source=(S/'EXP1910/check.py').read_text().split('ct=Counter(); metrics=')[0]
ns={}
exec(compile(source,'EXP1910/check.py','exec'),ns)
short,right,left,own=map(ns.get,['short','right','left','own'])
raw={}
for line in P.read_text().splitlines():
    h,c,rr=json.loads(line)
    raw.update({(h,i):(bytes(base64.b64decode(v)),c)for i,n,v in rr if n.endswith('-ResolvedFeatures')})

used=defaultdict(list)
for r in json.loads(witness.read_bytes())['matches']:used[tuple(r[:2])].append(r)
register={(r['h'],r['i']):r for r in json.loads(REG.read_bytes())}
anchors=json.loads(FR.read_bytes())
assert not anchors['anchors'] and not anchors['rows']
with __import__('lzma').open(S/'EXP732/held-out-ice-from-and-derived-groups.json.xz','rt') as f:
    positive=json.load(f)['shortFromEnd']
assert len(positive)==120 and all(r[2]==9000 and r[6]-r[5]==34 and r[7]==r[8] for r in positive)
assert {r[1] for r in positive}.isdisjoint({h[:8] for h,i in used})
counts=Counter()
def u(b,p):return struct.unpack_from('<H',b,p)[0]
def valid(b,p):
    return 0<=p and p+36<=len(b) and short(b,p) and right(b,p+34)
def da(b,p):
    return own(type('At',(),{'start':lambda self:p})(),b)

proof=[]
for (hash0,i),cases in sorted(used.items()):
    b,c=raw[hash0,i]
    reg=register[hash0,i]
    digest=sha256(b).hexdigest()
    ds=[d for m in re.finditer(rb'\xff\xff\x01\x00',b) if (d:=own(m,b))]
    assert reg['reached']<min(x[8][0][0] for x in cases)
    caseProof=[]
    for h,sid,code,dg,a,z,p,e,src,classes,sh in cases:
        assert digest==dg and code==c==9000 and sid==i and len(src)==1 and e-p==32 and z-a==194
        tagAt=p-2
        assert tagAt-a==158 and left(b,a) and valid(b,tagAt)
        old,d0,z0,name,lf=src[0]
        assert da(b,old)==(old,d0,'moFromEndSpec_c') and e==p+32 and z0==d0+32 and right(b,z0)
        const=b[p:e]
        assert const==b[d0:z0]==bytes(28)+b'\xff'*4 and classes==['moFromEndSpec_c'] and not lf
        w=u(b,tagAt);index=w&32767
        assert reg['intro']<index and any(r[0]==tagAt and r[3] is None and not r[4] for r in reg['report'])
        early=[]; rawTags=[]; others=[]
        for m in re.finditer(re.escape(b[tagAt:tagAt+2]),b):
            q=m.start()
            if q<old:early.append(q)
            full=valid(b,q)
            equal=full and b[q+2:q+34]==const
            if full:counts['sameTagFencedUses']+=1
            if equal:counts['sameTagFencedConstantUses']+=1
            rawTags.append([q,full,equal,bool(equal and left(b,q-158))])
        for m in re.finditer(re.escape(const),b):
            q=m.start()-2
            if q<0 or q+2==d0 or not valid(b,q):continue
            w1=u(b,q)
            if w1==w:continue
            others.append([q,w1,left(b,q-158)])
        bounds=[]
        for delta in (-4,-2,2,4):
            q=tagAt+delta
            lit=valid(b,q) and b[q+2:q+34]==const and left(b,q-158)
            same=short(b,q) and u(b,q)==w
            bounds.append([delta,lit,same])
            assert not (lit and same)
        competing=[(o,p1,k) for o,p1,k in ds if old<o<tagAt]
        fr=[o for o,p1,k in ds if k=='moFR_c' and old-512<=o<=z0+512]
        counts['cases']+=1
        counts['earlierRawTagOccurrences']+=len(early)
        counts['interveningLiteralDeclarations']+=len(competing)
        counts['otherTagsFencedConstantUses']+=len(others)
        counts['otherTagsFullyFencedConstantUses']+=sum(t[2]for t in others)
        counts['literalAndCandidateNextClassEqual']+=u(b,z0)==u(b,e)
        counts['literalAndCandidateNodeClassEqual']+=u(b,z0+2)==u(b,e+2)
        counts['nearLiteralFRDeclarations']+=len(fr)
        caseProof.append(dict(start=a,end=z,tagAt=tagAt,localTag=w,literal=old,literalEnd=z0,
          literalNextTags=[u(b,z0),u(b,z0+2)],candidateNextTags=[u(b,e),u(b,e+2)],
          priorRawTag=early,sameTagUses=rawTags,otherFencedTagUses=others,shifted=bounds,
          interveningClassCount=len(competing),firstInterveningClass=competing[0][0]if competing else None,
          nearbyFR=fr))
    proof.append(dict(h=hash0,i=i,c=c,digest=digest,reader=reg,cases=caseProof))
print(json.dumps(dict(counts=counts,streams=proof,fullFRAnchors=len(anchors['anchors']),separateEarlierValidatedShortUses=len(positive)),sort_keys=True,separators=(',',':')))
