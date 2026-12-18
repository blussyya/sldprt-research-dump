"""EXP-910. Compare measured flat boxes only to their explicitly linked native states."""
from pathlib import Path
import json
import os
import subprocess
import sys

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'EXP909'))
from read_flat_body_links import read

C = {'636b653d', '86514282', 'f6facc43'}
TOL = 1e-9


def command(file, args, env=None):
    return json.loads(subprocess.check_output(['node',str(P/file),*map(str,args)], env=env))


def main(root, maps, reader):
    common=(root,maps,reader)
    tables=read(root,maps)
    native=command('EXP906/check_sheet_body_atoms.cjs',common)
    bracket={label:command('EXP905/check_flat_bracket_shift.cjs',(*common,shift))
             for label,shift in [('unshifted',0),('shifted',.002794)]}
    env=dict(os.environ,TRAY_FINAL='1')
    trays=command('EXP860/check_older_flat_bounds.cjs',common,env)
    tray,=[x for x in trays if x['file'].startswith('86514282')]
    records=[]
    for t in tables:
        key=t['file'][:8]
        if key not in C:
            continue
        one,=[x for x in native if x['file']==t['file'] and x['stream']==t['stream']]
        for r in t['rows']:
            a=r['rectangleAt']
            if a is None:
                continue
            link,=[x for x in one['labels'] if x['atom']==r['atom'] and x['owner']==r['modifier']]
            out=dict(file=t['file'],stream=t['stream'],byte=a,atom=r['atom'],owner=r['modifier'])
            if key=='f6facc43':
                assert not link['matches']
                out.update(nativeState=None,case='no native atom and owner match')
            else:
                (part,ident,body,owner,warnings),=link['matches']
                assert part==0 and not warnings
                state='final:0' if ident=='final' else ident
                out.update(nativeState=state,body=body)
                if key=='636b653d':
                    recordsByTrial={}
                    for k,data in bracket.items():
                        s,=[x for x in data if x['box']==a and x['state']==state]
                        recordsByTrial[k]=dict(metres=s['minErrorMetres'],
                                               transverseMetres=s['transverseErrorMetres'],
                                               otherEndMetres=s['rightErrorMetres'])
                        assert s['allFourMatch']==(k=='shifted' and a!=79955)
                    out.update(case='bracket',controls=recordsByTrial)
                else:
                    stamp,=[x for x in tray['states'] if x['id']==state]
                    if a==477349:
                        assert state==16112
                        plain,=[x for x in stamp['box'] if x['a']==a]
                        assert plain['spanDifference']==.5
                        out.update(case='tray plain stock',smallestDimensionDifferenceMetres=plain['spanDifference'])
                    else:
                        developed,=[x for x in stamp['developed']['boxes'] if x['a']==a]
                        assert developed['residual']<=TOL and developed['noCorrection']>7e-4
                        out.update(case='tray quarter bends',
                                   control=dict(metres=developed['residual'],outerRadiusMetres=developed['noCorrection'],
                                    bendFaces=sorted(y['face'] for y in stamp['developed']['faces'])))
            records.append(out)
    assert len(records)==10 and sum(x['nativeState'] is not None for x in records)==7
    print(json.dumps(dict(toleranceMetres=TOL,boxes=records),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
