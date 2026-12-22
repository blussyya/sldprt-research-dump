from fractions import Fraction as Q
from pathlib import Path
from collections import Counter
import json,lzma,struct,sys

S,E=map(Path,sys.argv[1:3])
sys.path.insert(0,str(E))
from box import cell,minus,plus,square,times

def dec(z):
    return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(z)))

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def excludes(iv):return iv[0]>0 or iv[1]<0
def add_all(terms):
    return tuple(sum(a) for a in zip(*terms,strict=True))

cases={(a['h'],a['curve']):a for a in json.loads((E/'net.json').read_bytes())['rows'] if a['finiteCellArc']['verdict']=='simple arc through one radical join'}
pins={r['h']:r for r in json.load(lzma.open(S/'EXP2271/net.json.xz'))}
out=[]; stats=Counter()
for r in json.load(sys.stdin):
    assert all(r[k]==pins[r['h']][k] for k in ('config','code','digest','streamDigest','status'))
    for a in r['hit']:
        q=cases.pop((r['h'],a['curve']),None)
        if q is None:continue
        assert a['reason']=='verified pair' and q['fin']==[z[:-1] for z in a['fins']]
        for f,n in zip(a['fins'],a['incident'],strict=True):
            assert not n['refusal']
            stats['FIN endpoint uses']+=1
            for c in n['circles']:
                if r['h'].startswith('3fdc05bd') and c['curve']==165:
                    stats['EXP2405 excluded repeat']+=1
                    continue
                d=c.pop('data'); w=c.pop('words')
                row={k:r[k] for k in ('h','config','code','digest','streamDigest')}|{'tracedEdge':a['edge'],'vertex':f[4],**c}
                if not c['good'] or not all(d):
                    row['verdict']='ownership or width withheld'
                else:
                    O,N,X,(R,)=map(dec,d)
                    P=dec(f[-1]); delta=tuple(v-o for v,o in zip(P,O,strict=True))
                    if not(dot(N,N)==dot(X,X)==1 and dot(N,X)==0 and R>0):
                        row['verdict']='literal orthonormal frame withheld'
                    else:
                        boxes=[minus(cell(f[-1][i:i+16]),(o,o)) for i,o in zip(range(0,48,16),O,strict=True)]
                        pl=add_all(times(b,(k,k)) for b,k in zip(boxes,N,strict=True))
                        rad=minus(add_all(square(b) for b in boxes),(R*R,R*R))
                        row.update(planeLiteralExact=dot(delta,N)==0,radialLiteralExact=dot(delta,delta)==R*R,
                                   planeCellExcluded=excludes(pl),radialCellExcluded=excludes(rad))
                        row['verdict']='cell excludes circle' if excludes(pl) or excludes(rad) else 'literal on circle' if row['planeLiteralExact'] and row['radialLiteralExact'] else 'cell inconclusive'
                row['precision']=[[k,i, 'absent' if v is None else 'null' if v=='c2bc928f996e0000' else 'positive' if dec(v)[0]>0 else 'other'] for k,i,v in w]
                out.append(row);stats[row['verdict']]+=1
assert not cases
print(json.dumps({'counts':stats,'rows':out},sort_keys=True,separators=(',',':')))
