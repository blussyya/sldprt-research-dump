import base64,json,lzma,re,struct,sys
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path

s,r,m=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(s/f'EXP{i}') for i in (1237,)]
from check_counted_body_scope_gaps import prefix,candidates
from topology_naming_rows import naming
from short_reference_prefixes import KEY

rank=r.read_bytes()
assert sha256(rank).hexdigest()=='e77a08ed2ff308dfe6cd2c6d3a651e68085f6e3a05ebd3d65e4712a3182ce2ba'
source=json.loads(rank)['rows']
keys=['copiedNamingLink.savedSecond','topologyReference.shortTag']
R=[q for q in source if q[5:7]==keys and q[-1]=='Config-N-ResolvedFeatures']
assert len(R)==1297 and sum(q[4]-q[3] for q in R)==34869
older={tuple(q) for q in json.loads((s/'EXP1913/scope.json').read_bytes())['rows']}
assert all((h,c,i,a,z) in older for h,i,c,a,z,*_ in R)
W=defaultdict(list)
N=defaultdict(list)
disjoint={h for h,*_ in source}
for h,i,c,a,z,_,_,l,_ in R:W[h,i].append((a,z,c,l))
if m.startswith('net'):
    held=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
    files={q['h'][:8]:(q['h'],q['code']) for q in held if q['group']=='net' and q['h'] not in disjoint}
    eligible={h:c for h,c in files.values()}
    for k,i,p,*_ in json.load(lzma.open(s/'EXP1160/net-copied-native-words.json.xz')):
        if k in files:
            h,c=files[k]
            N[h,i].append((p,c))
if m.endswith('scope'):
    print(json.dumps(dict(rows=[[h] for h in sorted({h for h,i in W} if m=='scope' else eligible)])))
    raise SystemExit
u16=lambda b,p:struct.unpack_from('<H',b,p)[0]
u32=lambda b,p:struct.unpack_from('<I',b,p)[0]
high=lambda x:32768<=x<65535
shifts=(-4,-2,2,4)
mark=bytes.fromhex('0100000001000100')
lits=tuple(x for x in (b'moPerBodyChooserData_c',b'moPerBodyChooserDataWithFileName_c'))

def ends(b,a,z):
    for t in range(max(a+8,z-54),z-11):
        if b[t:t+8]!=mark:continue
        if t+12==z and high(u16(b,t+8)) and u16(b,t+10)==2:
            yield t,'short'
        if t+16<=z and u16(b,t+8)==65535 and u16(b,t+10)==1:
            n=u16(b,t+12)
            if t+16+n==z and b[t+14:z-2] in lits and u16(b,z-2)==2:
                yield t,'literal'

def alternatives(b,a,z):
    for t,k in ends(b,a,z):
        for p in range(a,t-19):
            e=t-12
            if (e-p)%4 or b[e+4:t]!=bytes(8):continue
            q=tuple(u32(b,j) for j in range(p+4,e,4))
            if not q or not all(101<=v<=255 for v in q) or len(set(q))!=len(q):continue
            yield (p,e,t,k,len(q))

widths={z-a for h,i,c,a,z,*_ in R}
C=Counter({k:0 for k in ('windows','failedBounds','shiftedRight','endGuards','blindAlternatives','storedCountMatches','oldCountGuardMatches','uniqueBlindMatches','shiftedCountMatches','netNoUniqueRight')}); out=[]; hold=[]
prior=__import__('check_literal_body_scope_arrays').check
for h,c,streams in map(json.loads,sys.stdin):
    for i,n,x in streams:
        pending=W.pop((h,i),[]) if m=='original' else N.pop((h,i),[])
        if m=='original' and not pending:continue
        if not re.fullmatch(r'(?:Contents/)?Config-[0-9]+-ResolvedFeatures',n,re.I):
            assert not pending
            continue
        b=base64.b64decode(x,validate=True)
        C['streams']+=1
        right=[v.start()-22 for v in re.finditer(re.escape(KEY),b) if prefix(b,v.start()-20)]
        control=[]
        for q in right:
            for body in lits:
                lit=struct.pack('<3H',65535,1,len(body))+body
                st=q-2-len(lit)
                if st<0 or b[st:q]!=lit+b'\x02\0':continue
                v=prior(b,st-8,q)
                if len(v)==1:
                    C['literalControlCount']+=1
                    hold.append([h,i,c,v[0][0],v[0][1],q])
                    control.append((v[0][0],st-8,q))
        if m=='net':
            p2=[]
            for a,cc in sorted(set(pending)):
                assert cc==c
                if a<16 or not naming(b,a-16):continue
                zz=[z for z in right if z-a in widths]
                if len(zz)!=1:
                    C['netNoUniqueRight']+=1
                    continue
                p2.append((a,zz[0],c,len(b)))
            pending=p2
            pending.extend((q-w,q,c,len(b)) for q in right if q>=12 and b[q-12:q-4]==mark
                           for w in sorted(widths) if q-w>=16 and naming(b,q-w-16)
                           and (q-w,q,c,len(b)) not in p2)
            pending=sorted(set(pending))
        for a,z,cc,l in pending:
            assert l==len(b) and cc==c
            C['windows']+=1
            left=naming(b,a-16)
            if not(left and 0<left[-2]<65536 and 700000000<=left[-1]<=2200000000 and prefix(b,z+2)):
                C['failedBounds']+=1
                continue
            C['shiftedRight']+=sum(bool(prefix(b,z+2+d)) for d in shifts)
            E=list(ends(b,a,z))
            A=list(alternatives(b,a,z))
            M=[p for p in A if u32(b,p[0])==p[-1]]
            B=list(candidates(b,a,z))
            C['endGuards']+=bool(E)
            C['blindAlternatives']+=len(A)
            C['storedCountMatches']+=len(M)
            C['oldCountGuardMatches']+=len(B)
            C['uniqueBlindMatches']+=len(A)==1 and len(M)==1
            C['shiftedCountMatches']+=sum(u32(b,p+d)==k for p,_,_,_,k in M for d in shifts)
            copies=[[p,x,q] for p,e,t,k,f in M for x,y,q in control if q<=a and b[p:t]==b[x:y]]
            C['earlierLiteralPayloadCopies']+=len(copies)
            if E or A or B:out.append([h,i,c,a,z,E,A,M,len(B),copies,sha256(b).hexdigest()])
assert not (W if m=='original' else N)
print(json.dumps(dict(counts=C,rows=sorted(out),literalControl=sorted(hold)),sort_keys=True,separators=(',',':')))
