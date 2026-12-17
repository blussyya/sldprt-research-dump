"""EXP-200. Apply new parameter, appearance and source reference spans."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP194'))
from join import merge, read, write


def checked(n,key='ranges'):
    p=BASE/f'EXP{n}'
    if key=='delta':
        body=lzma.decompress((p/'delta.json.xz').read_bytes())
    else:
        body=gzip.decompress((p/(key+'.json.gz')).read_bytes())
    counts=json.loads((p/'counts.json').read_text())
    assert hashlib.sha256(body).hexdigest()==counts[key+'SHA256']
    return json.loads(body)


def annotations(atlas):
    out=defaultdict(list)

    def add(d,i,j,a,z,label,exp,allowed=('outside',)):
        assert a<=z
        if a!=z:
            out[d,i,j].append((a,z,label,exp,allowed))

    for sha,i,rs in checked(195):
        d=sha[:8]
        for a,q,p,n in rs:
            add(d,i,None,a,q,'parameter.nameNode',195)
            add(d,i,None,q,q+12,'parameter.header',195)
            add(d,i,None,q+12,p,'parameter.headerTailUnknown',195)
            if n:
                add(d,i,None,p,p+n,'parameter.'+('scalarF64' if n==8 else 'scalarU32'),195)
    for sha,i,_,a,z,data,tail,ref,tags,suffix,points in checked(197):
        assert z>=a+12
        add(sha[:8],i,None,z-12,z-2,'ellipse.slots',197)
        add(sha[:8],i,None,z-2,z,'ellipse.tailWordUnknown',197)
    for sha,i,kind,a,p,q,z,*_ in checked(198):
        j=None
        if kind=='VisualStates__ZLB':
            _,_,_,_,streams=atlas[sha]
            parts=streams[i][2]
            j,=[x for x,pt in enumerate(parts) if pt[4]>0]
        d=sha[:8]
        add(d,i,j,a,p,'appearance.declaration',198)
        add(d,i,j,p,p+12,'appearance.prefixWordsUnknown',198)
        add(d,i,j,p+12,q,'appearance.nameAndMaterial',198)
        add(d,i,j,q,z,'appearance.bodyUnknown',198)
    for sha,i,p,q,a,start,end,z,ident,idx,*_ in checked(199):
        d=sha[:8]
        allowed=('sketch.object','recovered.externalUnknown','outside')
        add(d,i,None,q,q+2,'external.componentWord',199,allowed)
        add(d,i,None,q+2,a,'external.componentBodyUnknown',199,allowed)
        add(d,i,None,a,a+4,'external.sourceFeatureId',199,allowed)
        add(d,i,None,a+4,start,'external.sourceWordUnknown',199,allowed)
        add(d,i,None,start,end,'external.handleTag',199,allowed)
        add(d,i,None,end,end+2,'external.sourceSlot',199,allowed)
        add(d,i,None,end+2,end+6,'external.signedSentinel',199,allowed)
        add(d,i,None,end+6,z,'external.handleTailUnknown',199,allowed)
    return out


def plan(existing, requested, conflicts):
    # Earlier fields take priority. Keep any overlaps visible in the counts.
    candidates=iter(sorted(requested))
    active=next(candidates,None)
    patch=[]
    for a,z,prior,*_ in existing:
        while active and active[0]<z:
            p,q,label,exp,allowed=active
            assert a<=p<q
            b=min(q,z)
            if prior in allowed:
                patch.append([p,b,label,exp,prior])
            else:
                conflicts[exp][prior]+=b-p
            active=(b,q,label,exp,allowed) if q>z else next(candidates,None)
    assert not active
    return patch


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    old={(d,i,j):rows for d,i,j,rows in checked(194,'delta')}
    wanted=annotations(atlas)
    conflicts=defaultdict(Counter)
    result=[]
    left=defaultdict(Counter)
    named=Counter()
    added=defaultdict(Counter)
    totals=Counter(files=len(atlas),streams=len(ledger))

    def layer(sha,i,j,k,n,initial):
        key=(sha[:8],i,j)
        prior=merge(initial,old.pop(key,[]),n)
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
    assert not wanted and not old
    result.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(totals=totals,added=added,overlap=conflicts,remaining=left,
                          remainingBytes={k:sum(c.values()) for k,c in left.items()},
                          namedUnknownBytes=named,deltaSHA256=write(out,result)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
