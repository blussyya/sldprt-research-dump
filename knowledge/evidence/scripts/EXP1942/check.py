from pathlib import Path
import json,sys,base64,struct
sys.path.insert(0,str(Path(sys.argv[1])/'EXP191'))
from manager import headers,manager
X=json.load(sys.stdin)
out={}
for h,row in X.items():
 q={k:base64.b64decode(row[k]) if row[k] else None for k in ('cmgr','header')}
 hr=mm=None
 failures=[]
 try:
  x=q['header'];c=row['code'];mandatory=3400 if c==3800 else c
  hr,stop=headers(x,mandatory)
  if c==3800:
   assert len(hr)==1 and hr[0][1]==hr[0][2]==stop==len(x)
  assert len({r[4] for r in hr})==len(hr)
 except (AssertionError,ValueError,UnicodeError,IndexError,TypeError,struct.error,AttributeError):
  hr=None
  failures.append('header')
 try:
  x=q['cmgr'];mm=manager(x)
  assert len(mm)==len({r[3] for r in mm})
 except (AssertionError,ValueError,UnicodeError,IndexError,TypeError,struct.error,AttributeError):
  mm=None
  failures.append('manager')
 yes=hr is not None and mm is not None and {(r[4],r[6]) for r in hr}=={(r[3],r[4]) for r in mm}
 if hr and mm and not yes:failures.append('different named rosters')
 out[h]={'header':[{'flag':r[3],'id':r[4],'stamp':r[5]} for r in hr] if hr else None,
         'managerIds':[r[3] for r in mm] if mm else None,'headerAndManagerNamesAgree':yes,'check':failures}
print(json.dumps(out,separators=(',',':')))
