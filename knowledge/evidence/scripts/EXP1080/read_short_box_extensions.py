"""Read the counted short-box footer and inspect the optional GUID width."""
from collections import Counter,defaultdict
import json,re,struct,sys
from hashlib import sha256
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{k}')for k in (183,203)]
from arrays import inputs
from feature_nodes import string
root,maps,metadata=map(Path,sys.argv[1:4])
local='--local-links' in sys.argv[4:]
Q={(r['file'],r['stream']):r['rows']for r in json.loads(metadata.read_text())}
C=Counter();R=[]
for f in inputs(root,maps):
 h=f['sha']
 for s in f['streams']:
  i,b=s['id'],s['data']
  rows=Q.pop((h,i),[])
  for r in rows:
   a=r['at'];p=a+52;guid=None
   if b[p:p+3]==bytes.fromhex('fffeff'):
    z,raw=string(b,p)
    if not re.fullmatch(r'[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',raw):
     C['otherText']+=1;continue
    guid=raw.lower()
    spacer=struct.unpack_from('<HI',b,z)
    p=z+6
    C['guid']+=1
    C['guidProbeTwoBefore']=C['guidProbeTwoBefore']+bool(b[p-2:p+8]==b[p:p+10])
    C['guidProbeTwoAfter']=C['guidProbeTwoAfter']+bool(b[p+2:p+12]==b[p:p+10])
   else:
    spacer=None
    C['plain']+=1
   w=struct.unpack_from('<HHIHHI',b,p)
   C['shortOwnerAfterOptional']+=0<w[0]<0x7fff
   C['flagAfterOptional']+=w[1] in (0,1)
   C['oneAfterOptional']+=w[2]==1
   R.append(dict(file=h,stream=i,code=f['version'],box=a,ownerAt=p,words=w,guid=guid if local else None,token=sha256(guid.encode()).hexdigest() if guid else None,
                 spacer=spacer,feature=r['n'],tag=r['shortTag']))
assert not Q
print(json.dumps(dict(counts=C,rows=R),indent=1))
