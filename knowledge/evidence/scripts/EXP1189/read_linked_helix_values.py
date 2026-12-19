"""Check archive height, pitch and turns for the literal targets of wire contacts."""
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import candidates, features_tag, inputs, xml

D=struct.Struct('<d')


def main(root,maps,proof):
    W={r['file']:r for r in json.loads(proof.read_text())['rows']
       if r.get('literalTargetClass')==['moHelix_c'] and r['idControls']==[0]}
    out=[]
    for f in inputs(root,maps):
        h=f['sha']
        if not (r:=W.pop(h[:8],None)):
            continue
        s=f['streams'][r['stream']]
        b=s['data']
        K=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
        names={(int(e.get('id')),e.get('Name'))for e in xml(K)if e.get('id')and e.get('Name')}
        F=[q for q in candidates(b,features_tag(b))if q[2:]in names]
        j,=[j for j,q in enumerate(F)if q[2]==r['target']]
        a,z=F[j][1],F[j+1][0]
        choices=[]
        for at in range(a+16,z-41):
            H,P,T=struct.unpack_from('<3d',b,at)
            A=D.unpack_from(b,at-16)[0]
            if not(1e-7<H<100 and 1e-7<P<10 and .05<T<1e5 and abs(A)<=2*math.pi+1e-10):
                continue
            if abs(H/P-T)<=2*math.ulp(T):
                choices.append((at,H,P,T,A))
        q,=[x for x in choices if D.pack(x[1]/x[2])==D.pack(x[3])]
        at,height,pitch,turns,angle=q
        declared=re.compile(rb'\xff\xff\x01\x00(..)(moSweep(?:Cut)?_c)',re.S)
        typed={m.end():m[2].decode('ascii')for m in declared.finditer(b,max(0,z-80),r['contact'])
               if int.from_bytes(m[1],'little')==len(m[2])}
        owners=[(a,owner,typed[a])for a,_,owner,_ in F if a in typed and a>=z]
        _,sweep,sweep_class=max(owners)
        assert (sweep_class,sweep) in (('moSweep_c',406),('moSweepCut_c',84))
        fields=[]
        for label,value in [('D3',height),('D4',pitch),('D5',turns),('D7',angle)]:
            pattern=re.compile(re.escape(b'\xff\xfe\xff\x02'+label.encode('utf-16-le')))
            found=[m.start()+30 for m in pattern.finditer(b,a,z)
                   if m.start()+38<=z and b[m.start()+30:m.start()+38]==D.pack(value)]
            if found:
                p,=found
                assert not any(b[p+shift:p+shift+8]==D.pack(value)for shift in (-4,-2,2,4) if value)
                fields.append([label,p])
        assert {x[0]for x in fields}>={'D5','D7'}
        out.append(dict(file=h,stream=r['stream'],code=r['code'],helix=r['target'],helixSpan=[a,z],
                        sweep=sweep,sweepClass=sweep_class,arc=at,angleAt=at-16,heightMetres=height,pitchMetres=pitch,turns=turns,angleRadians=angle,
                        arithmeticMatches=len(choices),typedCopies=fields))
    assert not W
    print(json.dumps(out,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
