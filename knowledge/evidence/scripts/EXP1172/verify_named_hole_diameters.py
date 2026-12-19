"""Predict a named hole diameter before comparing it with the native radius."""
from collections import Counter,defaultdict
import json,sys
from pathlib import Path

LABELS={
 'counterbore':{'柱形沉头孔直径','柱孔直徑',"C'Bore Dia.", "C'Bore Diameter"},
 'tapDrill':{'通孔螺纹孔钻头直径','螺纹孔钻头直径','螺孔鑽直徑','Tap Drill Dia.','Thru Tap Drill Dia.'},
 'through':{'通孔孔直径','孔直径','貫穿孔直徑','孔直徑','Thru Hole Dia.','Hole Dia.'},
 'nearCountersinkDiameter':{'近端錐孔直徑',"Near C'Sink Dia."},
 'nearCountersinkAngle':{'近端錐孔角度',"Near C'Sink Angle"},
}
ROLE={n:t for t,N in LABELS.items()for n in N}


def check(source,geometry):
    S={(r['file'],r['stream'],r['owner']):r['values']for r in json.loads(source.read_text())['rows']}
    D=json.loads(geometry.read_text())
    counts=defaultdict(Counter); failures=[];R=[]
    for frame in D['result']:
        h,i,code=frame['file'],frame['i'],frame['code']
        dx=4 if 6000<=code<=9000 else 0
        for q in frame['rows']:
            owner,kind=q['owner'],q['kind']
            roles=defaultdict(list)
            for v in S.get((h,i,owner),[]):
                if v['dim'] not in ROLE or v['role']!='child':continue
                for shift,value in v['candidates']:
                    if shift==dx and value>0:
                        key=ROLE[v['dim']]
                        other=[(d,w)for d,w in v['candidates']if d!=shift]
                        roles[key].append((v['feature'],v['at'],v['valueAt']+shift,value,other))
            for native in q['matched']:
                case=(kind,native['type'])
                select=[]
                if native['type']=='CYLINDER':
                    if kind==2:
                        use=next((n for n in ('counterbore','tapDrill','through') if roles[n]),None)
                    elif kind==4 and roles['counterbore'] and roles['through']:
                        use='through'
                    else:
                        use=None
                    if use:select.append((use,native['radius']*2,1e-9))
                elif native['type']=='CONE'and kind==2 and roles['nearCountersinkDiameter'] and roles['nearCountersinkAngle']:
                    select=[('nearCountersinkDiameter',native['radius']*2,1e-9),
                            ('nearCountersinkAngle',native['angle']*2,1e-10)]
                for role,w,tol in select:
                    P=roles[role]
                    c=counts[role]
                    c['available']+=1
                    if len(P)!=1:
                        c['nonuniqueSource']+=1
                        continue
                    child,at,val,v0,other=P[0]
                    yes=abs(v0-w)<=tol
                    c['checked']+=1
                    c['exact']+=v0==w
                    c['withinTolerance']+=yes
                    c['incorrect']+=not yes
                    c['wrongByteOffset']+=any(abs(x-w)<=tol for _,x in other)
                    c['plusPerturbation']+=abs(v0+1e-6-w)<=tol
                    c['minusPerturbation']+=abs(v0-1e-6-w)<=tol
                    R.append([h,i,code,owner,q['at'],kind,role,child,at,val,v0,w,yes,native['face']])
                    if not yes:failures.append([h,code,owner,kind,role,v0,w])
    return dict(counts=counts,rows=sorted(R),failures=sorted(failures))


if __name__=='__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=1,sort_keys=True))
