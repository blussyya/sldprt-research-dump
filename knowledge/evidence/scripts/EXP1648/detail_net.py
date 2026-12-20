"""Check the previously used binary64 matrix guard at bounded font gaps."""
from base64 import b64decode
from collections import Counter
from pathlib import Path
import json,re,struct,sys
S=Path(sys.argv[1])
p=(S/'EXP1217/check_font_gap_packets.py').read_text()
exec(p[p.index('REL='):p.index('def pair')])
tag=bytes.fromhex('fffeff')
counts=Counter();rows=[];files=set();flags=Counter()
for l in sys.stdin:
 h,i,c,offset,data=json.loads(l)
 b=b64decode(data)
 a=fonts(b,c)
 if len(a)<2:continue
 files.add(h)
 counts['streams']+=1
 for l,r in zip(a,a[1:]):
  _,u,*_=l
  v,*_=r
  if u>=v:continue
  counts['boundedGap']+=1
  for m in re.finditer(re.escape(tag),b[u:v]):
   t=u+m.start()
   n=b[t+3]if t+3<v else 0
   x=t+4+2*n
   e=x+(68 if c>=17000 else 64)
   if not 0<n<255 or e>v or b[x+32:x+64]!=TEMPLATE:continue
   try:y=b[t+4:x].decode('utf-16le')
   except UnicodeDecodeError:continue
   if not y.isprintable():continue
   counts['hiddenFullMatrixShape']+=1
   f,v0,v1,v2,sty,dh=struct.unpack_from('<d4Id',b,x)
   tail=struct.unpack_from('<I',b,x+64)[0] if c>=17000 else None
   if not (f==-1 or 1e-7<=f<=1):counts['failsHeight']+=1
   if v0 not in (0,10,12,14,24):counts['failsFirstMode']+=1
   if v1:counts['middle1Nonzero']+=1
   if v2:counts['middle2Nonzero']+=1
   if sty not in (0,2):counts['otherStyleWord']+=1
   if dh not in (0,0.001,0.0015):counts['otherSpacing']+=1
   if c>=17000 and tail!=400:counts['otherSuffix']+=1
   flags[str((c,f,v0,v1,v2,sty,dh,tail))]+=1
   peers=[]
   for n0,n1,*_ in a:
    n2=n0+4+2*b[n0+3]
    if b[n0:n2]==b[t:x]:
     diffs=[j for j in range(e-x) if b[n2+j]!=b[x+j]]
     peers.append([n0+offset,diffs])
   shifted=[k for k in (-4,-2,2,4)if x+32+k>=u and b[x+32+k:x+64+k]==TEMPLATE]
   rows.append([h,i,c,u+offset,v+offset,t+offset,x+offset,e+offset,peers,shifted])
counts['files']=len(files)
print(json.dumps(dict(counts=counts,flags=flags,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
