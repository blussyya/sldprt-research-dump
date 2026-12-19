"""Keep offsets, typed declarations and test results, not copied archive words."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys


def load(path):
    b=path.read_bytes()
    return json.loads(lzma.decompress(b) if path.suffix=='.xz' else b)


def write(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')


def main(source,redacted,selection,proposals):
    raw=load(source)
    safe=[]
    table=Counter()
    targets=None if selection.name=='-' else {(h,i,a,z):c for h,c,i,a,z in load(selection)}
    changes=[]
    for h,i,c,a,z,p,q,cl,tag,small,footer,sentinel,same,strict,v,left,right in raw['rows']:
        flags=[[j,bool(x),bool(y),x==y and x!=0] for j,x,y in v]
        for j,have_x,have_y,copies in flags:
            table[j]+=copies
        # The archived key values and the numeric short-tag values can be recovered from the fixtures.
        safe.append([h,i,c,a,z,p,q,cl,footer,sentinel,same,strict,flags])
        if targets is None:
            continue
        assert targets.pop((h,i,a,z))==c
        spans=[]

        def add(x,y,label):
            if x<y:
                spans.append([x,y,'visualContinuation.'+label])

        add(p,p+12,'tripletFieldsUnknown')
        add(p+12,p+16,'tripletFollowerWordsUnknown')
        add(p+16,q,'componentClassDeclaration' if cl else 'componentShortTagUnknown')
        add(q,q+2,'baseTagUnknown')
        add(q+2,q+9,'componentPrefixFieldsUnknown')
        add(q+9,q+17,'pairedWordsUnknown')
        if sentinel is not None:
            add(q+17,sentinel,'componentBodyUnknown')
            add(sentinel,sentinel+16,'allOnesEndMarkerUnknown')
            add(sentinel+16,z-2,'componentSuffixUnknown')
        else:
            add(q+17,z-2,'componentBodyUnknown')
        add(z-2,z,'copiedTopologyShortTag' if same else 'topologyShortTagUnknown')
        cursor=p
        for x,y,label in spans:
            assert cursor==x<y<=z
            cursor=y
        assert cursor==z
        changes.append([h,i,c,a,z,spans])
    raw['rows']=safe
    raw['literalAnchors']=[(h,i,c,p,z,q,cl) for h,i,c,p,z,q,cl,_,_ in raw['literalAnchors']]
    raw['nonzeroEqualPairsByShift']=table
    write(redacted,raw)
    if targets is None:
        return
    labels=Counter()
    for h,i,c,a,z,ss in changes:
        for x,y,label in ss:
            labels[label]+=y-x
    totals=dict(newBytes=sum(labels.values()),
                explicitlyUnknownBytes=sum(n for l,n in labels.items() if l.endswith('Unknown')),
                streams=len({(h,i) for h,i,*_ in changes}),
                acceptedGaps=len(changes),
                gapsFullyCovered=sum(a==spans[0][0]for h,i,c,a,z,spans in changes),
                unacceptedGaps=len(targets),
                bytesStillOutside=raw['totals']['inputBytes']-sum(labels.values()))
    write(proposals,dict(totals=totals,labels=labels,rows=changes))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
