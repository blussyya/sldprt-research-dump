"""Read the counted reference lists in code-4700 and code-5000 features."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys,re
S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,192,203,567,570,1220)]
from arrays import arrays,inputs
from virtual import recover
from feature_nodes import body,candidates,features_tag,xml
from check_legacy_release_prefixes import history_versions
from standalone_topology_prefixes import prefix
from downstream_unique_ids import tags,DECL

def H(b,p):return struct.unpack_from('<H',b,p)[0]
def U(b,p):return struct.unpack_from('<I',b,p)[0]
def tag(b,p):return 0x8000<=H(b,p)<65535
BAD=(AssertionError,ValueError,IndexError,UnicodeError,struct.error,KeyError)

def lists(b,a,stop):
 if a+16>stop or any(b[a:a+6]):return None
 p=a+6
 R=[]
 for _ in range(2):
  n=U(b,p); p+=4
  if n>16 or p+4*n+6>stop:return None
  q=[struct.unpack_from('<HH',b,p+4*i)for i in range(n)]
  if any(x<1 or x>4 or not 0<y<0x7fff for x,y in q):return None
  p+=4*n
  R.append(q)
 if H(b,p)!=0:return None
 return p+2,R

def framing(b,p,z,code,V):
 if (p+65>z or b[p:p+4]!=b'\x01\0\0\0' or
   U(b,p+8) not in (0,3) or U(b,p+12)!=1 or H(b,p+16) not in (1,2)):return None
 if not(tag(b,p+18)and tag(b,p+20))or H(b,p+22)!=2 or any(b[p+24:p+29])or any(b[p+37:p+65]):return None
 tails={0:65,10000:65,11000:89,12000:97,13000:101,14000:101,15000:101,16000:101,
        17000:105,18000:105,19000:105,20000:105}
 w=tails.get(code,65)
 q=p+w; r=0
 if code>=11000:
  if q>z or b[p+65:p+81]!=b'\xff'*16:return None
  e=q-4 if code>=17000 else q
  if any(b[p+81:e]):return None
  if e<q:
   r=U(b,e)
   if r not in V:return None
 if q+40>z or not prefix(b,q+2):return None
 return q,r

FOLDERS=(b'moFavoriteFolder_c', b'moCommentsFolder_c', b'moSensorFolder_c', b'moDocsFolder_c')

def old_feature_tag(b):
 a=2 if b[2:4]==b'\xff\xff' else 6
 t,s,n=struct.unpack_from('<HHH',b,a)
 z=a+6+n
 if (t,s)!=(65535,1) or z+5>len(b) or b[a+6:z] not in FOLDERS or not tag(b,z):
  return None
 if b[z+2:z+5]!=b'\xff\xfe\xff':
  return None
 return H(b,z),b[a+6:z].decode('ascii')

def main(root,maps,out):
 C=Counter();B=defaultdict(Counter);O=[];seen=set()
 for f in inputs(root,maps):
  h,c=f['sha'],f['version']
  if c not in (4700,5000) or h in seen:continue
  seen.add(h);C['files']+=1
  S={s['type']:s for s in f['streams']}
  V=history_versions(S['History']['data'])
  K={(int(x.get('id')),x.get('Name')):x for x in xml(S.get('KeyWords')or S.get('KeyWords__ZLB'))if x.get('id')and x.get('Name')}
  doc={s['name'].replace('-DownstreamIdData','-ResolvedFeatures'):s for s in f['streams']if s['type']=='Config-N-DownstreamIdData'}
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   b=s['data']; cs=B[c]
   try:
    f=old_feature_tag(b)
    if f is None:
     C['unsupportedFirstFolder']+=1
     continue
    C['firstFolder:'+f[1]]+=1
    N=[(a,z,i,n)for a,z,i,n in candidates(b,f[0])if(i,n)in K]
   except BAD:
    C['unreadableIndex']+=1
    continue
   targets=[]
   for j,(start,z,owner,name)in enumerate(N):
    u=N[j+1][0]if j+1<len(N)else len(b)
    try:g,_=body(b,z,u,c)
    except BAD:continue
    if not g and c>=10000:continue
    starts=(g[3]+4,) if g else ()
    for a in starts:
     if (L:=lists(b,a,u)) is not None:
      C['listStarts']+=1
      if (y:=framing(b,L[0],u,c,V)) is not None:
       targets.append((a,z,owner,K[owner,name].tag,L,y,u))
   if not targets:continue
   child={j:[]for _,_,j,_ in N}
   for _,p,j,n in N:
    x=K[j,n]
    item=x.get('DissectableChildren')
    if item and item.isdecimal() and any(i==int(item) and el.tag=='Sketch' for (i,_),el in K.items()):
     child[j].append(int(item))
   vs=set(j for _,_,j,_ in N)
   D=doc.get(s['name']); other=set()
   if D:
    d=D['data'];p=d.find(DECL)
    try:R=tags(d,p)if p>=0 else None
    except BAD:R=None
    if R is not None:other={q for t,rs,_ in R[1]for x,y0,q0 in rs for q in (x,y0,q0)if q}
   try:
    X=list(arrays(b,c));Xm,_=recover(b,c,X);X.extend(q[0]for q in Xm)
   except BAD:X=[]
   for a,z,j,sty,(p,R),(q,r),u in targets:
    seq=[v for A in R for _,v in A]
    childRanges=[(a0,N[m+1][0]if m+1<len(N)else len(b)) for m,(a0,_,j0,_) in enumerate(N)if j0 in child[j]]
    sourceArrays=[A for A in X if any(u0<A[0]<A[1]<u1 for u0,u1 in childRanges)]
    q0={x for A in sourceArrays for E in (A[3],A[4]) for e in E for x in struct.unpack_from('<II',b,e[1])} if len(sourceArrays)==1 else set()
    cs['rows']+=1;cs[f'mode{len(R[0])},{len(R[1])}']+=1;cs[f'type:{sty}']+=1
    C['framed']+=1;C[f'listCounts:{len(R[0])},{len(R[1])}']+=1
    C['savedEarlierRelease']+=0<r<c
    C['entries']+=len(seq)
    C['ownFeature']+=seq.count(j)
    C['indexedFeature']+=sum(v in vs for v in seq)
    C['childFeature']+=sum(v in child[j]for v in seq)
    C['withSketchIdScope']+=len(seq)*bool(q0)
    C['inChildSketchNumberSet']+=sum(v in q0 for v in seq)
    C['withDownstreamIds']+=len(seq)*bool(other)
    C['inAnyDownstreamKey']+=sum(v in other for v in seq)
    shifts=sum(framing(b,p+k,u,c,V)is not None for k in (-4,-2,2,4))
    C['shiftedTails']+=shifts
    wrong=0
    for v in (-4,-2,2,4):
     shiftedList=lists(b,a+v,u)
     if shiftedList and framing(b,shiftedList[0],u,c,V) is not None:wrong+=1
    C['shiftedStarts']+=wrong
    v0,v1,v2=[U(b,p+x)for x in (4,29,33)]
    C['lastTwoWordsIdentical']+=v1==v2
    C['firstWordOneMoreThanBoth']+=v0==v1+1==v2+1
    C['writersChildPresent']+=bool(child[j])
    if ((0x1,0x1)==tuple(len(x) for x in R)):
     m0,m1=seq
     C['listTokensEqual']+=m0==m1
     C['listTokensAdjacent']+=abs(m0-m1)==1
    O.append(dict(file=h,stream=s['id'],code=c,owner=j,kind=sty,at=a,body=p,end=q,release=r,lists=R,
                  preceding=z,resolvedFeatures=[v for v in seq if v in vs],childMatch=sum(v in child[j]for v in seq),
                  nativeKeys=sum(v in other for v in seq),bodyWords=[U(b,p+x)for x in (4,29,33)],shifted=shifts,shiftedStart=wrong))
 out.write_text(json.dumps(dict(counts=C,byCode=B,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['at']))),
                           separators=(',',':'),sort_keys=True)+'\n')
 print(C,B)

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
