"""Follow checked topology prefixes through their direct naming rows."""
from collections import Counter,defaultdict
from pathlib import Path

# Keep saved seconds private; the report records only agreement and offsets.
import json,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,203,266,268,562,567)]
from arrays import inputs
from feature_nodes import xml
from standalone_topology_prefixes import PAIR,prefix
from topology_naming_rows import naming,indexed_seconds

def run(b,p):
 if not prefix(b,p):return ()
 a=p+38;R=[]
 while (v:=naming(b,a))is not None:
  tag,slot,f,t=v
  if not 700_000_000<=t<=2_000_000_000:break
  R.append((a,tag,slot,f,t))
  a+=20
 return R
def package(b):
 A={m.start()-20:r for m in PAIR.finditer(b)if(r:=run(b,m.start()-20))}
 M=defaultdict(list);records=defaultdict(list)
 for p,r in A.items():
  for a,tag,slot,f,t in r:
   M[(tag,slot,f,t)].append(p)
   records[a].append(p)
 return A,M,records
def main(root,maps,gaps,out):
 selected=defaultdict(list)
 if str(gaps)!='-':
  for h,c,i,k,a,z,x,y,_ in json.load(open(gaps))['rows']:
   if k=='Config-N-ResolvedFeatures'and x=='topologyReference.namingSavedSecond'and y=='directNameCopyFrame.precedingWordsUnknown'and (z-a)%20==0:
    selected[h,i].append((a,z))
 C=Counter();rows=[];by=defaultdict(Counter)
 for f in inputs(root,maps):
  h,c=f['sha'],f['version']
  if str(gaps)!='-'and not any(d==h for d,i in selected):continue
  ss={s['type']:s for s in f['streams']}
  K={(int(q.get('id')),q.get('Name'))for q in xml(ss.get('KeyWords')or ss.get('KeyWords__ZLB'))if q.get('id')and q.get('Name')}
  ids={j for j,_ in K}
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   i,b=s['id'],s['data']
   Q=selected.pop((h,i),[])if str(gaps)!='-'else None
   if Q==[]:continue
   A,M,X=package(b)
   if not A:continue
   try:times=indexed_seconds(b,c,K)
   except (ValueError,struct.error,UnicodeError,IndexError,AssertionError):times={}
   C['scopes']+=1
   if Q is None:
    Q=[(R[0][0]+16,R[-1][0]+16)for p,R in A.items()if len(R)>1]
   for a,z in Q:
    by[c]['gaps']+=1;C['gaps']+=1
    choices=[p for p in X[a-16]if all(p in X[x+4]for x in range(a,z,20))]
    if len(choices)!=1:
     C['withoutUniqueTopologyAnchor']+=1
     continue
    p,=choices;R=A[p]
    end=R[-1][0]+16
    shifts=0
    for x in range(a,z,20):
     rr=naming(b,x+4)
     tag,slot,key,seconds=rr
     C['sameTagOtherTopology']+=any(q!=p for q in M[(tag,slot,key,seconds)])
     C['keywordSource']+=key in ids
     C['exactFeatureTime']+=seconds in times.get(key,())
     C['sameRunRepeatedIdentity']+=sum((i,t)==(key,seconds)for _,_,_,i,t in R)>1
     C['sameRunRepeatedFullReference']+=sum((u,v,i,t)==(tag,slot,key,seconds)for _,u,v,i,t in R)>1
     C['timedRows']+=1
     C['indexedLeaf']+=struct.unpack_from('<I',b,x)[0] in ids
     for d in (-4,-2,2,4):
      q=naming(b,x+4+d)
      shifts+=q is not None and q[2:] == (key,seconds)
     r=dict(file=h,stream=i,code=c,at=x,tagAt=x+4,end=x+20,anchor=p,anchorEnd=end,
            feature=key,witnessOutsideRun=any(v!=p for v in M[tag,slot,key,seconds]),
            exactFeatureTime=seconds in times.get(key,()),indexedFeature=key in ids,
            inSameRunDuplicate=sum((i,t)==(key,seconds)for _,_,_,i,t in R)>1)
     if str(gaps)!='-':rows.append(r)
    C['shiftedIdentity']+=shifts
    C['allRowsThroughUniqueTopology']+=(z<=end)
    by[c]['items']+=(z-a)//20
 assert not selected
 out.write_text(json.dumps(dict(counts=C,byCode=by,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['at']))),sort_keys=True,separators=(',',':'))+'\n')
 print(C)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
