from pathlib import Path
from hashlib import sha256
from collections import Counter
import io,json,lzma,sys
s,c,t,f=map(Path,sys.argv[1:])
c=json.loads(c.read_bytes()); top=json.loads(t.read_bytes()); feat=json.loads(f.read_bytes())['rows']
d={x['h'][:8]: x for x in c['rows']}
select={x['h'][:8]:x for x in feat}
assert len(d)==36 and all(r['canonical'] and r['cfg']==0 and len(r['sources'])==1 for r in d.values())
stages=[f for r in d.values()for q in r['states'] for f in q['steps']]
assert len(stages)==311 and all(r['scope']['world']=={'root':0,'allBodiesOwned':True} and not r['scope']['bodies'] and r['scope']['faceCount']==0 for r in stages)
assert not any(r['fork']for r in stages)
for r in d.values():
    a,=r['sources'];assert a['worldBodyNullSpan'][1]-a['worldBodyNullSpan'][0]==2
    assert a['scope']['world']=={'root':0,'allBodiesOwned':True} and not a['scope']['bodies'] and a['scope']['faceCount']==0
    assert len(r['states'])==1 and r['states'][0]['guarded']
B=[b for r in d.values()for f in r['local']for b in f['scope']['bodies']]
co=Counter((b['kind'],str(b['member']))for b in B)
assert len(B)==276 and co=={('solid','1'):140,('sheet','1'):120,('solid','None'):16}
assert all(b['ownerComplete'] and not b['ambiguous'] and b['faceCount']>0 and b['faceCount']==b['reportFaces']for b in B)
p=json.loads((s/'EXP1458/proof.json').read_bytes())
for r in p:
    key=r['h'][:8]
    if key not in ('06b5063b','30cc9242','4df87793'):continue
    rb,=[q for q in r['streams'] if q['name'].endswith('Config-0-Partition')]
    assert rb['sha']==d[key]['primaryDigest']
    assert [[q['id'],q['fork'],len(q['scope']['bodies']),q['scope']['faceCount']]for q in d[key]['states'][0]['steps']]==rb['replay']['stages']
p=json.loads((s/'EXP1907/proof.json').read_bytes())
r,=[q for q in p['rows']if q[0].startswith('30cc9242')]
b=d['30cc9242']
assert not b['local'] and r[6]==b['primaryDigest'] and r[7]==b['sources'][0]['digest'] and r[8]['stampMatchesMiddle']
assert not d['06b5063b']['local']
prior1=json.load(lzma.open(s/'EXP1582/proof.json.xz'))
p1,=[r for r in prior1 if r['h'].startswith('bf11f45c')]
assert p1['status']=='no complete exact translated cap pair' and p1['attemptedPairs']==2
prior2=json.loads(lzma.decompress(b''.join((s/'EXP1581'/f'proof.part0{i}.xz').read_bytes() for i in range(4))))
p2,=[r for r in prior2 if r['h'].startswith('d889c6fc')]
assert len(p2['fail'])==2 and all(x['reason']=='literal cone equation disagrees'for x in p2['fail'])
limit=json.load(open(s/'EXP1609/flat.json'))
bounds=[x[1:]for x in limit if x[0].startswith('bf11f45c')]
assert len(bounds)==4 and sum(x[2]-x[1]for x in bounds)==80
for r in top:
    k=r['h'][:8];j,=r['groups'];g=j['top'];b=d[k]
    assert j['matches']==[['local',j['frame'],j['digest'],j['body'],1,j['modifier'],j['faces']]]
    assert all(a[2][1] is None for a in g['regionShells'])
    assert all(z[2][1] is None for sh,ss in g['faceRosters'] for z in ss)
    assert not g['failures'] and g['roles']['twoAttachedFINs']==g['edges'] and g['roles'].get('literalOpenPeer',0)==0
    assert g['rosters']['bodyShells']==[1,'incompleteRoster'] and len(g['regionShells'])==2
    assert j['fields']['BODY_IN_LIGHTWEIGHT_PERM'][-1]==1 and j['fields']['ATOM_ID_2001'][-1]==j['atom']
    assert all(x['guarded'] and not x['steps'][0]['scope']['bodies']for x in b['states'])
assert select['4df87793']['status']=='noFeatures'
assert not any(d['4df87793']['cfgProof'][x]for x in ('headerSelector','flagSelector','stampSelector'))
for key in ('bf11f45c','d889c6fc'):
    assert select[key]['status']=='agrees' and select[key]['xml']==0
    assert all(d[key]['cfgProof'][x]for x in ('headerSelector','flagSelector','stampSelector','rosterNamesAgree'))
print(json.dumps(dict(
    screen=c['screen'],ordinaryEmptyWorldHeads=36,ordinaryEmptyHistoryStates=311,
    zeroNativeFallbackNoLocal=['06b5063b','30cc9242'],
    archiveBodies=[[k,m,v]for (k,m),v in sorted(co.items())],
    tested=[['bf11f45c','sameNumberedArchiveOnlyExactBoundsButFiniteCapRefusal',bounds,p1['status']],
            ['d889c6fc','sameNumberedArchiveOnlyFiniteConeRefusal',p2['fail']],
            ['4df87793','soleNumericSourceNotIndependentlySelected',select['4df87793']['status']]],
    anyNewFiniteFallback=False),sort_keys=True,separators=(',',':')))
