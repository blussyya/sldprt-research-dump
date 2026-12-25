"""Join corroborated archive timestamp fields through exact header equality."""
import argparse,base64,collections,json,lzma,sys
from pathlib import Path
from hashlib import sha256
P=argparse.ArgumentParser()
for k in ('mode','equal','gap','tail','late'):P.add_argument(k)
p=P.parse_args()
paths=(p.equal,p.gap,p.tail,p.late)
if paths==('-','-','-','-'):
 lines=[]
 for l in sys.stdin:
  if l.strip()=='END':break
  lines.append(l.strip())
 raw=[base64.b64decode(x)for x in json.loads(''.join(lines))]
else:raw=[Path(x).read_bytes()for x in paths]
pins={
'original':('2c4e113bb55e5041a5b1485f068389c30bff43ee1e081d19893cba3a796fd2d1','0c94333949e4aa5951891d3f9a8d40850db819950ccd241760a1891a0fca5f3d','4c8b549dc411e874dcd5cb168a54bf83a2ff2e102a0905fa7505511c1116c2a1','320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa'),
'net':('72ab732184b8849806b2af446d3baa44e21b25913d3db37c1f84b10752eec51d','51a624e7fe2cd7c86b299eff52e412c6c0a5d0dc6233977ebe2151c7a8e193f4','920a09795c7117d6e426ab4e550980fc07edfb47101eccb0fdd75ef77f3104e6','eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19')}[p.mode]
assert tuple(sha256(x).hexdigest()for x in raw)==pins
E,G,T,L=[json.loads(lzma.decompress(x))for x in raw]
equal={}
for h,c,i,n,hs,rr in E['rows']:
 assert len(rr)==1 and (h,i)not in equal
 equal[h,i]=(c,n,hs,rr[0][0],rr[0][1])
rows=[];C=collections.Counter();sources=collections.Counter()
witness={'log','history','xmlCreated','xmlModified'}
entries=[]
for r in G['rows']:
 if r[-1]:entries.append((r[0],r[1],r[2],r[-2],'headerStampGap.corroboratedUnixSecondsLE32',2528,r[-1]))
for r in T['rows']:
 if r[7]:entries.append((r[0],r[1],r[2],r[6],'headerTail.corroboratedUnixSecondsLE32',2529,r[7]))
for r in L['rows']:
 for a,z,k,v in r[7]:
  if k in('headerStampGap.corroboratedUnixSecondsLE32','headerTail.corroboratedUnixSecondsLE32'):
   assert z==a+4
   entries.append((r[0],r[1],r[2],a,k,2530,v))
assert len({(h,i,a)for h,i,c,a,k,e,v in entries})==len(entries)
for h,i,c,a,k,e,v in entries:
 C['earlierExactTimeWords']+=1
 if not witness.intersection(v):
  C['otherWitnessOnly']+=1
  if(h,i)in equal:C['otherWitnessOnlyEqual']+=1
  continue
 C['ordinaryMetadataWitness']+=1
 if(h,i)not in equal:continue
 c0,n,hs,j,cfg=equal[h,i];assert c0==c and 0<=a<a+4<=n
 C['equalHeaderTimeWords']+=1
 C['equalGapWords' if k.startswith('headerStampGap.')else 'equalTailWords']+=1
 for q in sorted(witness.intersection(v)):sources[q]+=1
 rows.append([h,i,j,c,cfg,n,hs,a,k,e,sorted(witness.intersection(v))])
C['equalFiles']=len({r[0]for r in rows})
print(json.dumps(dict(priorProofSHA256=list(pins),counts=C,sources=sources,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
