"""EXP-251. Map feature-box and folder ranges and refine display metadata."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
def annotations():
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp,*replace):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',*replace)])

    for sha,i,_,a,p,z,b,q,y,valid in checked(245):
        assert valid
        for x,s,t,label in ((a,p,z,'Tangent'),(b,q,y,'SecondTangent')):
            add(sha,i,x,s,'display.arrayHeader',245,'displayMetadata')
            add(sha,i,s,t,'display.'+label[0].lower()+label[1:]+'Vectors',245,'displayMetadata')

    for sha,i,_,kind,a,p,z,n,vertex_count,valid in checked(248):
        assert valid and z-p==8*n
        add(sha,i,a,p,'display.arrayHeader',248,'displayMetadata')
        add(sha,i,p,z,'display.planarCoordinates' if kind==4001 else 'display.auxPairsUnknown',248,'displayMetadata')

    for sha,i,code,kind,a,p,q,owner,z,guid in checked(249):
        assert kind in ('declared','parsed') and z-owner==2
        add(sha,i,a,p,'featureBounds.declaration' if p-a>2 else 'featureBounds.classTag',249)
        add(sha,i,p,p+4,'featureBounds.prefixWord',249)
        add(sha,i,p+4,p+28,'featureBounds.center',249)
        add(sha,i,p+28,p+36,'featureBounds.diagonal',249)
        add(sha,i,p+36,p+44,'featureBounds.prefixWordsUnknown',249)
        add(sha,i,p+44,p+46,'featureBounds.listCount',249)
        add(sha,i,p+46,q,'featureBounds.listValuesUnknown',249)
        add(sha,i,q,q+4,'featureBounds.zeroWordUnknown',249)
        if guid:
            g,h,k=guid
            assert g==q+4 and k==owner
            add(sha,i,g,h,'featureBounds.guidString',249)
            add(sha,i,h,k,'featureBounds.guidTailUnknown',249)
        else:
            assert owner==q+4
        add(sha,i,owner,z,'featureBounds.ownerTag',249)

    for sha,i,code,cls,next_class,a,p,term,x,mid,z,n in checked(250):
        add(sha,i,a,p,'featureFolder.declaration',250)
        add(sha,i,term,x,'featureFolder.nodeEndingUnknown',250)
        if cls=='moRefPlane_c':
            add(sha,i,x,z,'featureFolder.planePrefixUnknown',250)
        elif cls=='moOriginProfileFeature_c':
            add(sha,i,x,z,'featureFolder.originPrefixUnknown',250)
        elif cls in ('moHistoryFolder_c','moSelectionSetFolder_c'):
            add(sha,i,x,mid,'featureFolder.listPrefixUnknown',250)
            add(sha,i,mid,mid+2,'featureFolder.historyCount' if cls=='moHistoryFolder_c'
                else 'featureFolder.selectionSetCount',250)
            add(sha,i,mid+2,z,'featureFolder.listTailUnknown',250)
        elif cls=='moMaterialFolder_c':
            add(sha,i,x,mid,'featureFolder.materialPrefixUnknown',250)
            tail=4 if code>=6000 else 0
            add(sha,i,mid,z-tail,'featureFolder.materialName',250)
            add(sha,i,z-tail,z,'featureFolder.materialTailUnknown',250)
        elif cls=='moSolidBodyFolder_c':
            w=10 if code<10000 else 12 if code==10000 else 16
            assert z in (x+w,x+w+2)
            add(sha,i,x,x+w,'featureFolder.bodyWordsUnknown',250)
            add(sha,i,x+w,z,'featureFolder.bodyPointerTag',250)
        else:
            add(sha,i,x,z,'featureFolder.bodyWordsUnknown',250)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244)]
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
