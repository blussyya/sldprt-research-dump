import json,sys
old={r['h']:r for r in json.load(open(sys.argv[1]))}
out=[]
for r in json.load(sys.stdin):
    q=r.pop('precision')
    assert r==old[r['h']]
    for k,t in q['stats'].items():
        key={'LINE':'direct LINE endpoint:miss','PLANE':'literal PLANE point:miss','CYLINDER':'literal CYLINDER point:miss'}[k]
        assert r['rawAudit']['counts'][key]==sum(t['BODY.res_linear'].values())
    x=[z for z in q['hits'] if z['distanceAttometres'][1]==max(a['distanceAttometres'][1] for a in q['hits'])]
    out.append(dict(h=r['h'],config=r['config'],code=r['code'],body=r['body'],streamDigest=r['streamDigest'],
                    expandedDigest=r['expandedDigest'],maximumCandidates=x,**q))
print(json.dumps(out,separators=(',',':'),sort_keys=True))
