"""EXP-424. Check the extended point payload in complete older sketch lists."""
import collections,gzip,hashlib,json,math,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,188,192,406)]
from arrays import inputs,arrays,candidates,MARK,CLASS,u16,u32
from virtual import recover
from flags import gather
from references import archive
from broader_sketch_arrays import broad as first_broad
from virtual import line_distance
WIDE=re.compile(rb'\xff\xff\xff\xff(?:\xff\xff\xff\xff|\x04\x00\xff\xff)\x00\x00\x80\xbf')
ONE=bytes.fromhex('000000000000f03f')
def alternate(b,m,c):
 p=m-10; d=p+74
 if c<11000 or b[p+58:p+66]!=ONE or b[p+66:p+74]!=bytes(8) or u16(b,p+45)!=0:return None
 if u16(b,d)>=50 or u32(b,p+92)!=11 or b[p+96:p+102]!=bytes(6) or b[p+138:p+142]!=bytes(4):return None
 v=struct.unpack_from('<2d',b,d+2)+struct.unpack_from('<4d',b,p+106)
 if not all(math.isfinite(x) and abs(x)<1000 for x in v):return None
 return ['x',p,p+142,d,p+47,[]]
def broad(b,c):
 marks=[m.start()-5 for m in re.finditer(WIDE,b) if b[m.start()+26:m.start()+30]==MARK[-4:]]
 opts=collections.defaultdict(list)
 for m,z in zip(marks,marks[1:]+[len(b)-148]):
  for r in candidates(b,m,z,c):opts[r[1]].append(r)
  if (x:=alternate(b,m,c)) is not None and not opts.get(x[1]):opts[x[1]].append(x)
 last=0
 for p in sorted(opts):
  a=p-4
  if a<last or not (b[a-len(CLASS):a]==CLASS or u16(b,a-2)>=0x8000):continue
  n=u16(b,a)
  if not 0<n<=len(opts) or u16(b,a+2):continue
  points=[]
  q=p
  for _ in range(n):
   rs=[r for r in opts.get(q, []) if r[0] in ('p','x') and u16(b,r[3])<50]
   if len(rs)!=1:break
   r,=rs;q=r[2];points.append(r)
  if len(points)!=n:continue
  loops=[]
  try:
   for add in (0,20):
    n=u16(b,q);q+=6;rows=[]
    for _ in range(n):
     rs=[r for r in opts.get(q, []) if r[0]=='s']
     if len(rs)!=1:raise ValueError
     r,=rs
     at=r[2]
     if add and b[at+2:at+18]!=bytes.fromhex('feffffff')*4:raise ValueError
     rows.append(r)
     q=at+add
    loops.append(rows)
    if add==0 and b[q:q+6]==bytes(6):q+=6
    elif add==0:raise ValueError
  except (ValueError,struct.error,IndexError):continue
  if q+30>len(b):continue
  last=q
  yield a,q,points,loops

