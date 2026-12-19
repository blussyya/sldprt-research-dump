"""Check stored configuration widths against saved full-ring sector counts."""
import json,math,re,struct,sys
from collections import Counter,defaultdict
from pathlib import Path

S=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(S/f'EXP{x}')for x in (183,949)]
from arrays import inputs
from read_reference_plane_box import check,TAG,TOL

TAU=math.tau


def count(box,radius,preset,factor,angle):
    d=factor*box/(6+1.6*preset)
    t=2*math.acos(min(1,max(-1,1-d/radius)))
    return math.ceil(TAU/min(t,angle)-1e-10)


def main(root,maps,source,witness):
    A={(q['file'],q['stream'],q['at']):q for q in json.loads(source.read_text())['rows']}
    W=defaultdict(list)
    for q in json.loads(witness.read_text())['rows']:
        if len(q['tests'])==1:
            W[q['file']].append(q)
    byVersion=defaultdict(Counter);C=Counter();R=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        L=W.pop(h,[])
        if not L:continue
        F={s['id']:s for s in f['streams']}
        dims={}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data'];Q=[]
            for m in re.finditer(re.escape(TAG),b):
                at=m.end()
                v=check(b,at)
                if v and v[0]>0 and max(v[1:3])<=TOL:
                    Q.append((s['id'],at,v[0],struct.unpack_from('<I',b,at+16)[0]))
            if len(Q)==1:dims[s['name']]=Q[0]
        for q in L:
            t=q['tests'][0]; a=A[h,q['stream'],q['at']]
            name=F[q['stream']]['name'].removesuffix('-ResolvedFeatures')
            x=dims.get(name)
            v=byVersion[q['code']]
            C['witnesses']+=1;v['witnesses']+=1
            if x is None:
                C['noCheckedBox']+=1;continue
            C['box']+=1;v['box']+=1
            where,at,g,qw=x
            want=(t['innerGrid']['count'],t['outerGrid']['count'])
            result={}
            for angle in (math.pi/12,math.pi/6):
                for scale in (.025,.05):
                    fits=[]
                    for score in range(1,106):
                        n=(count(g,a['inner'],score,scale,angle),count(g,a['outer'],score,scale,angle))
                        if n==want:fits.append(score)
                    name=f'{round(math.degrees(angle))}:{scale}'
                    presets=(21,45,qw)
                    fixed={str(j):[count(g,a[u],j,scale,angle)for u in ('inner','outer')]for j in presets if 1<=j<=105}
                    C[name+':any']+=bool(fits)
                    for j,n in fixed.items():C[name+':preset'+j]+=tuple(n)==want
                    result[name]=dict(fits=fits,fixed=fixed)
            R.append(dict(file=h,code=q['code'],stream=q['stream'],at=q['at'],boxStream=where,boxAt=at,
                          boxMetres=g,innerMetres=a['inner'],outerMetres=a['outer'],observed=want,nearBoxWord=qw,checks=result))
    assert not W
    print(json.dumps(dict(counts=C,byVersion=byVersion,rows=R),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
