from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,330)]
from arrays import inputs
from external_document_spans import declaration

P=declaration('moTransRefPlaneData_c')


def predict(diagonal,angle,radius,factor,quality):
    dev=factor*diagonal/(6+1.6*quality)
    step=2*math.acos(min(1,max(-1,1-dev/radius)))
    return math.ceil(angle/min(step,math.pi/12)-1e-10)


def main(root,maps,report):
    wanted={q['file']:q['rows']for q in json.loads(report.read_text())}
    out=[]
    for f in inputs(root,maps):
        q=wanted.pop(f['sha'],[])
        if not q:
            continue
        fields={}
        streams={s['id']:s for s in f['streams']}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data']
            candidates=[]
            for m in re.finditer(re.escape(P),b):
                a=m.end();v=struct.unpack_from('<10d',b,a+25)
                c,hi,lo,t=v[:3],v[3:6],v[6:9],v[9]
                if not all(map(math.isfinite,v)) or t<=0:continue
                if any(x>y for x,y in zip(lo,hi)):continue
                if max(abs(x-.5*(a+b))for x,a,b in zip(c,lo,hi))>1e-12:continue
                if abs(math.dist(lo,hi)*.5-t)>1e-12:continue
                word=struct.unpack_from('<I',b,a+16)[0]
                candidates.append((2*t,word,m.start(),s['id']))
            if len(candidates)==1:
                fields[s['name']]=candidates[0]
        rr=[]
        for x in q:
            if len(x['checks'])!=1:continue
            w,=x['checks']
            if w['gridError']>4e-5 or w['endRows']!=w['vertices']:continue
            scope=streams[x['stream']]['name'].removesuffix('-ResolvedFeatures')
            v=fields.get(scope)
            r=dict(file=f['sha'],code=f['version'],stream=x['stream'],parent=x['parent'],
                   radius=x['radius'],angle=w['angle'],observed=w['size'])
            if not v:
                rr.append(r)
                continue
            size,word,at,stream=v
            checks={}
            for factor in (.025,.05):
                tmp=dict(gridWith95=predict(size,w['angle'],x['radius'],factor,95),
                         fits=[i for i in range(1,106)if predict(size,w['angle'],x['radius'],factor,i)==w['size']])
                if 1<=word<=105:tmp['gridWithWord']=predict(size,w['angle'],x['radius'],factor,word)
                checks[factor]=tmp
            rr.append(dict(**r,storedBoxStream=stream,storedBoxAt=at,diagonal=size,candidateWord=word,checks=checks))
        out.extend(rr)
    assert not wanted
    print(json.dumps(out,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
