from fractions import Fraction as Q
from collections import Counter
import json,struct,sys
def num(x):return Q(struct.unpack('>d',bytes.fromhex(x['bits']))[0])
prior={(r['h'],e['edge'],t['fin']):(r,t) for r in json.load(open(sys.argv[1])) for e in r['edges'] for t in e['terms']}
geom={(r['h'],r['edge'],r['fin']):r for r in json.load(open(sys.argv[2]))['rows'] if r['state']=='dual exact endpoint evaluation'}
def xyz(x):return tuple(map(num,x))
out=[];C=Counter();candidate=[]
for r in json.load(sys.stdin):
    for e in r['edges']:
        P,Q0=e['terms']
        assert P['sense'][0]['ch']!=Q0['sense'][0]['ch']
        for t,peer in [(P,Q0),(Q0,P)]:
            k=r['h'],e['edge'],t['fin'];a,b=prior.pop(k)
            assert r['expandedDigest']==a['expandedDigest'] and t['trim']==b['trim'] and t['sp']==b['sp'] and t['bCurve']==b['bCurve'] and t['degree']==b['degree']
            ch=tuple(s['ch'] if s else '?' for s in t['sense'])
            for x,v in zip(t['parameter'],b['parameters'],strict=True):
                assert (x['bits'],x['offset'])==(v['word'],v['offset'])
            C[''.join(ch)+' '+b['trimOrder']]+=1
            row={a:r[a] for a in ('h','code','cfg','expandedDigest')}|{a:t[a] for a in ('fin','trim','sp','bCurve','sense','degree','hostType')}|dict(edge=e['edge'],literalOrder=b['trimOrder'])
            out.append(row)
            g=geom.get(k)
            if (g and t['degree']==1 and not b['periodic'] and b['controls']==2 and b['expandedKnotCount']==4 and
                b['domain']['clampedStart'] and b['domain']['clampedEnd'] and sorted(b['position'])==['high','low'] and
                g['unitChart'] and all(v['literalEqual'] for v in g['savedTrimXYZ']) and all(v['literalEqual'] for v in g['reverse'])):
                va,w=xyz(t['vertex']['xyz']),xyz(peer['vertex']['xyz'])
                assert va!=w and [xyz(q) for q in t['trimXYZ']]==[w,va] and g['expandedDigest']==r['expandedDigest']
                candidate.append(dict(h=r['h'],edge=e['edge'],fin=t['fin'],literalSenses=''.join(ch),paramOrder=b['trimOrder'],
                                      strictlyDistinctActualEndpoints=True,startsAtReciprocalVertex=peer['vertex']['vertex'],endsAtOwnVertex=t['vertex']['vertex']))
assert not prior
picked=[]
for row in sorted(candidate,key=lambda x:(x['h'],x['paramOrder']!='decreasing',x['edge'],x['fin'])):
    if row['h'] not in {a['h'] for a in picked}:picked.append(row)
assert len(picked)>=3
print(json.dumps(dict(counts=C,rows=out,exactSingleSpanControls=picked[:3],allQualifiedControlCount=len(candidate)),sort_keys=True,separators=(',',':')))
