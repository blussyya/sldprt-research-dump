import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S=Path(sys.argv[1]);mode,step=sys.argv[2:4]
def xz(p):return json.loads(lzma.decompress(p.read_bytes()))
sys.path[:0]=[str(S/f'EXP{x}') for x in (266,567,268)]
from short_reference_prefixes import body_width,component,short
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
G=defaultdict(list)
if mode=='net-pinned':
    r=xz(S/'EXP1241/net-component-tails.json.xz')['rows']
    assert len(r)==68 and len({q['file'] for q in r})==13
    for q in r:
        c=q['code'];outer=q['end'];top=outer+2+body_width(c)+3
        G[q['file'],q['stream']].append([c,outer,outer+2,None,None,top,top+38,None,None,None,None])
else:
    P=S/'EXP266'/('ranges.json.xz' if mode=='original' else 'holdout-ranges.json.xz')
    r=xz(P);assert len(r)=={'original':11321,'net':21051}[mode]
    for h,i,*row in r:G[h,i].append(row)
if step=='scope':
    print(json.dumps(dict(rows=sorted(G))));sys.exit()
counts=Counter();raw=[]
orig=set(xz(S/'EXP186/atlas.json.xz'))
bk=xz(S/'EXP1655/proof.json.xz')['original' if mode=='original' else 'net']['rows']
backs=Counter('equal' if x['second']==x['atom'] else 'distinctPositive' if x['second']>0 else 'zero'
              for x in bk)
assert backs=={'equal':35 if mode=='original' else 15,'zero':1}
Q=lambda b,p:struct.unpack_from('<I',b,p)[0]
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
D=(-4,-2,2,4)
def dual(b,a,q,c):
    if a<0 or q+58>len(b) or not(short(H(b,a)) and short(H(b,a+2))) or H(b,a+4)!=2:return
    if b[a+6:a+11] not in (bytes(5),bytes.fromhex('0000400000')):return
    if not prefix(b,q) or component(b,q,body_width(c))!=a+4:return
    x,y=Q(b,a+11),Q(b,a+15)
    return (x,y) if 0<x<65536 and 0<=y<65536 else None
for h,c,rs in map(json.loads,sys.stdin):
    for i,n,v in rs:
        q=G.pop((h,i),[]);m=re.fullmatch(r'(?:Contents/)?Config-([0-9]+)-ResolvedFeatures',n,re.I)
        assert m and q
        cfg=int(m[1]);b=base64.b64decode(v,validate=True);dg=sha256(b).hexdigest()
        for cc,outer,begin,x,y,top,end,kind,tag,ct,label in q:
            assert c==cc and top+38==end and begin==outer+2 and outer+4<=len(b)
            counts['roster']+=1
            assert prefix(b,top) and component(b,top,body_width(c))==begin and (ct is None or H(b,outer)==ct)
            vals=dual(b,outer-2,top,c)
            if vals is None:
                counts['twoTagBodyGuardRefused']+=1
                continue
            t,u=vals
            if not u:counts['zero']+=1;continue
            if t==u:counts['equal']+=1;continue
            counts['distinctPositive']+=1
            name=naming(b,end)
            if not name or not 0<name[2]<65536 or not 700000000<=name[3]<=2200000000:
                counts['fullStampRefused']+=1;continue
            sfx=struct.unpack_from('<i',b,end+16)[0]
            if not 0<sfx<65536:
                counts['oneWordFitCandidateRefused']+=1;continue
            if any(dual(b,outer-2+d,top+d,c) is not None for d in D):
                counts['frameShiftRefused']+=1;continue
            if h.startswith('0739c559') or mode.startswith('net') and h in orig:
                counts['discoveryOrOriginalExcluded']+=1;continue
            counts['candidates']+=1
            raw.append([h,i,c,cfg,outer-2,top,dg,label])
counts["missingRosterEntries"]=sum(map(len,G.values()))
counts["missingRosterStreams"]=len(G)
counts["missingRosterFiles"]=len({h for h,i in G})
print(json.dumps(dict(backup=backs,counts=counts,missing=sorted((h,i,len(q)) for (h,i),q in G.items()),rows=sorted(raw)),sort_keys=True,separators=(',',':')))
