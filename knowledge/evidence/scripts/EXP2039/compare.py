from pathlib import Path
from hashlib import sha256
from collections import Counter
from fractions import Fraction as F
from math import isfinite,inf,nextafter
from struct import unpack,pack
import json,lzma,sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=60
S=Path(sys.argv[1]); broad=sys.argv[2]=='broad'
prior=json.load(lzma.open(S/'EXP1977/net-proof.json.xz'))
if not broad:prior=[r for r in prior if r['h'].startswith('16b47c73')]
source=(S/'EXP2028/check.py').read_text()
a=source.index('def words('); z=source.index('\nZ,Q1')
G={'Q':F,'inf':inf,'isfinite':isfinite,'nextafter':nextafter,'struct':__import__('struct'),'cache':__import__('functools').cache,'combinations':__import__('itertools').combinations}
exec(source[a:z],G)
assert G['raw'](pack('>d',-3.14158e13).hex())==-3.14158e13
field,strictfit,roundcell,dot,cross=G['v'],G['in_cells'],G['cell'],G['dot'],G['cross']
ivq=lambda v:iv.mpf(v.numerator)/v.denominator
def guard(w):return G['regular'](w)
def fits(interval,w):
 if not guard(w):return False
 l,u=roundcell(w)
 return l<interval[0]<=interval[1]<u
def magnitude(x):return x if isinstance(x,tuple)else (x,x)
def interval(x):return tuple(F(*to_rational(z))for z in x._mpi_)
def split(blob):return tuple(blob[i:i+16]for i in range(0,len(blob),16))
def exact_vec(x):
 r=split(x)
 return tuple(map(field,r))
def analytic(s,P):
 data=s['dimensions'];ty=s['type']
 if not ty in ('PLANE','CYLINDER'):return {},None
 K,N,X=[exact_vec(data[k][2])for k in ('pvec','normal' if ty=='PLANE' else 'axis','x_axis')]
 Y=cross(N,X)
 D=tuple(q-o for q,o in zip(P,K,strict=True))
 if not (dot(N,N)==1 and dot(N,X)==0 and dot(X,X)==dot(Y,Y)>0):return {},None
 u,v,h=dot(D,X),dot(D,Y),dot(D,N)
 if ty=='PLANE':
    if dot(X,X)!=1:return {},None
    return {'u':{(1,0):(u,u),(-1,0):(-u,-u)},'v':{(1,0):(v,v),(-1,0):(-v,-v)}},(K,X,Y)
 if not u and not v:return {},None
 theta=iv.atan2(ivq(v),ivq(u)) if v else iv.mpf(0) if u>0 else iv.pi
 return {'u':{(s,t):interval(s*theta+2*t*iv.pi)for s in (-1,1)for t in (-2,-1,0,1,2)},
         'v':{(1,0):(h,h),(-1,0):(-h,-h)}},None
