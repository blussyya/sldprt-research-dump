import sys
from pathlib import Path
P=Path(sys.argv[1])
s=(P/'check.py').read_text()
i=s.index("K=['checkedCopiedName")
j=s.index('used=defaultdict',i)
s=s[:i]+'''K=['checkedCopiedName.nativeWord7','feature.name']
W=defaultdict(list)
for r in rank:
    h,i,c,a,z,l,rr,n,k=r
    if c in (11000,15000) and k=='Config-N-ResolvedFeatures':
        W[h,i].append((c,a,z,n,l,rr))
'''+s[j:]
i=s.index('NET={')
s=s[:i]+'''for h,i,j,rs in load(S/'EXP2351/ledger.json')['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rs)
P=[r for r in load(Path(sys.argv[4])/'original.json')['rows'] if r['source']]
E={(r['h'],r['i'],r['at']) for r in P}
for h,i,a,b,*_ in load(Path(sys.argv[4])/'proposal.json'):
    used[h,i].append((a,b))
'''+s[i:]
i=s.index('        if mode==\'original\':\n            assert all')
j=s.index('        F={}',i)
s=s[:i]+'''        if mode=='original':
            assert all(c==cc and len(b)==nn for cc,_,_,nn,_,_ in J)
        if c not in (11000,15000):continue
        tot['versionEligibleStreams']+=1
'''+s[j:]
i=s.index('            if mode==\'original\':\n                K0=')
s=s[:i]+'''            if (h,i,q) in E:
                tot['excludedDiscovery']+=1
                continue
            fl=[(a,z,l,r) for _,a,z,_,l,r in J if a<=q and q+8<=z]
            able=[k for k,rr in F.items() if k in {q+x for x in rights} and rr[-1]]
            key=struct.unpack_from('<II',b,q)
            own=[(k,rr[0][-1],sorted(rr[-1])) for k,rr in F.items() if k<q and (rr[0][-1],rr[2])==key and rr[-1]]
            shifted=[sum((rr[0][-1],rr[2])==struct.unpack_from('<II',b,q+dd) and bool(rr[-1]) for rr in F.values()) for dd in sh]
            reason=[]
            if any(x<q+8 and q<y for x,y in used[h,i]):reason.append('priorSparse')
            if len(fl)!=1:reason.append('noOnePinnedGap')
            if not able:reason.append('noTypedRightAtExactOffset')
            elif len(able)!=1 or len(fl)!=1 or fl[0][1]!=able[0] or fl[0][-1]!='feature.name':
                reason.append('notPinnedNamedRight')
            if any(q+dz+d1 in F and F[q+dz+d1][-1] for dz in rights for d1 in sh):
                reason.append('displacedRight')
            if len(own)!=1 or own[0][-1]!=['Plane']:reason.append('noUniqueEarlierTypedPlaneKey')
            if any(shifted) or any(guard(b,c,q+dd) for dd in sh):reason.append('displacedControl')
            if len(fl)==1 and fl[0][2:]==tuple(K):reason.append('sameFlankFamily')
            row=dict(h=h,i=i,cfg=cfg,c=c,at=q,digest=sha256(b).hexdigest(),flanks=fl,right=able,source=own,shift=shifted,reason=reason)
            row['otherSameSecond'] = sum(rr[2]==key[1] and bool(rr[-1]) for rr in F.values()) - len(own)
            proof.append(row)
            if not reason:
                a,z,l,r=fl[0]
                out.extend([[h,i,q,q+4,'shortPlanePrelude.referencedPlaneFeatureIdLE32','outside',a,z,l,r,row['digest']],
                            [h,i,q+4,q+8,'shortPlanePrelude.referencedPlaneSavedSecondLE32','outside',a,z,l,r,row['digest']]])
            tot.update(reason if reason else ['strictPositive'])
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,proposal=sorted(out),rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['at']))),sort_keys=True,separators=(',',':')))
'''
# The generated reader's rank scope is limited to the two observed variants.
s=s.replace("if mode=='original' and not J:continue","if mode=='original' and not J:continue")
print(s,end='')
