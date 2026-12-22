"""Check typed font record copies and alternative width-94 comparators."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re
import struct
import sys

S,R,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(S/'EXP211'))
from definition import MGR,font_table

read=lambda p:json.loads(p.read_bytes())
rank=R.read_bytes()
assert sha256(rank).hexdigest()==read(S/'EXP2371/ledger.json')['rankSHA256']
A=[q for q in json.loads(rank)['rows'] if q[5:7]==['style.fontData','style.fontName'] and q[-1]=='Config-N']
assert len(A)==1318 and sum(x[4]-x[3] for x in A)==49754
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n))
if mode=='scope':
    print(json.dumps(dict(rows=[[h] for h in sorted({h for h,i in W})])));raise SystemExit
U=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json'),
              (2355,'extractedDelta','ledger.json'),(2361,'extractedDelta','ledger.json'),
              (2363,'extractedDelta','ledger.json'),(2371,'extractedDelta','ledger.json')):
    for h,i,j,rr in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        U[h,i].extend((a,z) for a,z,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in read(S/f'EXP{n}'/'proposal.json'):
        U[h,i].append((a,z))
P=(S/'EXP1217/check_font_gap_packets.py').read_text()
ctx={'struct':struct,'re':re}
exec(compile(P[P.index('REL='):P.index('\ndef pair(')],'EXP1217','exec'),ctx)
fonts=ctx['fonts']
allow_widths={r[4]-r[3] for r in A}
C=Counter(); S94=[]; H=[]; counts=defaultdict(Counter); sh=(-4,-2,2,4)
def definition(b,c):
    if b.count(MGR)!=1:return []
    out=[]
    try:font_table(b,b.index(MGR),c,out)
    except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):return []
    records=[]
    for j,(p,z,k) in enumerate(out):
        if k!='fontUseKey':continue
        (a,b0,t),(u,v,l),(q,e,m)=out[j+1:j+4]
        assert t in ('classDeclaration','classReference') and l=='fontStyleKey' and m=='fontWordsUnknown'
        assert (z,b0,v)==(a,u,q)
        if b[p+3] and b[u+3]:
            records.append((p,b[p:e],b[p:z],b[u:e]))
    return records

for line in sys.stdin:
    h,c,streams=json.loads(line)
    B={}
    Z=defaultdict(list)
    defs=[]
    for i,n,raw in streams:
        b=b64decode(raw)
        if n.lower().endswith('definition'):
            defs.extend((i,*x) for x in definition(b,c))
            continue
        k=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        if not k:continue
        F=list(fonts(b,c)); cfg=int(k[1])
        FS=[]
        for p,e,*_ in F:
            q=p+4+2*b[p+3]
            assert q+(68 if c>=17000 else 64)==e
            FS.append((p,q,e))
            Z[b[q:e]].append((i,cfg,p,q,e))
        B[i]=(cfg,b,FS)
    for i,(cfg,b,F) in B.items():
        spans={(x[2],y[0]):(x,y) for x,y in zip(F,F[1:]) if x[2]<y[0]}
        Q=W.pop((h,i),[]) if mode=='original' else [(c,a,z,len(b))for a,z in spans if z-a in allow_widths]
        for cc,a,z,n in Q:
            assert c==cc and n==len(b)
            C['rankOrWidthSelected']+=1
            C['rankOrWidthBytes']+=z-a
            if (a,z) not in spans:
                C['refusedFontFlank']+=1;continue
            C['checkedFontFlanks']+=1
            LL,RR=spans[a,z]
            local=counts[c,z-a]
            local['windows']+=1
            w=LL[2]-LL[1]
            if z-a>=w:
                C['longEnoughForInlineFont']+=1
                C['withSiblingFontComparator']+=any(si!=i for v in Z.values() for si,*_ in v)
                for p in range(a,z-w+1):
                    C['fullInlineCandidateOffsets']+=1
                    q=b[p:p+w]
                    if q not in Z:continue
                    if mode=='original' and any(t<p+w and p<u for t,u in U[h,i]):
                        C['fullInlineAtMappedSlot']+=1;continue
                    peers=Z[q]
                    C['fullInlineOwn']+=any(x[0]==i for x in peers)
                    C['fullInlineSibling']+=any(x[0]!=i for x in peers)
                    C['fullInlineWithExactNameInGap']+=any(p-(x[3]-x[2])>=a and b[p-(x[3]-x[2]):p]==B[x[0]][1][x[2]:x[3]] for x in peers)
                    H.append([h,i,c,a,z,p,'inline',peers])
                for q in (LL[1],RR[1]):
                    C['typedInlineControls']+=b[q:q+w] in Z
                    C['shiftedInlineControls']+=sum(b[q+d:q+d+w] in Z for d in sh)
            C['typedDefinitionComparator']+=bool(defs)
            raw=b[a:z]
            strpairs=0; ordered=0
            for j,p,full,s0,s1 in defs:
                for rel in re.finditer(re.escape(full),raw):
                    C['wholeDefinitionEntry']+=1
                    H.append([h,i,c,a,z,a+rel.start(),'Definition',j,p])
                for rel in re.finditer(re.escape(s0),raw):
                    q=rel.end()
                    strpairs+=sum(raw[q+d:q+d+len(s1)]==s1 for d in (0,2))
                    ordered+=sum(raw[q+d:q+d+len(s1)]==s1 for d in (0,2,4))
            C['definitionStringsPlusWords']+=strpairs
            C['definitionStringsExtraShift']+=ordered-strpairs
            if z-a!=94:continue
            g=b[a+12:a+20]
            matches=[]
            for j,(g0,bb,FF) in B.items():
                for p,q,e in FF:
                    for slot in (0,24):
                        if bb[q+slot:q+slot+8]==g:
                            matches.append([j,g0,p,slot])
            shifts=[]
            for d in sh:
                shifted=b[a+12+d:a+20+d]
                value=abs(struct.unpack('<d',shifted)[0])
                shifts.append(sum(shifted==bb[q+slot:q+slot+8] for _,bb,FF in B.values()
                             for p,q,e in FF for slot in (0,24)) if 1e-12<=value<=1000 and value!=1 else 0)
            previous=[m[-1] for m in matches if m[0]==i and m[2]==LL[0]]
            following=[m[-1] for m in matches if m[0]==i and m[2]==RR[0]]
            S94.append(dict(h=h,i=i,cfg=cfg,c=c,a=a,z=z,previous=previous,following=following,
                            ownAlternates=sum(m[0]==i and m[2] not in (LL[0],RR[0]) for m in matches),
                            siblingAlternates=sum(m[0]!=i for m in matches),shifted=shifts,
                            ownComparisonFonts=len(F),siblingComparisonFonts=sum(len(FF) for j,(_,_,FF) in B.items() if j!=i),
                            outsideSlot=not any(t<a+20 and a+12<u for t,u in U[h,i])))
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=C,width94=sorted(S94,key=lambda r:(r['h'],r['i'],r['a'])),
                      hits=sorted(H),byCodeWidth=[[c,w,k] for (c,w),k in sorted(counts.items())]),sort_keys=True,separators=(',',':')))
