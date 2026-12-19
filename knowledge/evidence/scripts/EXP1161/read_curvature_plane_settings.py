"""Read literal curvature settings and versioned reference-plane fields."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,210,221,330)]
from arrays import inputs
from external_document_spans import declaration
from feature_nodes import clock,xml
from config_headers import embedded
from header_logs import read as standalone
D=declaration('gcCurvatureObject_c')
E=declaration('moTransRefPlaneData_c')
X=declaration('gcXhatch_c')
M=struct.Struct('<5d')


def main(root,maps):
    c=Counter()
    result=[]
    for f in inputs(root,maps):
        t={s['type']:s for s in f['streams']}
        a=xml(t.get('Features',t.get('Features__ZLB')))
        made={int(x.get('swCreationTime'))for x in a if x.get('swCreationTime')}
        H=t.get('Header2')
        if H is not None:
            try:
                _,log_end,_,_=standalone(H['data'],f['version'])
                words=struct.unpack_from('<3I',H['data'],log_end)
            except (AssertionError,ValueError,IndexError,struct.error,UnicodeError):
                words=None
        else:words=None
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data']
            for m in re.finditer(re.escape(D),b):
                a=m.end()
                c['literal']+=1
                if a+48+len(E)>len(b):continue
                c['planeAt:'+str(b.find(E,a,min(a+145,len(b)))-a)]+=1
                tails=[v for v in (48,52)if b[a+v:a+v+len(E)]==E]
                if len(tails)!=1:continue
                tail,=tails
                plan=a+tail
                c['curvatureBody:'+str(tail)]+=1
                if tail==52:
                    c['extraWord:'+str(struct.unpack_from('<I',b,a+48)[0])]+=1
                y=plan+len(E)
                h=b.find(X,y,min(y+500,len(b)))
                bound=h-y if h>=0 else None
                c['planeBody:'+str(bound)]+=1
                vals=struct.unpack_from('<6d',b,y+25)if bound is not None and bound>=149 else None
                if vals:
                    c['planeSizes:'+str(vals)]+=1
                    c['planeEqualTriples']+=len(set(vals[:3]))==len(set(vals[3:]))==1
                    c['planeDouble']+=vals[3]==2*vals[0]
                    c['planeFloat64Tail:'+str(struct.unpack_from('<2d',b,y+129))]+=1
                    c['planeTailByWidth:'+str((bound,*struct.unpack_from('<2dI',b,y+129)))]+=1
                    if bound>=159:
                        c['planePatterns:'+str((bound,*struct.unpack_from('<II',b,y+151)))]+=1
                    raw=struct.unpack_from('<6IB',b,y)
                    c['planePrefix:'+str(raw)]+=1
                q=M.unpack_from(b,a)
                u,v=clock(b,a+40),clock(b,a+40,True)
                c['matched']+=1
                c['clockZero']+=b[a+40:a+48]==bytes(8)
                c['ordinaryClock']+=700_000_000<u<2_200_000_000
                c['swapClock']+=700_000_000<v<2_200_000_000
                c['featureOrdinary']+=u in made
                c['featureSwapped']+=v in made
                c['tuple:'+str(q)]+=1
                H0=b.find(declaration('moHeader_c'),0,m.start())
                if H0>=0:
                    try:
                        Z=embedded(b,H0)[0]
                        local=struct.unpack_from('<3I',b,Z)
                    except (AssertionError,ValueError,IndexError,struct.error,UnicodeError):
                        local=None
                else:local=None
                for label,readWords in (('header2',words),('localHeader',local)):
                    if readWords is not None:
                        c[label+'Comparables']+=1
                        for j,x in enumerate(readWords):
                            c[label+str(j)+'Normal']+=x==u
                            c[label+str(j)+'Swapped']+=x==v
                result.append(dict(file=f['sha'],stream=s['id'],code=f['version'],at=m.start(),body=a,plan=plan,planeBody=y,planeEnd=h,planeLength=bound,planeSizes=vals,
                                   planeTail=struct.unpack_from('<2dI',b,y+129) if vals else None,
                                   alternatingWords=(bound is not None and bound>=159 and struct.unpack_from('<II',b,y+151)==(0xaaaaaaaa,0xbbbbbbbb)),
                                   clockShifts=[clock(b,a+40+d,True)for d in (-4,-2,2,4)],
                                   values=q,normalTime=u,swappedTime=v,header2Words=words,localHeaderWords=local))
    print(json.dumps(dict(counts=c,rows=result),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
