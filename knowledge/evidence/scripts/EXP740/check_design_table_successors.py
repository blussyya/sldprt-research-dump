from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,203)]
from arrays import inputs
from manager import string
from feature_nodes import candidates,features_tag,xml
F=defaultdict(dict)
for r in json.load(open(sys.argv[3]))['edgeEnds']:
 if r[0]=='checkedConfigurationTableFolder':
  _,d,c,a,node,nid,children,end,nxt=r
  F[d][a,node,nid,end]=children
C=Counter();by=defaultdict(Counter);proof=[];fields=[]
def tag(name):
 return b'\xff\xff\x01\x00'+struct.pack('<H',len(name))+name.encode()
folder=tag('moConfigTableFolder_c'); child=tag('moDesignTableFeature_c'); profile=tag('moProfileFeature_c')
def read_node(b,a,n):
 if not 0x8000<=struct.unpack_from('<H',b,a)[0]<0xffff:return False
 try:
  p,_=string(b,a+2)
  return struct.unpack_from('<I',b,p+8)[0]==n
 except (AssertionError,ValueError,IndexError,struct.error,UnicodeError):
  return False

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if d not in F:continue
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not kw:continue
 indexed={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for row in f['streams']:
  if row['type']!='Config-N-ResolvedFeatures':continue
  b=row['data'];i=row['id']
  try: refs={(a,n):indexed[n,name] for a,_,n,name in candidates(b,features_tag(b)) if (n,name) in indexed}
  except (AssertionError,ValueError,IndexError,struct.error,UnicodeError):continue
  for (a,n,nid,end),children in F[d].items():
   if n!=a+len(folder) or b[a:n]!=folder or not read_node(b,n,nid):continue
   C['checkedFolderLiteralAndNode']+=1
   successor=end+len(profile)
   if b[end:successor]!=profile:continue
   choices=[k for p,k in refs if p==successor and refs[p,k]=='Sketch']
   if len(choices)!=1:continue
   C['nextIndexedNode']+=1
   childInfo=None
   if children:
    if len(children)!=1:continue
    q,z,j=children[0]; v=q+len(child)
    if b[q:v]!=child or not read_node(b,v,j) or z>=end:continue
    C['checkedDesignTableChild']+=1
    by[c]['parentFooterWidth'+str(end-z)]+=1
    childInfo=[q,v,z,j,end-z]
   else:C['folderWithNoDesignTable']+=1
   by[c]['checkedFolder']+=1
   C['wrongSuccessorShift']+=sum((successor+k,choices[0]) in refs for k in (-2,2))
   for lo,node,label in [(a,n,'configurationTableFolder')]+(
       [(childInfo[0],childInfo[1],'designTableFeature')] if childInfo else []):
    end_name,_=string(b,node+2)
    fields.append([d,i,c,[[lo,node,label+'.literalClass'],
                          [node,node+2,label+'.nodeShortTag'],
                          [node+2,end_name,label+'.nodeName'],
                          [end_name+8,end_name+12,label+'.featureId']]])

   proof.append([d,i,c,a,n,nid,childInfo,end,successor,choices[0]])
print(json.dumps(dict(counts=C,by=by,rows=sorted(proof),fields=sorted(fields)),indent=2,sort_keys=True))
