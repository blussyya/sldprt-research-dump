"""EXP-450. Validate the code-3800 no-tail header form."""
from pathlib import Path
import sys,json,collections as C,struct
p=Path(__file__).resolve().parent.parent/'EXP191'
sys.path.insert(0,str(p))
from manager import inputs,headers,manager,features,PARTITION
root,maps=map(Path,sys.argv[1:3])
byCode=C.defaultdict(C.Counter)
cases=[]
for f in inputs(root,maps):
 h,c=f['sha'],f['version']
 t={s['type']:s for s in f['streams']}
 available=sorted(int(m[1]) for s in f['streams'] if (m:=PARTITION.fullmatch(s['name'])))
 n=byCode[c]
 n['cases']+=1
 if len(available)>1:n['multi']+=1
 try:
  H=t.get('CMgrHdr2')
  if not H:
   n['noHdr']+=1
   continue
  width_code=3400 if c==3800 else c
  old,boundary=headers(H['data'],width_code)
  if c==3800:
   n['zeroTail']+=boundary==len(H['data'])
   n['singleRow']+=len(old)==1
   for shift in (2,4,8):
    n[f'fitsAfter{shift}ExtraBytes']+=boundary+shift==len(H['data'])
   try:
    headers(H['data'],3800)
    n['originalReaderAccepted']+=1
   except (AssertionError,struct.error,IndexError,UnicodeError):
    n['originalReaderRejected']+=1
  a=[(r[4],r[6]) for r in old if r[3]==1]
  if len(a)!=1:
   n['noUniqueFlag']+=1
   continue
  n['flagUnique']+=1
  cid,name=a[0]
  n['flagBelowFirstPartition']+=bool(available and cid<available[0])
  n['flagNamesPresentPartition']+=cid in available
  n['minDiff']+=bool(available and cid!=available[0])
  if len(available)>1 and cid not in available:
   cases.append([c,h,available,cid,'missing-active-partition'])
  M=t.get('CMgr')
  if M:
   n['managerPresent']+=1
   r=manager(M['data'])[0]
   n['managerMatches']+=(r[3],r[4])==(cid,name)
  X=t.get('Features__ZLB') or t.get('Features')
  if X:
   n['xmlPresent']+=1
   x=features(X)[0]
   selected=[k for k,v in x.items() if v.get('swMostRecentConfiguration')=='YES']
   n['xmlMatches']+=selected==[cid]
 except (AssertionError,IndexError,struct.error,UnicodeError,ValueError,KeyError) as e:
  import traceback
  n['readerRefusal']+=1
  cases.append([c,h,available,type(e).__name__,traceback.extract_tb(e.__traceback__)[-1].lineno])
print(json.dumps(dict(totals=sum(byCode.values(),C.Counter()),byCode=byCode,exceptions=cases),sort_keys=True,indent=2))
