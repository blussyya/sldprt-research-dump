from pathlib import Path
from collections import Counter
import json,sys

S=Path(sys.argv[1])
mode=sys.argv[2]
target=json.load(open(sys.argv[3]))
prior=json.load(open(S/'EXP1981'/f'{mode}-verified.json'))
mathdefs={'__file__':str(Path(__file__).with_name('check.py'))}
p=Path(__file__).with_name('check.py')
exec(compile(p.read_text().split('base=lzma.decompress')[0],str(p),'exec'),mathdefs)
proof={tuple(x[k] for k in ('h','i','frame','curve')):x for x in target['cases']}
T=Counter()
K=Counter()
prior_layout={tuple(types)+(extra,):n for (code,types,width,extra),n in prior['layouts'] if code==3}
for raw in json.load(sys.stdin):
    key=tuple(raw[k] for k in ('h','stream','frame'))
    for d in raw.get('presence',[]):
        q=proof.pop((*key,d['owner']))
        assert d['sole'] and d['code']==3 and d['wordCount'] in (2*d['chartCount'],2*d['chartCount']+2)
        assert (raw['expandedDigest'],raw['streamDigest'])==(q['expandedDigest'],q['streamDigest'])
        assert q['chartId']==d['chart'] and q['dataId']==d['id'] and q['chartRows']==d['chartCount']
        assert q['data']==d['data'][:2] and q['xyz']==d['xyz'][:2]
        assert q['support']==[[s['id'],s['type']] for s in d['surfaces']]
        k=d['blendTopology']
        q['ownerLinks']=d['rawOwnerLinks']
        q['blendTopology']=k
        q['extraTuple']=d['wordCount']-2*d['chartCount']==2
        if q['extraTuple'] and q['unit']:
            assert d['endType']=='T' and d['limits'][-1][1]=='T'
            h=d['limits'][-1][2][2]
            assert len(h)==96 and len(d['xyz'][2])==48*d['chartCount']
            w=mathdefs['split'](d['data'][2][-32:])
            carrier=d['surfaces'][1]
            frame=mathdefs['fmap']({'type':carrier['type'],'scalar':carrier['dimensions']})
            assert frame is not None
            rows=[h[:48],h[48:]]
            q['extraEndControl']={
                'matchesChartLast':[z==d['xyz'][2][-48:]for z in rows],
                'jointUVLine':[mathdefs['wrapcheck'](frame,mathdefs['tpl'](frame,mathdefs['split'](z)),w,'axial')for z in rows],
                'wrongOrder':[mathdefs['wrapcheck'](frame,mathdefs['tpl'](frame,mathdefs['split'](z)),w[::-1],'axial')for z in rows]}
        T['inverse']+=bool(k.get('opposite'))
        T['direct']+=bool(k.get('direct'))
        T['extra']+=q['extraTuple']
        T['rows']+=d['chartCount']
        K[tuple(t[1] for t in q['support'])+(int(q['extraTuple']),)]+=1
assert not proof and K==prior_layout
assert T['rows']==(26 if mode=='original' else 34)
print(json.dumps({**target,'linkCounts':T},sort_keys=True,separators=(',',':')))
