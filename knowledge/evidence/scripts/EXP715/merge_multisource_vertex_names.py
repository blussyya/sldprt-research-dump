"""Map the checked original multisource vertex naming rows."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,682)]
from extend import checked, merge, plan, read, write
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location('previous_atlas', BASE/'EXP710'/'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)
ATLAS_DELTAS, labelled_unknown = atlas.ATLAS_DELTAS, atlas.labelled_unknown


def main():
    out,source=map(Path,sys.argv[1:])
    wanted=defaultdict(set)
    with source.open() as stream:
        rows=json.load(stream)['rows']
    for d,i,code,a,z,q,p,j,u,t,e,w,minus,names,features,save,off,slot,planes,prior_form in rows:
        assert not prior_form and len(features)>1
        assert q+67+7==p and j==p+38 and u+minus+w==t and t+68==e
        assert save==11000 and off-e==29
        owner_ids={r[0] for r in features}
        fields=[(q,q+2,'outerShortTag'),(q+2,q+4,'componentShortTag'),
                (q+4,q+6,'componentMarker'),(p-3,p-2,'componentZeroUnknown'),
                (p-2,p,'vertexShortTag'),(p,p+8,'prefixSentinels'),
                (p+8,p+12,'topologyType'),(p+20,p+36,'prefixFourSentinels'),
                (p+36,p+38,'prefixZeroUnknown')]
        for at,width,h,word in names:
            assert h[3] in owner_ids and width in (16,20,24)
            fields.extend([(at,at+2,'namingShortTag'),(at+2,at+4,'nameContextZeroUnknown'),
                           (at+4,at+6,'nameLinkShortTag'),(at+6,at+8,'nameArchiveReferenceUnknown'),
                           (at+8,at+12,'sourceFeatureID'),(at+12,at+16,'savedSecondUnknown')])
            if width>=20:
                assert word is not None
                fields.append((at+16,at+20,'nameOrdinalUnknown'))
            if width==24:
                fields.append((at+20,at+24,'nameTrailerZeroUnknown'))
        if minus:
            fields.append((u,u+minus,'terminatorMinusOne'))
        fields.extend([(u+minus,t,'footerZeroBytesUnknown'),(t,t+2,'parentZeroWordUnknown'),
                       (t+18,t+26,'parentReleaseSentinels'),(t+30,t+34,'parentStoredRelease'),
                       (t+52,e,'parentVertexName')])
        for lo,hi,label in fields:
            wanted[d,i,None].add((lo,hi,'multisourceVertex.'+label,714,('outside','sketch.object')))
    prior = json.loads((BASE/'EXP710'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    changes,conflicts,added,refined = [],defaultdict(Counter),Counter(),Counter()
    explicit = 0
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        d = sha[:8]
        for i,(kind,size,_) in enumerate(streams):
            key = (d,i,None)
            if not (proposals:=wanted.pop(key,())):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            rows = ledger[d,i]
            for layout in deltas:
                if p:=layout.get(key):
                    rows = merge(rows,p,size)
            clip = plan(rows,proposals,conflicts)
            if clip:
                changes.append([*key,clip])
            for a,z,k,_,previous in clip:
                if previous=='outside':
                    added[k] += z-a
                else:
                    refined[k] += z-a
                explicit += (z-a)*(labelled_unknown(k)-labelled_unknown(previous))
    assert not wanted
    changes.sort(key=lambda r:r[:2])
    n = sum(added.values())
    remainder = Counter(prior['remainingBytes'])
    remainder['extracted'] -= n
    print(json.dumps(dict(deltaSHA256=write(out,changes), byLabel=added, conflicts=conflicts,
                          newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                          refinedByLabel=refined, remainingBytes=remainder,
                          extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,
                          remainingDownstreamIdData=prior['remainingDownstreamIdData'],
                          remainingCMgr=prior['remainingCMgr'],
                          remainingVisualStates=prior['remainingVisualStates'],
                          remainingExpanded=prior['remainingExpanded'],
                          remainingDisplayLists=prior['remainingDisplayLists']),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
