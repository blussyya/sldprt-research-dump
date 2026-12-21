import json,sys
a,b=(json.load(open(p)) for p in sys.argv[1:])
assert all(a['vertexJoins']) and a['support']==[637,'B_SURFACE']
for f in a['finCycle']:
 assert f['primary']==0 and f['ownSurface']
 q,=[r for r in b['rows'] if r['file'].startswith('3c4752f1') and r['body']==2 and (r['edge'],r['fin'],r['trim'],r['surf'])==(f['edge'],f['fin'],f['alternative'],637)]
 f['exactEvaluation']={k:q[k] for k in ('continuousAdmittedComposition','ownedFinXYZExact','nonzeroFinDistancePowerOfTwoMetres')}
print(json.dumps(a,sort_keys=True,separators=(',',':')))
