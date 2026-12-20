
import json,sys,base64,struct,collections as C
sys.path.insert(0,'research/knowledge/evidence/scripts/EXP210')
from header_logs import read,string
r=C.defaultdict(C.Counter); ranges=[]
for ln in sys.stdin:
 f=json.loads(ln); s=f.get('stamps')
 if not s or not s[0] or not s[2]:continue
 for i,t in [[-1,f.get('head')],*f['models']]:
  if not t:continue
  b=base64.b64decode(t)
  try:e,*_=read(b,f['code'])
  except (AssertionError,IndexError,ValueError,UnicodeError,KeyError,struct.error):continue
  def w(j):return struct.unpack_from('<I',b,j)[0]
  P=[j for j in range(e,min(len(b)-15,e+500)) if w(j)==s[2] and w(j+12)==s[0]]
  if len(P)!=1:continue
  j=P[0]; key=(f['group'],i==-1); r[key]['total']+=1
  matches=[]; alternate=[]
  for a in range(e,j):
   if b[a:a+3]!=b'\xff\xfe\xff':continue
   try:z,_=string(b,a)
   except (AssertionError,IndexError,ValueError,UnicodeError,struct.error):continue
   if z+7<=j and w(z+3)==s[0]: matches.append([a,z,z+3])
   alternate.extend(d for d in (-4,-2,2,4) if e<=z+3+d and z+7+d<=j and w(z+3+d)==s[0])
  r[key]['unique']+=len(matches)==1
  r[key]['multiple']+=len(matches)>1
  r[key]['shifted']+=len(alternate)
  r[key]['middleNonzero']+=bool(w(j+4) or w(j+8))
  ranges.append([f['h'],f['group'],f['code'],i,e,j,matches,alternate,bool(w(j+4) or w(j+8))])
print(json.dumps({'counts':{str(k):v for k,v in sorted(r.items())},'rows':sorted(ranges)},separators=(',',':')))

