"""EXP-908. Read the guarded combine result and paired source rows."""
from pathlib import Path
import json
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}')for i in (183,192,195)]
from parameters import candidates,features_tag,inputs

CLASS=b'moCombineBodies_c'
LITERAL=struct.pack('<3H',0xffff,1,len(CLASS))+CLASS
TAG_END=bytes(12)+b'\x01\x00'
TRAIL=struct.pack('<I',2)+bytes(3)
records=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data']
  for m in re.finditer(re.escape(LITERAL),b):
   A=m.start();F=m.end()
   C=list(candidates(b,features_tag(b)))
   [(used,Fend,owner,_)]=[q for q in C if q[0]==F]
   N=next((q[0] for q in C if q[0]>F),len(b))
   output=[]
   for q in range(Fend,min(N,Fend+350)-18):
    if b[q-6:q]!=bytes.fromhex('000001000000') or b[q+4:q+18]!=TAG_END:continue
    value,=struct.unpack_from('<I',b,q)
    if 0<value<=100000:
     output.append((q,value))
   candidatesByTag={}
   for i in range(Fend,min(N,Fend+4000)-8):
    if b[i-7:i]!=TRAIL:
     continue
    u,v=struct.unpack_from('<II',b,i)
    x,y=struct.unpack_from('<HH',b,i-11)
    if x<0x8000 or y not in (0x802c,0x802d) or u!=v or u<99 or u>100000:continue
    candidatesByTag.setdefault((x,y),[]).append([i,u])
   (q, result), = output
   shifted=[struct.unpack_from('<I',b,q+off)[0] for off in (-2,2)]
   records.append(dict(file=f['sha'],save=f['version'],stream=s['id'],classAt=A,feature=F,featureEnd=Fend,
    owner=owner,nextFeature=N,resultAt=q,resultAtom=result,shiftedResults=shifted,sourceGroups=[dict(tags=k,sources=v)for k,v in candidatesByTag.items()]))
print(json.dumps(sorted(records,key=lambda r:(r['file'],r['stream'],r['classAt'])),indent=2))
