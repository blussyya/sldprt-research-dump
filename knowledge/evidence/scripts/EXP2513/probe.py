import base64,json,re,struct,sys
from pathlib import Path
from collections import Counter,defaultdict
S=Path(sys.argv[1]); mode=sys.argv[2]
p=S/'EXP1217/check_font_gap_packets.py'
src=p.read_text();ctx={'re':re,'struct':struct}
exec(compile(src[src.index('REL='):src.index('\ndef main(')],str(p),'exec'),ctx)
fonts,pair=ctx['fonts'],ctx['pair']; sys.path.insert(0,str(S/'EXP211'));from definition import MGR,font_table
W=defaultdict(list)
for h,i,c,a,z,*_ in json.load(open(S/'EXP2099/scope.json'))['rows']:W[h,i].append((a,z))
widths={z-a for vs in W.values() for a,z in vs}; C=Counter(); layouts=Counter(); rows=[]; sys.path.insert(0,str(S/'EXP191')); from manager import string; from hashlib import sha256
for h,c,raw in map(json.loads,sys.stdin):
 T=defaultdict(set)
 for i,n,x in raw:
  if n.lower().endswith('definition'):
   d=base64.b64decode(x); spans=[]
   if d.count(MGR)!=1:continue
   try:font_table(d,d.index(MGR),c,spans)
   except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
   for p,q,t in spans:
    if t in ('fontUseKey','fontStyleKey'): T[d[p:q]].add(t)
 for i,n,x in raw:
  if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
  b=base64.b64decode(x)
  F=list(fonts(b,c));spans={(a,z-12):(p,q) for (p,a,*_), (z,q,*_) in zip(F,F[1:]) if z-12-a in widths and pair(b,z-12,z) is not None}
  scope=W.pop((h,i),[]) if mode=='original' else spans
  for a,z in scope:
   assert (a,z) in spans
   C['windows']+=1
   if z-a==18:
    # Report categorical structure, not values.
    pp=[struct.unpack_from('<Hf',b,a+k) for k in (0,6,12)]
    C['18allPairs']+=all(t<=2 and x==-1 for t,x in pp)
    C['18twoPairs']+=all(t<=2 and x==-1 for t,x in pp[1:])
    C['18firstPair']+=pp[0][0]<=2 and pp[0][1]==-1
    layouts[tuple((t<=2,x==-1,x==0) for t,x in pp)]+=1
   for m in re.finditer(b'\xff\xfe\xff',b[a:z]):
    p=a+m.start()
    if p+4>z:continue
    q=p+4+2*b[p+3]
    if q>z or not b[p+3]:continue
    try:ok=b[p+4:q].decode('utf-16le').isprintable()
    except UnicodeError:ok=False
    if ok:
     C['countedString']+=1
     layout=(z-a,p-a,q-p,z-q)
     if layout in ((136,64,6,66),(120,60,6,54),(132,60,6,66)):
      end,name=string(b,p)
      assert end==q and len(name)==1 and name.isprintable()
      shifts=sum(b[p+j:p+j+3]==b'\xff\xfe\xff' for j in (-4,-2,2,4))
      C['exactCountedLayout']+=1
      C['displacedCountedLayout']+=shifts
      C['sameCfgFontName']+=any(b[p:q]==b[r:r+4+2*b[r+3]] for r,*_ in F)
      if shifts==0:
       rows.append([h,i,c,a,z,p,q,sha256(b).hexdigest()])
      layouts['namedLayout',*layout]+=1
     if b[p:q] in T:
      C['definitionKey']+=1
      layouts[(z-a,p-a,tuple(sorted(T[b[p:q]])))]+=1
   shapes=[]
   for m in re.finditer(b'\xff\xfe\xff',b[a:z]):
    p=a+m.start();q=p+4+2*b[p+3];e=q+(68 if c>=17000 else 64)
    if p+4<=z and b[p+3] and e<=z and b[q+32:q+64]==ctx['TEMPLATE']:
     try:valid=b[p+4:q].decode('utf-16le').isprintable()
     except UnicodeError:valid=False
     if valid:shapes.append(p)
   C['extraFontShape']+=len(shapes)
assert mode!='original' or not W
print(json.dumps(dict(counts=C,layouts=[[list(k),v] for k,v in sorted(layouts.items(),key=lambda x:str(x[0]))],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
