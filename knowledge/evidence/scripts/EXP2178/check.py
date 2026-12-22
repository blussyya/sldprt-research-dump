import base64,json,lzma,re,struct,sys
from pathlib import Path
from collections import Counter,defaultdict
s=Path(sys.argv[1]); mode=sys.argv[2]
p=s/'EXP1217/check_font_gap_packets.py'; t=p.read_text(); g=dict(re=re,struct=struct)
exec(compile(t[t.index('REL='):t.index('\ndef main(')],str(p),'exec'),g)
fonts,pair=g['fonts'],g['pair']
D={r['file']:r for r in json.load(lzma.open(s/'EXP1580'/f'drafting-{mode}.json.xz'))['rows']}
E=dict(ANSI=0,ISO=1,DIN=2,JIS=3,BSI=4,GOST=5,GB=6)
W=defaultdict(list)
scope=json.load(open(s/'EXP2099/scope.json'))['rows']
widths={r[4]-r[3]for r in scope}
if mode=='original':
 for h,i,c,a,z,*_ in scope: W[h,i].append((c,a,z))
C=Counter(); rows=[]; seen=set()
for h,c,R in map(json.loads,sys.stdin):
 assert h not in seen;seen.add(h)
 D0=D.get(h)
 e=None
 if D0:
  for i,n,v in R:
   if not n.lower().endswith('definition'):continue
   d=base64.b64decode(v)
   assert i==D0['stream'] and c==D0['code'] and d[D0['at']+6:D0['end']].decode()==D0['standardClass']
   e=E[D0['standardClass'][2:-2]]
 for i,n,v in R:
  if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
  b=base64.b64decode(v); F=fonts(b,c)
  G={(a,z-12) for (_,a,*_), (z,_,*_) in zip(F,F[1:]) if z-a>12 and pair(b,z-12,z) is not None}
  X=W.pop((h,i),[]) if mode=='original' else [(c,a,z)for a,z in G if z-a in widths]
  for cc,a,z in sorted(X):
   assert cc==c and (a,z) in G
   C['all']+=1
   if z-a!=18:continue
   C['width18']+=1
   if b[a+12:z]!=bytes.fromhex('ffff00000000'):continue
   C['trailer']+=1
   if e is None:continue
   C['compared']+=1
   v=int.from_bytes(b[a:a+4],'little'); ok=v==e
   C['match']+=ok; C[f'enum{e}Mismatch']+=not ok
   C['nonzeroCompared']+=bool(e);C['nonzeroMatched']+=bool(e) and ok
   sh=[(k,int.from_bytes(b[a+k:a+k+4],'little')==e,b[a+k]==e) for k in (-4,-2,2,4)]
   C['shiftedWord']+=sum(w for _,w,_ in sh)
   C['nonzeroShiftedWord']+=bool(e)*sum(w for _,w,_ in sh)
   C['nonzeroShiftedByte']+=bool(e)*sum(u for _,_,u in sh)
   rows.append([h,i,c,a,z,e,ok,sh])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows),fixtures=len(seen)),sort_keys=True,separators=(',',':')))
