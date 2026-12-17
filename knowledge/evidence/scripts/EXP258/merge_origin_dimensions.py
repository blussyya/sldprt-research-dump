"""EXP-258. Map the Origin placements and displayed-dimension settings."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP200'))
from extend import checked,merge,plan,read,write
sys.path.insert(0,str(BASE/'EXP199'))
from source_refs import body_width


def annotations():
    out=defaultdict(list)

    def add(sha,i,a,z,label,exp,*replace):
        assert a<=z
        if a<z:
            out[sha[:8],i,None].append([a,z,label,exp,('outside',*replace)])

    for sha,i,code,a,z,start,xy,ref,base,end,after,kind,ident,rot,repeat in checked(256):
        add(sha,i,z,start,'originSketch.sketchDeclaration',256)
        add(sha,i,start,start+2,'originSketch.pointCount',256)
        add(sha,i,start+2,start+10,'originSketch.pointPrefixUnknown',256)
        add(sha,i,start+10,start+14,'originSketch.pointId',256)
        add(sha,i,start+14,start+49,'originSketch.pointAttributesUnknown',256)
        add(sha,i,start+49,start+51,'originSketch.pointExternalTag',256)
        add(sha,i,start+51,xy,'originSketch.pointAttributeTailUnknown',256)
        add(sha,i,xy,xy+16,'originSketch.pointXY',256)
        add(sha,i,xy+16,xy+18,'originSketch.pointFlagsUnknown',256)
        add(sha,i,xy+18,xy+20,'originSketch.pointUseCount',256)
        add(sha,i,xy+20,xy+24,'originSketch.pointHandleTags',256)
        add(sha,i,xy+24,xy+26,'originSketch.pointCenterUses',256)
        add(sha,i,xy+26,xy+30,'originSketch.pointSentinel',256)
        add(sha,i,ref,base-2,'originSketch.planeClassTag',256)
        add(sha,i,base-2,base,'originSketch.componentClassTag',256)
        k=base+body_width(code)
        add(sha,i,base,k,'originSketch.componentBodyUnknown',256)
        add(sha,i,k,k+4,'originSketch.planeId',256)
        add(sha,i,k+4,k+14,'originSketch.planePrefixUnknown',256)
        add(sha,i,k+14,k+15,'originSketch.planeMatrixFlag',256)
        t=k+15+72*rot
        add(sha,i,k+15,t,'originSketch.planeMatrix',256)
        add(sha,i,t,t+24,'originSketch.planeTranslation',256)
        add(sha,i,t+24,t+32,'originSketch.planeScale',256)
        add(sha,i,t+32,end,'originSketch.planeTailUnknown',256)
        add(sha,i,end,end+4,'originSketch.footerSentinel',256)
        add(sha,i,end+4,end+8,'originSketch.footerZeroUnknown',256)
        add(sha,i,end+8,end+12,'originSketch.footerCodeUnknown',256)
        add(sha,i,end+12,after,'originSketch.footerTailUnknown',256)

    for sha,i,code,a,z,p,q,v,h,t,family,handle,n in checked(257):
        assert v-q==4*n and q-p==4 and p-z==151
        add(sha,i,a,z,'displayDimension.declaration',257)
        add(sha,i,z,p,'displayDimension.settingsPrefixUnknown',257)
        add(sha,i,p,q,'displayDimension.viewCount',257)
        add(sha,i,q,v,'displayDimension.viewIds',257)
        add(sha,i,v,h,'displayDimension.settingsTailUnknown',257)
        add(sha,i,h,t,'displayDimension.handleDeclaration',257)
    return out


def main(out):
    atlas=read(186,'atlas')
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    stack=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in (194,200,205,209,212,215,217,220,223,227,229,233,235,238,241,244,251,255)]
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