def report(root,maps,out):
    counts=collections.defaultdict(collections.Counter)
    spans=[]
    for f in inputs(root,maps):
        d=f['sha']; c=f['version']
        for stream in f['streams']:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            i=stream['id']
            data=stream['data']
            base=list(arrays(data,c))
            virt,_=recover(data,c,base)
            old={(a,z) for a,z,*_ in base}
            old.update((row[0],row[1]) for row,*_ in virt)
            old.update((a,z) for a,z,*_ in first_broad(data,c))
            planned=list(broad(data,c))
            now={(a,z) for a,z,*_ in planned}
            counter=counts[c]
            counter['oldOmitted']+=len(old-now)
            for a,z,pts,(lines,arcs) in planned:
                if (a,z) in old or not any(r[0]=='x' for r in pts):
                    continue
                xy=[struct.unpack_from('<2d',data,r[3]+2) for r in pts]
                if not all(math.isfinite(x) and math.isfinite(y) for x,y in xy):
                    counter['nonfinitePoint']+=1
                    continue
                rel=[]
                for arity,group in ((0,lines),(1,arcs)):
                    for r in group:
                        x,y=struct.unpack_from('<2H',data,r[3])
                        o=u16(data,r[2]) if arity else None
                        rel.append((arity,x,y,o))
                if any(max(x,y,o or 0)>=len(pts) for _,x,y,o in rel):
                    counter['outOfRangeEndpoints']+=1
                    continue
                counter['lists']+=1
                counter['points']+=len(pts)
                counter['lines']+=len(lines)
                counter['arcs']+=len(arcs)
                counter['bytes']+=z-a
                for arity,x,y,o in rel:
                    if arity and x!=y:
                        counter['testedArcRadii']+=1
                        equal=abs(math.dist(xy[x],xy[o])-math.dist(xy[y],xy[o]))<=1e-9
                        counter['equalArcRadii1nm']+=equal
                        for j in (-1,1):
                            if 0<=o+j<len(pts):
                                counter['shiftedCentreTested']+=1
                                counter['shiftedCentreEqual1nm']+=abs(math.dist(xy[x],xy[o+j])-math.dist(xy[y],xy[o+j]))<=1e-9
                for r in arcs:
                    x,y=struct.unpack_from('<2H',data,r[3])
                    o=u16(data,r[2])
                    flag='set' if u32(data,r[4])&1 else 'clear'
                    if x!=y:
                        counter[flag+'ArcRadiiTested']+=1
                        counter[flag+'ArcRadiiEqual1nm']+=abs(math.dist(xy[x],xy[o])-math.dist(xy[y],xy[o]))<=1e-9
                try:
                    later=gather(data,z,c,lines,arcs)
                except (AssertionError,ValueError,IndexError,struct.error):
                    counter['laterListNotLocated']+=1
                else:
                    counter['laterListLocated']+=len(later)-len(lines)-len(arcs)
                geometry=[]
                for j,r in enumerate(pts):
                    if r[0]!='x':continue
                    x=r[1]
                    extras=struct.unpack_from('<4d',data,x+106)
                    anchors=(extras[:2],extras[2:])
                    links=[[k for k,q in enumerate(xy) if k!=j and math.dist(anchor,q)<=1e-9]
                           for anchor in anchors]
                    tests=[]
                    for anchor in anchors:
                        support=[]
                        for left,right,segment in [(u16(data,l[3]),u16(data,l[3]+2),l) for l in lines]:
                            A,B=xy[left],xy[right]
                            if math.dist(A,B)<=1e-9:continue
                            if max(line_distance(A,B,anchor),line_distance(A,B,xy[j]))>1e-9:continue
                            support.append((left,right))
                        tests.append(support)
                    vectors=[(q[0]-xy[j][0],q[1]-xy[j][1]) for q in anchors]
                    denom=math.hypot(*vectors[0])*math.hypot(*vectors[1])
                    sin=abs(vectors[0][0]*vectors[1][1]-vectors[0][1]*vectors[1][0])/denom if denom>1e-18 else 0
                    counter['extraPointBothAnchors']+=all(links)
                    counter['extraPointSharpGeometry']+=all(links) and all(tests) and sin>1e-8
                    counter['extraPointEqualDistances']+=abs(math.hypot(*vectors[0])-math.hypot(*vectors[1]))<=1e-9
                    counter['extraPointType.'+str(u16(data,r[3]))]+=1
                for kind,group in (('point',pts),('line',lines),('arc',arcs)):
                    for token,start,end,at,tail,handles in group:
                        marked=data[start+(19 if kind=='point' else 17):start+(23 if kind=='point' else 21)]==bytes.fromhex('0400ffff')
                        counter['alternateMarker'+kind.capitalize()]+=marked
                        counter['alternatePointPayload']+=token=='x'
                        key=start+(45 if kind=='point' else 43)
                        ext=None
                        if u16(data,key):
                            counter['externalObjects']+=1
                            try:
                                tags,_,suffix,_,_=archive(data,key,tail)
                            except (AssertionError,IndexError,ValueError,struct.error):
                                counter['externalNameNotBounded']+=1
                            else:
                                counter['externalNameBounded']+=1
                                ext=[key,tail,suffix,tags]
                        geometry.append([kind,token,start,end,at,tail,handles,marked,ext])
                spans.append([d,i,c,a,z,len(pts),len(lines),len(arcs),geometry])
    raw=json.dumps(sorted(spans),separators=(',',':')).encode()
    out.write_bytes(gzip.compress(raw,mtime=0))
    totals=collections.Counter()
    for c in counts.values():
        totals.update(c)
    print(json.dumps(dict(byCode={v:c for v,c in counts.items() if any(c.values())}, totals=totals,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    report(*map(Path,sys.argv[1:]))
