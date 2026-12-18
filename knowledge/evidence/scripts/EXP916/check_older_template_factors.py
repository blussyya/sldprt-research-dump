"""EXP-916. Compare the older saved factor with a fixed 0.125 control."""
from pathlib import Path
import json
import os
import subprocess
import sys

P=Path(__file__).resolve().parents[1]
for x in (906,909,916):
    sys.path.insert(0,str(P/f'EXP{x}'))
from read_flat_body_links import read as boxes
from read_older_template_factors import read as factors

T=1e-9


def run(script,args,k):
    env=dict(os.environ,FLAT_FACTOR=str(k),TRAY_FINAL='1')
    return json.loads(subprocess.check_output(['node',str(P/script),*map(str,args)],env=env))


def main(root,maps,reader):
    args=(root,maps,reader)
    F=factors(root,maps)
    A=boxes(root,maps)
    native=run('EXP906/check_sheet_body_atoms.cjs',args,.5)
    out=[]
    for a in F:
        file=a['file']
        area,=[x for x in A if x['file']==file and x['stream']==a['stream']]
        N,=[x for x in native if x['file']==file and x['stream']==a['stream']]
        factor,={x['factor']for x in a['rows']}
        assert factor==.5
        half={}
        wrong={}
        for k,dest in ((factor,half),(.125,wrong)):
            if a['save']==12000:
                raw=run('EXP905/check_flat_bracket_shift.cjs',(*args,.002794),k)
                for b in area['rows']:
                    c,=[x for x in N['labels']if x['atom']==b['atom'] and x['owner']==b['modifier']]
                    (part,id,*_),=c['matches']
                    state=f'final:{part}' if id=='final' else id
                    q,=[x for x in raw if x['state']==state and x['box']==b['rectangleAt']]
                    e=max(q['minErrorMetres'],q['rightErrorMetres'],q['transverseErrorMetres'])
                    dest[b['rectangleAt']]=dict(state=state,errorMetres=e,geometry='own body with earlier measured displacement')
            elif a['save']==14000:
                tray,=[x for x in run('EXP860/check_older_flat_bounds.cjs',args,k)if x['file']==file]
                for b in area['rows']:
                    if b['atom']==101:
                        continue
                    c,=[x for x in N['labels']if x['atom']==b['atom'] and x['owner']==b['modifier']]
                    (part,id,*_),=c['matches']
                    state=f'final:{part}' if id=='final' else id
                    q,=[x for n in tray['states']if n['id']==state for x in n['developed']['boxes']if x['a']==b['rectangleAt']]
                    dest[b['rectangleAt']]=dict(state=state,errorMetres=q['residual'],geometry='own body')
            else:
                nativePanel=run('EXP859/check_neutral_flat_span.cjs',args,k)
                assert nativePanel['file']==file
                for q in nativePanel['boxes']:
                    dest[q['offset']]=dict(state='final:0',errorMetres=q['maxExtentError'],geometry='same-width retained body, not exact atom')
        rows=[]
        for off,d in half.items():
            q,=[x for x in area['rows']if x['rectangleAt']==off]
            field,=[x for x in a['rows']if x['atom']==q['atom']and x['owner']==q['modifier']]
            rows.append(dict(box=off,atom=q['atom'],modifier=q['modifier'],factorAt=field['factorAt'],
                             savedFactor=d,otherFactor=wrong[off]))
        out.append(dict(file=file,save=a['save'],rows=rows))
    covered=[r for x in out for r in x['rows'] if r['savedFactor']['errorMetres']<=T]
    assert len(covered)==8
    assert all(r['otherFactor']['errorMetres']>T for r in covered)
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
