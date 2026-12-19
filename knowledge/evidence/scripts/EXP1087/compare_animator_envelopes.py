"""Check the Animator stream container against the observed strip families."""
from collections import Counter,defaultdict
from hashlib import sha256
import json,re,struct,sys
from pathlib import Path

B=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root=json.loads(Path(sys.argv[1]).read_text())['rows']
plan={}
for r in root:
 if r['extras']==[0,0] and len(r['strips'])==1:
    sig=r['strips'][0]['model'][0]
    mo=sig[1]==1 if r['sameSense']else sig[2]==0
    old=plan.setdefault(r['file'],(mo,r['group'],r['code']))
    assert old==(mo,r['group'],r['code'])
rows=[]
by_bytes=defaultdict(list)
mark=re.compile(rb'\xff\xff(.{4})([A-Za-z_][A-Za-z_0-9]{2,60}_c)',re.S)
for folder in zip(sys.argv[2::2],sys.argv[3::2]):
 for f in inputs(*map(Path,folder)):
    h=f['sha'];data=plan.pop(h,None)
    if not data:continue
    family=[q for q in f['streams']if q['type'].startswith('Animator')]
    X=[]
    for s in family:
        b=s['data']
        tags=[(i.start(),i[2].decode(),struct.unpack_from('<H',i[1])[0])for i in mark.finditer(b)
              if struct.unpack_from('<H',i[1],2)[0]==len(i[2])]
        by_bytes[b].append([h,data[0],data[2],s['type'],s['id']])
        X.append(dict(stream=s['id'],layout=s['type'],size=len(b),tags=tags[:8],prefixSHA256=sha256(b[:64]).hexdigest(),payloadSHA256=sha256(b).hexdigest()))
    flags={}
    for q in f['streams']:
       if q['type'] in ('Header2','CMgr','CnfgObjs','Config-N','Config-N-ModelHeader','KeyWords','KeyWords__ZLB'):
          flags[q['type']]=flags.get(q['type'],0)+1
    rows.append(dict(file=h,mode=data[0],set=data[1],code=data[2],animator=X,other=flags))
mixed=[]
for b, hits in by_bytes.items():
    if len({q[1] for q in hits})>1:
        mixed.append([sha256(b).hexdigest(),len(b),sorted(hits)])
print(json.dumps(dict(missing=sorted(plan),rows=sorted(rows,key=lambda q:q['file']),
                      mixedExactStreams=sorted(mixed)),indent=1))