C=Counter();results=[]
for new,old in zip(json.load(sys.stdin),prior,strict=True):
 samples=new.pop('presence')
 assert new==old
 planes={s['id']:s for d in samples for s in d['surfaces'] if s['type']=='PLANE'}
 for d in samples:
    assert d['sole'] and d['code']==2 and d['wordCount'] in (2*d['chartCount'],2*(d['chartCount']+1))
    n=d['chartCount']; ex=d['wordCount']//2-n
    xyz=split(d['xyz'][2]);data=d['data'][2];values=split(data)
    C['records']+=1; C['chartRows']+=n;C['extraRows']+=ex
    nums=Counter(); outcomes=[];variants=Counter(); extraEnd=None
    for k in range(n+ex):
      uv=values[2*k:2*k+2]
      mask=''.join('N' if w==pack('>d',-3.14158e13).hex() else 'Z' if guard(w) and not field(w)
                   else 'V' if guard(w) else 'X' for w in uv)
      nums[('extra:' if k>=n else 'chart:')+mask]+=1
      if k>=n:continue
      Pword=xyz[3*k:3*k+3]; P=tuple(map(field,Pword))
      assert all(guard(w) for w in Pword)
      B=tuple(map(roundcell,Pword))
      slots={}
      for j,s in enumerate(d['surfaces']):
       roles,plane=analytic(s,P)
       if not roles:continue
       C['testedAnalyticRows']+=1;variants['typedAnalyticRows']+=1
       proj={}
       for name,opts in roles.items():
        for hyp,q in opts.items():
         for col,w in enumerate(uv):
          if not fits(q,w):continue
          displaced=[]
          for h in (-4,-2,2,4):
           a=k*16+col*8+h
           if 0<=a<=len(values)*8-8:
            variants['displacedScalarTrials']+=1
            if fits(q,data[2*a:2*a+16]):displaced.append(h)
          mon=('direct' if (name,col) in (('u',0),('v',1)) else 'swapped')
          variants[f'{mon}Scalars']+=1
          proj[name,col,hyp]=[name,col,*hyp,displaced]
       for order in [(0,1),(1,0)]:
        du=[x for (r,c,_),x in proj.items() if r=='u' and c==order[0]]
        dv=[x for (r,c,_),x in proj.items() if r=='v' and c==order[1]]
        variants['directStrictPairs' if order==(0,1)else 'swappedStrictPairs']+=bool(du and dv)
        if plane and all(guard(w)for w in uv):
          pvs=[uv[i]for i in order]
          variants['jointPlane:'+str(order)+':'+strictfit(*plane,B,pvs)]+=1
       if plane and all(guard(w)for w in uv):
          for k0 in (-4,-2,2,4):
             a=k*16+k0
             if 0<=a<=len(values)*8-16:
                 shifted=(data[2*a:2*a+16],data[2*a+16:2*a+32])
                 if all(guard(w)for w in shifted):
                     variants['displacedPlaneTrials']+=1
                     variants['displacedPlaneMatch']+=strictfit(*plane,B,shifted)!='excluded'
          for k0 in range(2):
             flipped=tuple(G['signword'](w) if ll==k0 else w for ll,w in enumerate(uv))
             variants[f'sign{ k0 }PlaneMatch']+=strictfit(*plane,B,flipped)!='excluded'
          for foreign,q in planes.items():
             if foreign==s['id']:continue
             _,fp=analytic(q,P)
             if fp and fp!=plane:
                 variants['wrongPlaneTrials']+=1
                 variants['wrongPlaneMatch']+=strictfit(*fp,B,uv)!='excluded'
       if proj:slots[j]=list(proj.values())
      base,scale=(field(x[2]) if x and guard(x[2])else None for x in (d['base'],d['scale']))
      if base is not None and scale is not None and (base or scale):
       variants['nontrivialChartBaseScaleRows']+=1
       for col,w in enumerate(uv):
          variants['affineChartIndexCellHits']+=fits(magnitude(base+k*scale),w)
      if slots:outcomes.append([k,slots])
    end=d['limits'][1]
    if ex and end and end[1]=='T' and end[2]:
      limit_xyz=split(end[2][2]); assert len(limit_xyz)==6
      pts=[limit_xyz[:3],limit_xyz[3:]]
      last=xyz[-3:]
      extraEnd={'firstLimitPointAtLastChart':pts[0]==last,'secondLimitPointAtLastChart':pts[1]==last,
                'firstLimitPointAnywhereInChart':any(pts[0]==xyz[k:k+3]for k in range(0,len(xyz),3))}
      uv=values[-2:]
      for j,c in enumerate(pts):
       roles,_=analytic(d['surfaces'][0],tuple(map(field,c)))
       extraEnd[f'point{j}OwnSupportOrderedExactCells']=bool(roles) and all(any(fits(q,uv[k])for q in roles[name].values())for k,name in enumerate(('u','v')))
       extraEnd[f'point{j}OwnSupportSwappedExactCells']=bool(roles) and all(any(fits(q,uv[1-k])for q in roles[name].values())for k,name in enumerate(('u','v')))
       hs={}
       for name,opts in roles.items():
           for hyp,q in opts.items():
               for col,w in enumerate(uv):
                   if fits(q,w):hs.setdefault(name,[]).append([col,*hyp])
       extraEnd[f'point{j}CellWitnesses']=hs
       dc=[]
       for k0 in (-4,-2,2,4):
           at=n*16+k0
           if 0<=at<=len(values)*8-16:
               shift=(data[2*at:2*at+16],data[2*at+16:2*at+32])
               if roles and all(guard(w)for w in shift):
                    dc.append([k0,all(any(fits(q,shift[o])for q in roles[name].values())for o,name in enumerate(('u','v')))])
       extraEnd[f'point{j}DisplacedPairs']=dc
    carrier=d['surfaces'][0]; axes=None
    if carrier['type']=='CYLINDER':
        A,X=(exact_vec(carrier['dimensions'][w][2])for w in ('axis','x_axis'))
        Y=cross(A,X);axes=[dot(A,A)==1,dot(A,X)==0,dot(X,X)==dot(Y,Y)>0]
    results.append({'h':new['h'],'code':new['code'],'config':new['config'],'streamDigest':new['streamDigest'],
       'expandedDigest':new['expandedDigest'],'data':d['id'],'owner':d['owner'],'chart':d['chart'],
       'links':d['links'],'rawOwnerLinks':d['rawOwnerLinks'],'typeOffset':d['codeSpan'],'chartRange':d['xyz'][:2],
       'companionRange':d['data'][:2],'supports':[(x['id'],x['type'])for x in d['surfaces']],
       'chartRows':n,'extraRows':ex,'limitKinds':[d['startType'],d['endType']],
       'masks':nums,'cylinderExactAxisGuards':axes,'blendTopology':d['blendTopology'],'checks':variants,'rowWitnesses':outcomes,'extraEnd':extraEnd})
assert C['records']==7
print(json.dumps(dict(counts=C,records=sorted(results,key=lambda r:r['data'])),separators=(',',':'),sort_keys=True))
