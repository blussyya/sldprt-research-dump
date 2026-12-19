"""Read fixed-width copied sketch references before indexed extrusions."""
from collections import Counter
from pathlib import Path
import json,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
forms=(532,756,764)
def archive(b,z,n,owner):
    a=z-n
    if a<16 or z<18:return None
    tag,ctx,kind,doc,f0,st0,k0=struct.unpack_from('<4H3I',b,a-16)
    f1,st1,k1,zero,expected=struct.unpack_from('<4IH',b,z-18)
    if not (0x8000<=tag<0xffff and 0x8000<=kind<0xffff and 0<doc<0x7fff and 0x8000<=expected<0xffff):return None
    if not (f0==f1==owner and st0==st1 and 0<k0<=100000 and 0<k1<=100000 and zero==0):return None
    return [a,z,ctx,doc,k0,k1]

root,maps,out=map(Path,sys.argv[1:])
rows=[]; counts=Counter(); seen=set()
for f in inputs(root,maps):
  h,c=f['sha'],f['version']
  if c!=9000 or h in seen:continue
  seen.add(h);counts['files']+=1
  S={s['type']:s for s in f['streams']}
  k=S.get('KeyWords',S.get('KeyWords__ZLB'))
  K={(int(q.get('id')),q.get('Name')):q.tag for q in xml(k) if q.get('id') and q.get('Name')}
  for s in f['streams']:
    b=s['data']
    if s['type']!='Config-N-ResolvedFeatures':continue
    try: F=[(a,z,j,K[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if(j,n)in K]
    except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):continue
    counts['streams']+=1
    for (p,end,j,ty),(z,_,next_,ty2) in zip(F,F[1:]):
      if ty!='Sketch' or ty2!='Extrusion':continue
      counts['sketchThenExtrusion']+=1
      for w in forms:
       q=archive(b,z,w,j)
       if q is None:continue
       row=dict(file=h,stream=s['id'],sketch=j,nextExtrusion=next_,form=w,start=q[0],nextTag=z,
                firstKey=q[4],lastKey=q[5],context=q[2],documentWord=q[3],
                offsetControls=sum(archive(b,z+d,w,j) is not None for d in(-4,-2,2,4)),
                widthControls=sum(archive(b,z,w+d,j) is not None for d in(-4,-2,2,4)))
       rows.append(row);counts['rows']+=1
print(counts)
out.write_text(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['start']))),sort_keys=True,separators=(',',':'))+'\n')
