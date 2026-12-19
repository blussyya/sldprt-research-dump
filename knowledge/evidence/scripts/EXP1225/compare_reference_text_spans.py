"""Compare span words with both stored spellings of the right-hand side."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP1219'))
from read_compiled_reference_operands import LHS,TOKEN,net,original,string
def units(s):return len(s.encode('utf-16le'))//2
def coords(text):
 a=[]
 compact=0
 for m in TOKEN.finditer(text):
  v=m[0]; q=int(v.startswith('"')and v.endswith('"'))
  x=units(text[:m.start()]); y=units(text[:m.end()]);n=y-x
  a.append([(x,y),(x+q,y-q),(compact,compact+n),(compact+q,compact+n-q)])
  compact+=n
 return a
def run(streams,DB,out):
 G=defaultdict(list)
 for r in DB['rows']:
  G[r['file'],r['stream']].append(r)
 C=defaultdict(Counter);rows=[]
 for h,c,i,b,relations,_ in streams:
  if (h,i)not in G:continue
  relations1={a:(f,e)for a,f,e,_ in relations}
  for r in G[h,i]:
   f,z=relations1[r['relation']]
   end,expr=string(b,f)
   assert end==z
   _,a,e=r['footer'];z0,side0=string(b,a)
   assert e==z0
   side=expr[LHS.match(expr).end()-1:]
   assert TOKEN.findall(side)==TOKEN.findall(side0)
   F=coords(side);P=coords(side0)
   k=len(P)-1-r['suffixTokens']
   Y=[(k,r['text'],r['end'],'reference')]
   Y += [(j,t,z0,kind)for j,_,t,z0,kind in r['followingTokens']]
   for j,t,x,kind in Y:
    v=string(b,t)[1]
    w,k0,k1,flag=struct.unpack_from('<4I',b,x)
    labels=defaultdict(list)
    for n,(u,z) in enumerate(F[j]):
     if (k0,k1)==(u,z):labels['source'].append(n)
    for n,(u,z) in enumerate(P[j]):
     if (k0,k1)==(u,z):labels['copy'].append(n)
    R=C[kind,flag];R['read']+=1
    R['validWidth']+=k1-k0==units(v)
    R['sourcePositions']+=bool(labels['source'])
    R['copyPositions']+=bool(labels['copy'])
    R['eitherPositions']+=bool(labels['source'] or labels['copy'])
    R['neitherPositions']+=not (labels['source']or labels['copy'])
    if not (labels['source']or labels['copy']):
     off=tuple(x0-y0 for x0,y0 in zip((k0,k1),P[j][0]))
     R['copyOffset',off]+=1
    if labels['copy']:
     R['copyShift']+=sum(struct.unpack_from('<II',b,x+k+4) in P[j]for k in(-4,-2,2,4))
    rows.append(dict(file=h[:8],stream=i,code=c,relation=r['relation'],kind=kind,token=j,flags=flag,
                     spanAt=x+4,width=k1-k0,units=units(v),formats=labels))
 for k,c in sorted(C.items()):print(k,c)
 out.write_text(json.dumps(sorted(rows,key=lambda r:(r['file'],r['stream'],r['relation'],r['token'])),
                           sort_keys=True,separators=(',',':'))+'\n')
mode=sys.argv[1]
T=json.load(open(sys.argv[2]));out=Path(sys.argv[3])
if mode=='original':run(original(*map(Path,sys.argv[4:6])),T,out)
else:
 with open(sys.argv[4])as f:run(net(f),T,out)
