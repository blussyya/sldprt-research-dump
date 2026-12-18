"""EXP-955. Match archive copy indices to earlier native name rows."""
import json,pathlib, re,struct,sys
from collections import Counter,defaultdict
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'EXP170'))
from names import inputs
root,maps,report=map(P,sys.argv[1:])
rows=json.loads(report.read_text());Q=defaultdict(list)
for t in rows:Q[t['file']].append(t)
B={'c613782b':(4741,40,b'moInkMarkupFolder_c'),'24f3c433':(2097,40,b'moDisplayDim_c'),
   '644e08bf':(10074,40,b'moCompLoop_c'),'eedc81b3':(10074,40,b'moCompLoop_c'),
   '9b09ab03':(1035,36,b'moDisplayDim_c'),'17a4ad8b':(1277,36,b'moDisplayDim_c')}
out=[]
seen=set()
for f in inputs(root,maps):
 h=f['sha']
 if h in seen or h[:8] not in B or h not in Q:continue
 seen.add(h)
 for t in Q[h]:
  end,at,marker=B[h[:8]]
  x=f['streams'][t['stream']]['data'];q=t['position'];b=x[q:q+end]
  endtag=struct.pack('<HHH',65535,1,len(marker))+marker
  assert x.startswith(endtag,q+end)
  head=struct.pack('<HHII',t['tag'],t['doc'],t['owner'],t['ownerWord'])
  seed=struct.pack('<HHII',t['tag'],t['doc'],t['seed'],t['seedWord'])
  N=next(d for d in t['native']['bySeed'] if d[0]==t['seed'])
  native={tuple(map(int,v.split(','))) for v in N[6]}
  exact={tuple(map(int,v.split(','))) for v in N[8]}
  rr=[]
  ctr=Counter()
  for m in re.finditer(re.escape(head),b):
   a=m.start()
   if a+at+8>len(b) or not b.startswith(seed,a+16):continue
   first,second=struct.unpack_from('<II',b,a+at)
   segment,word=struct.unpack_from('<Ii',b,a+28)
   n=(first,second);same=n in native
   direct=(first,second,segment,word) in exact
   shifted=[]
   for s in (-4,4):
    h0=struct.unpack_from('<II',b,a+at+s)
    shifted.append(h0 in native)
   ctr['pair']+=same;ctr['bothSeedWords']+=direct;ctr['shift-4']+=shifted[0];ctr['shift4']+=shifted[1]
   rr.append(dict(offset=q+a,first=first,second=second,segment=segment,word=word,pair=same,withSeedWords=direct))
  aa=sorted({(v['first'],v['second']) for v in rr})
  if h.startswith('c613782b'):
   assert [v['offset']-q for v in rr]==[2+j*429+i*52 for j in range(11) for i in range(5)]
  out.append(dict(file=h,stream=t['stream'],code=t['code'],position=q,endLimit=q+end,indexAt=at,
            owner=t['owner'],seed=t['seed'],archivePairs=aa,nativePairs=sorted(native),matches=ctr,rows=rr))
print(json.dumps(out,indent=2,sort_keys=True))
