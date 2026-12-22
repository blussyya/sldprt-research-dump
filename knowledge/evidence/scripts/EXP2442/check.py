from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import base64,gzip,json,re,struct,sys,zlib

S,P=map(Path,sys.argv[1:3]); mode=sys.argv[3]
sys.path[:0]=[str(S/f'EXP{i}') for i in (203,268,1220)]
from feature_nodes import body,candidates,clock,features_tag
from topology_naming_rows import naming
from check_legacy_release_prefixes import history_versions
G=bytes.fromhex("231dd571da8148a2a85898b21b89ef99")

def keywords(name,b):
    if name.endswith('__ZLB'):
        assert b.startswith(G)
        p=16;x=[]
        while p+8<=len(b):
            n,c=struct.unpack_from('<II',b,p);p+=8
            if n==c==0:
                assert p==len(b)
                b=b''.join(x); break
            assert n and c and p+c<=len(b)
            de=zlib.decompressobj();t=de.decompress(b[p:p+c]);p+=c
            assert de.eof and not de.unused_data and len(t)==n
            x.append(t)
        else: raise ValueError('Keywords terminator missing')
    assert b'<!DOCTYPE' not in b.upper()
    return {(int(x.get('id')),x.get('Name'),x.get('Type') or x.tag) for x in ET.fromstring(b if b.startswith(b'<') else b[1:]).iter()
            if x.get('Name') and x.get('id') and x.get('id').isdigit()}


proof=json.loads(P.read_bytes())
group=proof['mode']
assert group in ('original','net')
rows=[q for q in proof['rows'] if q['strictLeft'] and len(q['eligiblePairs'])==1
      and all(not any(x) for x in q['shifted'])]
assert len(rows)==(54 if group=='original' else 60)
W=defaultdict(list)
for q in rows:W[q['h'],q['i']].append(q)
if mode=='scope':
    print(json.dumps(dict(rows=[[h]for h in sorted({h for h,i in W})])));raise SystemExit
assert group==mode
I=defaultdict(dict)
if mode=='original':
    for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        I[h,i][a]=[z,q,p,t,end,k]
sig=bytes.fromhex('7dc39425ad49b254')*2
u32=lambda b,p:struct.unpack_from('<I',b,p)[0]
u16=lambda b,p:struct.unpack_from('<H',b,p)[0]
def header(b,p):
    return 32768<=u16(b,p)<65535 and (u32(b,p+2),u32(b,p+6),u32(b,p+15))==(1,0,3) and b[p+22:p+38]==sig
