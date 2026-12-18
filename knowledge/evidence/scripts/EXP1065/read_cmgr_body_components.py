"""Bound the body component lists and check their stored configuration owners."""
from bisect import bisect_right
from collections import defaultdict,Counter
from pathlib import Path
import json,lzma,math,re,struct,sys
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,191,330)]
from arrays import inputs
from manager import features,headers,manager
from external_document_spans import declaration
wanted={'47b2b860','c0ef9eb3','ceefa2a9','d0d61cde','2f121983','c613782b','4803f393'}
graphEnds=defaultdict(list)
for r in json.loads(lzma.decompress((B/'EXP582'/'original-ranges.json.xz').read_bytes())):
 if r[0]in wanted:
  graphEnds[r[0],r[1]].append(r[2][-1][1])
ends={(r[0],r[1]):r[2][0][0]for r in json.loads(lzma.decompress((B/'EXP584'/'original-ranges.json.xz').read_bytes()))}
mark=re.compile(b'(?='+b'\xff'*16+b')')
out=[]
for f in inputs(*map(Path,sys.argv[1:])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  i,b=s['id'],s['data']
  gends=graphEnds.get((d,i),())
  if not gends:continue
  options=[]
  for end in gends:
   for kind in ('moCompSurfaceBody_c','moCompSolidBody_c'):
    candidate=b.find(declaration(kind),end,min(end+1024,len(b)))
    if candidate>=0:options.append((candidate,kind))
  if not options:continue
  start,kind=min(options)
  stop=ends[d,i]
  expected=struct.unpack_from('<I',b,start-4)[0]
  assert 0<expected<100 and start<stop
  wanted.remove(d)
  S={s['type']:s for s in f['streams']}
  names=manager(b)
  byId={x[3]:x[4]for x in names}
  H=S.get('CMgrHdr2')
  headerAgreement=bool(H)
  if H:
   assert byId=={q[4]:q[6]for q in headers(H['data'],c)[0]}
  F=S.get('Features',S.get('Features__ZLB'))
  xml={i:r['swName']for i,r in features(F)[0].items()}if F else {}
  xmlAgreement=bool(xml)and xml==byId
  literal=declaration(kind)
  assert b[start:start+len(literal)]==literal
  unit=declaration('moUnitComponent_c')
  at=start+len(literal)
  firstShort=not b.startswith(unit,at)
  p0=at+(2 if firstShort else len(unit))
  opt=[]
  width=83 if c>=18000 else 79
  for m in mark.finditer(b,start+43,stop):
   p=m.start()-43
   if p<p0 or b[p:p+3]!=bytes(3)or b[p+3]not in (0,4):continue
   if p+width+2>stop:continue
   one,two=struct.unpack_from('<II',b,p+7)
   inner,tail=struct.unpack_from('<H',b,p-2)[0],struct.unpack_from('<H',b,p+width)[0]
   outer=struct.unpack_from('<H',b,p-4)[0]
   if p!=p0 and not all(0x8000<=n<0xffff for n in (inner,outer,tail)):continue
   opt.append([p,inner,outer,one,two,tail,b[p+3]])
  head=[x for x in opt if x[0]==p0]
  assert len(head)==1
  compatible=[x for x in opt if x[6]==head[0][6]]
  tags=Counter(tuple(x[k]for k in (1,2,5))for x in compatible if x[0]!=p0)
  stable=tags.most_common(1)[0][0]if tags else None
  rows=head+[x for x in compatible if x[0]!=p0 and tuple(x[k]for k in (1,2,5))==stable]
  byOwner=defaultdict(list)
  locations=[q[0]for q in names]
  for j,r in enumerate(rows):
   k=bisect_right(locations,r[0])-1
   assert k>=0
   byOwner[k].append((j,r))
  groups=[]
  for k,assigned in sorted(byOwner.items()):
   j,first=assigned[0]
   at=(start if j==0 else first[0]-4)-4
   declared=struct.unpack_from('<I',b,at)[0]
   cells=[]
   for index,r in assigned:
    p=r[0]
    controls=[struct.unpack_from('<II',b,p+7+delta)for delta in (-2,2)]
    cells.append(dict(componentAt=p,firstAtom=r[3],secondAtom=r[4],prefixMode=r[6],
                      neighborWords=controls,shortBody=r[2]if index else None,
                      shortComponent=r[1]if index or firstShort else None,
                      faceClass=r[5],componentEnd=p+width))
   groups.append(dict(config=names[k][3],managerNameAt=names[k][0],countAt=at,count=declared,
                      entries=cells,declaredShortfall=declared-len(cells)))
  out.append(dict(file=f['sha'],stream=i,code=c,start=start,creationBoundary=stop,
                  literalBodyClass=kind,headerAgreement=headerAgreement,xmlAgreement=xmlAgreement,
                  groupCount=len(groups),groups=groups))
assert not wanted
print(json.dumps(sorted(out,key=lambda r:r['file']),indent=1))
