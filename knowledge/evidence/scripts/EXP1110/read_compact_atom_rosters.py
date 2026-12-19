"""Read the longer compact CMgr atom lists from their counted trailer."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

root,maps,S=map(Path,sys.argv[1:])
S=S.resolve()
sys.path.insert(0,str(S/'EXP582'))
from linked_atom_graph import CLASS,inputs,rows,u32,verify_graph


def compact_prefixes(b,graph_start):
    for trailer in (24,32):
        end=graph_start-trailer
        if end<=0 or b[end:graph_start]!=bytes(trailer):
            continue
        near=max(0,end-32768)
        for p in range(end-4,near-1,-8):
            count=(end-p-4)//8
            if u32(b,p)!=count or p<8 or u32(b,p-4)!=0:
                continue
            links=list(struct.iter_unpack('<II',b[p+4:end]))
            if any(not 0<c<65536 or not 0<q<65536 or c==q for c,q in links):
                continue
            direct={(q,c)for c,q in links}
            if len(links)!=len(direct):
                continue
            atoms={x for arc in direct for x in arc}
            for a in range(p-16,near-1,-8):
                n=(p-a-8)//8
                if u32(b,a)!=n:
                    continue
                K=list(struct.iter_unpack('<II',b[a+4:p-4]))
                keys=[key for key,_ in K]
                if len(keys)!=n or any(not 0<k<65536 for k in keys):
                    continue
                if keys!=sorted(set(keys)) or not atoms<=set(keys):
                    continue
                yield a,p,end,trailer,K,links,direct


def main():
    result=[]
    count=Counter()
    for f in inputs(root,maps):
        for sc in f['streams']:
            if sc['type']!='CMgr':
                continue
            b=sc['data']
            for m in re.finditer(re.escape(CLASS),b):
                try:
                    graph,_,_=rows(b,m.start())
                    verify_graph(graph,Counter())
                except (ValueError,IndexError,struct.error):
                    continue
                g=m.start()-8
                count['fullGraphs']+=1
                known={r[0]for r in graph}
                named={(r[0],k)for r in graph for k in r[2][1]}
                found=[]
                for a,p,z,t,K,L,edges in compact_prefixes(b,g):
                    keys={k for k,v in K}
                    inside={(u,v)for u,v in edges if u in known and v in known}
                    found.append(dict(start=a,end=z,edgeCountAt=p,trailer=t,rows=K,links=L,extraKeys=sorted(keys-known),
                                      graphKeysAbsent=sorted(known-keys),missingEdges=sorted(named-edges),
                                      extraEdges=sorted(edges-named),inducedExtra=sorted(inside-named),
                                      inducedMissing=sorted(named-inside)))
                accept=[c for c in found if not c['graphKeysAbsent']]
                count['framed']+=bool(found)
                count['ambiguousBeforeRosterCheck']+=len(found)>1
                record=dict(file=f['sha'],stream=sc['id'],code=f['version'],graph=g,knownKeys=len(known),
                            knownEdges=len(named),structuralCandidates=len(found),rosterCandidates=len(accept))
                if len(accept)!=1:
                    count['noUniqueCompactList']+=1
                    result.append(record)
                    continue
                c=accept[0]
                G={k:set()for k,v in c['rows']}
                for child,parent in c['links']:
                    G[parent].add(child)
                def reach(k):
                    seen=set()
                    left=set(G[k])
                    while left:
                        p=left.pop()
                        if p in seen:
                            continue
                        seen.add(p)
                        left.update(G[p])
                    return seen
                count['cyclicCompactLists']+=any(k in reach(k)for k in G)
                count['compactLists']+=1
                count['keys']+=len(c['rows'])
                count['edges']+=len(c['links'])
                count['extraKeys']+=len(c['extraKeys'])
                count['extraLeaves']+=sum(not G[k]for k in c['extraKeys'])
                count['identicalGraphs']+=not (c['extraKeys']or c['missingEdges']or c['inducedExtra'])
                count['properInducedSubset']+=bool(c['extraKeys']) and not (c['inducedExtra']or c['inducedMissing'])
                count['edgeDifferences']+=bool(c['inducedExtra']or c['inducedMissing'])
                C=[(a,z,z in reach(a))for a,z in c['missingEdges']]
                count['missingDetailedEdgeReachable']+=sum(yes for _,_,yes in C)
                count['missingDetailedEdgeUnreachable']+=sum(not yes for _,_,yes in C)
                record.update(c,missingEdgeReachability=C)
                result.append(record)
    print(json.dumps(dict(counts=count,rows=result),indent=1))


if __name__=='__main__':
    main()