def ary(b,p,n):return struct.unpack_from(f'<{n}H',b,p)
def nz(v):return tuple(x for x in v if x)
C=Counter(); R=[]
for h,c,data in map(json.loads,sys.stdin):
    N=defaultdict(set)
    hist=set()
    for i,n,x in data:
        b=base64.b64decode(x,validate=True)
        if 'keywords' in n.lower():
            try: found=keywords(n,b)
            except (ValueError,AssertionError,ET.ParseError,zlib.error,struct.error):continue
            for ident,name,t in found:N[ident,name].add(t)
        if n.rsplit('/',1)[-1]=='History':hist.update(history_versions(b))
    for i,n,x in data:
        J=W.pop((h,i),[])
        if not J:continue
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=base64.b64decode(x,validate=True); D=sha256(b).hexdigest()
        try:nodes=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):nodes=[]
        typed=[]; lexical=[]
        C['inputStreams']+=1
        C['streamsWithKeyWords']+=bool(N)
        C['rawNameCandidates']+=len(nodes)
        for k,(a,z,id,name) in enumerate(nodes):
            try:y,_=body(b,z,nodes[k+1][0] if k+1<len(nodes) else len(b),c)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
            if not y:continue
            C['completeParsedBodies']+=1
            if mode=='original' and [z,*y[:4],id]!=I[h,i].get(a):continue
            C['passPhysicalIndexOrNet']+=1
            q,_,t,end,cnt=y
            row=(a,end,id,clock(b,t+46),ary(b,q-2*cnt,cnt))
            lexical.append(row)
            if len(N[id,name])==1:typed.append(row)
        for r in J:
            a,z,p,q,x,y=(r[k]for k in ('a','z','p','q','x','y'))
            assert r['c']==c and r['cfg']==int(m[1]) and D==r['rfDigest']
            counts=r['stored']
            assert [u32(b,p+10),u32(b,q+10)]==counts and header(b,p) and header(b,q) and u16(b,p)==u16(b,q)
            assert b[x-8:x+32]==b[y-8:y+32]
            v,zero,flag=struct.unpack_from('<III',b,z)
            assert v in hist and v==r['release'] and zero==0 and flag in (0,128,524416) and b[z+12:z+48]==bytes(36)
            key=naming(b,a-16)
            assert key and 0<key[2]<65536 and 700000000<=key[3]<=2200000000
            context=[j for j in typed if j[1]<=a and j[2:4]==key[2:]]
            C['windows']+=1;C['hasTypedRF']+=bool(typed);C['earlierExactKey']+=bool(context);C['hasBoundedArchiveNodes']+=bool(lexical)
            C['boundedArchiveEarlierKey']+=any(j[1]<=a and j[2:4]==key[2:] for j in lexical)
            earlier=[j for j in typed if j[1]<=a]
            later=[j for j in typed if j[0]>=z]
            roster=nz(tuple(j[2]for j in typed))
            earlier_ids=nz(tuple(j[2]for j in earlier))
            o=[]
            for s,count,bound,trailer in zip((p,q),counts,(q,y-8),(10,12)):
                start=s+38;end=start+count*2
                assert end<=bound and bound-end-trailer in (0,2,4) and not any(b[end:bound])
                raw=ary(b,start,count);v=nz(raw)
                groups={'all':typed,'own':context,'earlier':earlier,'later':later,'boundedArchive':lexical}
                tests={}
                shifted=[nz(ary(b,start+d,count)) for d in (-4,-2,2,4)]
                for name,items in groups.items():
                    t=[nz(j[4]) for j in items if nz(j[4])]
                    tests[name]=[len(t),sum(v==k for k in t),sum(raw==j[4] for j in items),
                                 sum(v[::-1]==k for k in t),sum(w==k for k in t for w in shifted)]
                rosterTests=[v==roster,v==earlier_ids,v[::-1]==roster,v[::-1]==earlier_ids,
                             sum(t in (roster,earlier_ids) for t in shifted)]
                C['lists']+=1
                C['listsWithTypedChildComparator']+=bool(tests['all'][0])
                C['completeChildMatches']+=tests['all'][1]
                C['boundedArchiveChildComparators']+=bool(tests['boundedArchive'][0])
                C['boundedArchiveChildMatches']+=tests['boundedArchive'][1]
                C['completeRosterMatches']+=sum(rosterTests[:2])
                L0=tuple(j[2] for j in lexical)
                L1=tuple(j[2] for j in lexical if j[1]<=a)
                lexicalTests=[v==L0,v==L1,v[::-1]==L0,v[::-1]==L1,
                              sum(t in (L0,L1) for t in shifted),bool(L0 and set(v)<=set(L0))]
                C['boundedWholeRosterMatches']+=sum(lexicalTests[:2])
                C['boundedReverseRosterMatches']+=sum(lexicalTests[2:4])
                C['boundedShiftRosterMatches']+=lexicalTests[4]
                C['boundedRosterMembership']+=lexicalTests[5]
                C['mereRosterMembership']+=bool(roster and set(v)<=set(roster))
                C['shiftChild']+=tests['all'][4];C['shiftRoster']+=rosterTests[-1]
                C['equalChildCardinality']+=sum(len(v)==len(nz(j[4])) for j in typed if nz(j[4]))
                C['reverseChild']+=tests['all'][3];C['reverseRoster']+=sum(rosterTests[2:4])
                o.append(dict(start=start,end=end,slots=count,nonzero=len(v),tests=tests,rosterTests=rosterTests,boundedRosterTests=lexicalTests))
            R.append(dict(h=h,i=i,c=c,cfg=r['cfg'],a=a,z=z,digest=D,typed=len(typed),
                          boundedArchive=len(lexical),earlier=len(earlier),later=len(later),ownerNodes=[j[0] for j in context],lists=o))
assert not W
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda t:(t['h'],t['i'],t['a']))),sort_keys=True,separators=(',',':')))
