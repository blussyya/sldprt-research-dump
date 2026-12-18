"""EXP-864. Test the relative order of compact references in original and independent parts."""
from pathlib import Path
import collections,json,re,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (837,790)]
from read_versioned_split_selections import inputs,candidates,features_tag
SENT=bytes.fromhex('7dc39425ad49b254')*2
EDGE=bytes.fromhex('01000000000000000400000000020000')
raw=json.load(open(sys.argv[3]))
native=json.load(open(sys.argv[4]))
C={(d,i):[(z,ex,st,p,r) for z,ex,st,p,r in g if ex>1 and ex==st] for d,v,i,g in raw['lists']}
B={(d,i,r[0]):r for d,v,i,rows in native['result'] for r in rows if r[5]}
seen=collections.Counter();story=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha']
 for s in f['streams']:
  k=d,s['id']
  if k not in C:continue
  b=s['data']
  try:W=list(candidates(b,features_tag(b)))
  except (AssertionError,struct.error,UnicodeError): W=[]
  allKnown={x[2] for x in W}
  for n,count,cc,owners,record in C[k]:
   if (*k,n) not in B:continue
   first=owners[0][0]
   root=owners[0][2]
   l=[w.start()+first for w in re.finditer(re.escape(SENT),b[first:n])]
   H=[]
   for q in l:
    tag=struct.unpack_from('<H',b,q-22)[0]
    if 0x8000<=tag<0xffff and b[q-20:q-4]==EDGE:
     H.append(q-22)
   if len(H)>count and struct.unpack_from('<H',b,H[-count]-2)[0]==count:
    H=H[-count:]
   if not H or len(H)!=count:
    seen['noMatchingWrapperCount']+=1
    story.append([d,f['version'],s['id'],root,n,count,'count',[len(H),H[:6]]])
    continue
   if struct.unpack_from('<H',b,H[0]-2)[0]!=count:
    seen['wrapperCountNotAdjacent']+=1
   pre=[]
   for a,z in zip(H,H[1:]+[n]):
    refs=[]
    for p in range(a+38,z-20):
     T,Q,C1,D,src,stamp,key=struct.unpack_from('<4H3I',b,p)
     if 0x8000<=T<0xffff and Q==0 and 0x8000<=C1<0xffff and src in allKnown and 0x30000000<stamp<0x70000000 and 0<=key<100000:
      refs.append([p,T,C1,D,src,stamp,key])
    pre.append(refs)
   if any(len(q)!=4 for q in pre):
    seen['notFourFrames']+=1
    story.append([d,f['version'],s['id'],root,n,count,'arity',[len(k) for k in pre]])
    continue
   keys=[x[-1] for x in record]
   expect=[1+2*len(q) for q in pre]
   d0=[keys[i+1]-keys[i] for i in range(count-1)]
   d1=[keys[count-i-2]-keys[count-i-1] for i in range(count-1)]
   mode='reversed' if d1==expect[:-1] else 'direct' if d0==expect[:-1] else 'other'
   seen[mode]+=1
   seen[mode+'Rows']+=count
   story.append([d,f['version'],s['id'],root,n,count,mode,[H,keys,pre]])
print(json.dumps(dict(counts=seen,records=story)))
