import json,sys
src=json.load(open(sys.argv[1]))['rows'];p=json.load(open(sys.argv[2]))
candidates=[r for r in p if 'hits' in r]
hit=[r for r in candidates if r['hits']]
def strong(r):
    return (r['following'] and not r['sameLeftRight'] and not r['rightHits'] and not any(r['controls'])
            and not r['wider'] and not r['competitors'] and
            len({tuple(q[:3]) for _,_,group in r['hits'] for q in group})==1)
print(json.dumps(dict(inputRows=len(src),boundedRows=len(p),files=len({x['h'] for x in p}),
  versions=sorted({x['c'] for x in p}),bytes=sum(x['width'] for x in p),
  anchorPass=sum(x['guard'] for x in p),shortGuardPass=sum(x['guard'] and x['width'] in (8,12,16,20) for x in p),
  numericCandidate=len(candidates),nativeReadable=sum(x.get('states',0)>0 for x in candidates),
  namedPreceding=sum(x['namedStates']>0 for x in candidates),candidateLocalDocument=sum(x['localDocument'] for x in candidates),
  exactLeftSuffix=len(hit),alsoRight=sum(bool(x['rightHits']) for x in hit),sameLeftRight=sum(x['sameLeftRight'] for x in hit),
  widerLeft=sum(bool(x['wider']) for x in hit),precedingCompetitor=sum(bool(x['competitors']) for x in hit),
  anyShift=sum(any(x['controls']) for x in hit),strong=len([x for x in hit if strong(x)]),
  exactCodes=sorted({x['c'] for x in hit})),sort_keys=True))
