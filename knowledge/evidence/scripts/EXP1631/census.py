"""Audit the literal incidences of every earlier mixed tangent LIMIT."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from check import as_vec,as_float_word,across,cylinder_generator_chart,dot,plain_sign,real_all,sub,value
from neighbourhood import polynomial_case

places=int(sys.argv[2])
assert places>=70
SCALES=tuple(F(1,10**x)for x in (6,7,8,9,10,11,12,15))


def source_disagreements(P,cy,to):
    C,A,c=as_vec(cy['p']),as_vec(cy['a']),as_float_word(cy['r'])
    T,B,R,r=as_vec(to['p']),as_vec(to['a']),as_float_word(to['R']),as_float_word(to['r'])
    u,v=sub(P,C),sub(P,T)
    d=dot(u,u)-dot(u,A)**2/dot(A,A)-c*c
    s=dot(v,v)+R*R-r*r
    e=s*s-4*R*R*(dot(v,v)-dot(v,B)**2/dot(B,B))
    return (d,e)


def check(row):
    st=row['stored'];C,=[s for s in st['supports']if s['type']=='CYLINDER']
    T,=[s for s in st['supports']if s['type']=='TORUS']
    k,=[i for i,r in enumerate((st['start'],st['end']))if r[0]=='T']
    P=as_vec((st['start'],st['end'])[k][1][0])
    a,b=source_disagreements(P,C,T)
    seq,axis2,D,r,sq=cylinder_generator_chart(P,C,T)
    counts=[]
    for width in SCALES:
        endpoints=(value(seq[0],-width).sign(),value(seq[0],width).sign())
        counts.append(None if not all(endpoints)else across(seq,-width,width))
    ambient=polynomial_case(P,C,T,places)
    first=sorted(ambient['tests'],key=lambda x:F(x['testRadiusMetres']))
    proof=sha256(json.dumps(ambient,separators=(',',':'),sort_keys=True).encode()).hexdigest()
    return dict(h=row['h'],edge=row['edge'],group=row['group'],code=row['code'],curve=row['curve'],
                rawSourceSign=list(map(plain_sign,(a,b))),rawIncidences=[str(a),str(b)],
                generatorSign=value(seq[0],0).sign(),globalRootCount=real_all(seq),simpleRoots=sq,
                countsOnSymmetricGeneratorIntervals=counts,
                exactAmbientSigns=[x['strictSign']for x in first],ambientProofSHA256=proof)


rows=[check(r)for r in map(json.loads,sys.stdin)
      if sorted([r['stored']['start'][0],r['stored']['end'][0]])==['L','T']]
assert len(rows)==70
rows.sort(key=lambda r:(r['h'],r['edge']))
radii=[str(F(v,100*10**9))for v in (50,100,200,300,350,380,400,405,409,410,415)]
print(json.dumps(dict(generatorHalfExtents=list(map(str,SCALES)),ambientRadiiMetres=radii,rows=rows),
                 sort_keys=True,separators=(',',':')))
