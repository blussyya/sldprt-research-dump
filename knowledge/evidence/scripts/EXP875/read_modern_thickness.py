"""Read the named config value and the two scalar copies in each sheet-metal template."""
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,195)]
from parameters import candidates,features_tag,inputs,keyword

T={'636b653d':(12000,3,50081,8,63,10621,16606,16630,0.0012192),
   'f6facc43':(18000,5,21095,9,58,17303,69624,69648,0.000889)}
rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]
 if d not in T:continue
 code,i,p,j,owner,start,u,v,t=T[d]
 assert code==f['version']
 C=f['streams'][i]; R=f['streams'][j]
 assert C['type']=='Config-N' and R['type']=='Config-N-ResolvedFeatures'
 b=C['data'];r=R['data'];name='Thickness'.encode('utf-16le')
 assert b[p-4:p]==bytes.fromhex('fffeff09') and b[p:p+len(name)]==name
 q=p+len(name)
 assert b[q:q+22]==bytes.fromhex('0000000000000040ffffffff01000000fffeff000000')
 saved,=struct.unpack_from('<d',b,q+22); assert saved==t
 A=list(candidates(r,features_tag(r)));entry,=[x for x in A if x[0]==start and x[2]==owner]
 name0=entry[3]
 assert name0=='Sheet-Metal'
 assert r[u-12:u]==bytes.fromhex('fffeff0000000000ffffffff')
 assert r[u+8:v]==struct.pack('<4I',8,16,1,1) and (v-u)==24
 assert r[v+8:v+12]==bytes.fromhex('fffeff00') and r[v:v+8]==b[q+22:q+30]
 spelling,=keyword(next(s for s in f['streams'] if s['type'].startswith('KeyWords')))[1]['Thickness@'+name0]
 measured=float(spelling.replace(',','.'))
 precision=len(spelling.partition('.')[2])
 steps=abs(measured*0.0254-t)
 fmt=lambda t: struct.unpack('<Q',t)[0]
 assert steps<=0.5*10**(-precision)*0.0254
 assert abs(measured/1000-t)>0.5*10**(-precision)/1000
 derived,=struct.unpack_from('<d',r,u)
 assert abs(derived-t)<1e-15 and abs(fmt(r[u:u+8])-fmt(r[v:v+8]))<=8
 rows.append(dict(file=f['sha'],version=code,config=i,stream=j,templateOwner=owner,template=start,
                  nameAt=p,thicknessAt=q+22,thickness=t,keywordLabel=spelling,
                  firstCopy=u,exactCopy=v,firstCopyULPs=fmt(r[u:u+8])-fmt(r[v:v+8])))
assert len(rows)==len(T)
print(json.dumps(sorted(rows,key=lambda r:r['version'])))
