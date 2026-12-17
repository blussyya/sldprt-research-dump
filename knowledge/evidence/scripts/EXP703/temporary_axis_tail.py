"""Test whether the tail word reaches the independently bounded CString."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191)]
from arrays import inputs
from manager import string
W=defaultdict(list);C=Counter();Q=defaultdict(Counter);out=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0][:8],r[1]].append(r)
M=re.compile(rb'(?:\xc7\xcf\xff\xff){2,3}')
END=bytes.fromhex('fffeff')
BAD=(AssertionError,IndexError,UnicodeError,ValueError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  i,b=s['id'],s['data']
  for r in W[d,i]:
   at,refEnd=r[4],r[9]
   names=[]
   for sig in re.compile(re.escape(END)).finditer(b,at,refEnd):
    try:z,name=string(b,sig.start())
    except BAD:continue
    if z==refEnd:names.append([sig.start(),len(name)])
   if len(names)!=1:continue
   name,lenName=names[0]
   C['uniqueTerminalCString']+=1
   marks=[]
   for h in M.finditer(b,at,name):
    end=h.end()
    if end+8<=name:
     zero,code=struct.unpack_from('<II',b,end)
     if zero==0 and (3300<=code<=22000 or code==0):
      marks.append((h.start(),end,code))
   if len(marks)!=1:continue
   source,end,code=marks[0]
   C['knownVersionMarker']+=1
   q=source-24
   u,v,n=struct.unpack_from('<III',b,q)
   C['guardOneZero']+=u==1 and v==0
   C['guardOneZeroAndLength']+=u==1 and v==0 and name==q+23+n
   C['elseLengthStillFits']+=name==q+23+n
   C['shiftedControl']+=sum(name==q+23+k+struct.unpack_from('<I',b,q+8+k)[0] for k in (-2,2))
   Q['values'][u,v,name-q-n]+=1
   Q['localStoredRelease'][c,code]+=1
   if name==q+23+n:
    Q['geometryGap'][c,n]+=1
   out.append([d,i,c,at,q,source,end,code,name,refEnd,lenName,n,u,v])
print(json.dumps(dict(counts=C,forms={k:[[*a,b] for a,b in v.most_common(30)] for k,v in Q.items()},rows=sorted(out)),indent=2))
