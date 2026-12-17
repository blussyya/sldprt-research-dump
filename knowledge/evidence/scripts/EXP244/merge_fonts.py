"""EXP-244. Map line-font lists and expanded display settings."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
def annotations():
    out=defaultdict(list)

    def add(sha,i,j,a,z,label,exp,replace=()):
        assert a<=z
        if a<z:
            out[sha[:8],i,j].append([a,z,label,exp,('outside',*replace)])

    def fonts(sha,i,j,a,q,z,w,rows,exp):
        add(sha,i,j,a,q,'displayFont.managerDeclaration',exp)
        add(sha,i,j,q,q+2,'displayFont.count',exp)
        assert len(rows) and rows[-1][4]==z
        for n,(x,t,p,y,end) in enumerate(rows):
            assert end-y==w
            add(sha,i,j,x,t,'displayFont.useKey',exp)
            add(sha,i,j,t,p,'displayFont.entryDeclaration' if n==0 else 'displayFont.entryReference',exp)
            add(sha,i,j,p,y,'displayFont.styleKey',exp)
            if w==8:
                add(sha,i,j,y,y+2,'displayFont.suffixCodeUnknown',exp)
                add(sha,i,j,y+2,y+6,'displayFont.suffixMinusOne',exp)
                add(sha,i,j,y+6,end,'displayFont.suffixFlagUnknown',exp)
            else:
                add(sha,i,j,y,end,'displayFont.suffixUnknown',exp)

    for sha,i,a,q,z,w,rows in checked(242):
        fonts(sha,i,None,a,q,z,w,rows,242)

    for sha,i,j,kind,*body in checked(243):
        if kind=='lineFonts':
            fonts(sha,i,j,*body,243)
        elif kind=='lights':
            start,a,rows=body
            add(sha,i,j,start,a,'light.count',243)
            for a,p,q,z,stop,k in rows:
                add(sha,i,j,a,p,'light.classTag',243)
                add(sha,i,j,p,p+24,'light.intensityValues',243)
                add(sha,i,j,p+24,p+28,'light.colorWord',243)
                add(sha,i,j,p+28,p+44,'light.prefixWordsUnknown',243)
                add(sha,i,j,p+44,q,'light.primaryName',243)
                add(sha,i,j,q,z,'light.secondaryName',243)
                add(sha,i,j,z,stop,'light.tailUnknown',243)
        elif kind=='bodyProperty':
            a,seq,p,z,fields=body
            add(sha,i,j,a,seq[0][0],'bodyProperty.declaration',243)
            for k,(x,q,w) in enumerate(seq):
                if k:
                    add(sha,i,j,x-2,x,'bodyProperty.classReference',243)
                add(sha,i,j,x,q,'bodyProperty.prefixWordsUnknown',243)
                add(sha,i,j,q,w,'bodyProperty.nextOrdinal',243)
            add(sha,i,j,p,z,'bodyProperty.nameCString',243)
            if fields is not None:
                a,q,x,w,t,end=fields
                add(sha,i,j,z,q,'bodyProperty.appearanceSelectionUnknown',243)
                add(sha,i,j,q,x,'bodyProperty.appearanceTag',243)
                add(sha,i,j,x,x+12,'bodyProperty.appearanceWordsUnknown',243)
                add(sha,i,j,x+12,t,'bodyProperty.appearanceNames',243)
                add(sha,i,j,t,end,'bodyProperty.appearanceValuesUnknown',243)
        else:
            raise AssertionError(kind)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241)]
    wanted=annotations()
    conflicts=defaultdict(Counter)
    result=[]
    left=defaultdict(Counter)
    named=Counter()
    added=defaultdict(Counter)
    totals=Counter(files=len(atlas),streams=len(ledger))

    def layer(sha,i,j,k,n,initial):
        key=(sha[:8],i,j)
        prior=initial
        for old in stack:
            prior=merge(prior,old.pop(key,[]),n)
        edit=plan(prior,wanted.pop(key,[]),conflicts)
        if edit:
            result.append([*key,edit])
        kind='extracted' if j is None else 'expanded'
        for a,z,label,exp,old_label in edit:
            added[exp][kind if old_label=='outside' else old_label]+=z-a
        for a,z,label,*_ in merge(prior,edit,n):
            if label=='outside':
                left[kind][k]+=z-a
            if label.lower().endswith('unknown') or label=='sketch.object':
                named[label]+=z-a
        totals[kind]+=n

    for sha,(_,_,size,_,streams) in atlas.items():
        totals['physical']+=size
        for i,(kind,n,parts) in enumerate(streams):
            layer(sha,i,None,kind,n,ledger[sha[:8],i])
            for j,part in enumerate(parts):
                layer(sha,i,j,kind,part[4],part[-1])
    assert not wanted and all(not old for old in stack)
    result.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
