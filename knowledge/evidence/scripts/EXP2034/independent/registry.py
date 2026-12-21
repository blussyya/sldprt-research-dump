from collections import Counter,defaultdict
from struct import unpack_from
import base64,json,re,sys
p=sys.argv[1]
s=defaultdict(list)
for h,i,c,cfg,a,z,d in json.load(open(p))['rows']:s[h,i].append(a)
C=Counter(); rows=[]
for line in sys.stdin:
 h,c,ss=json.loads(line)
 for i,_,v in ss:
  b=base64.b64decode(v);start=unpack_from('<I',b)[0]
  for a in s.pop((h,i),[]):
   cls,ctx,fr,doc=unpack_from('<4H',b,a)
   hits=Counter()
   for name in (b'moEndFaceSurfIdRep_c',b'moFromSktEntSurfIdRep_c',b'moFR_c'):
    lead=b'\xff\xff\x01\x00'+bytes([len(name),0])+name
    hits[name.decode()]=b[:a].count(lead)
   C['preloadedClassWordByRange']+=0<(cls&32767)<start
   C['preloadedFRWordByRange']+=0<(fr&32767)<start
   C['preloadedDocumentWordByRange']+=0<doc<start
   rows.append([h,i,c,a,start,cls,fr,doc,hits])
assert not s
print(json.dumps(dict(counts=C,rows=sorted(rows)),separators=(',',':'),sort_keys=True))
