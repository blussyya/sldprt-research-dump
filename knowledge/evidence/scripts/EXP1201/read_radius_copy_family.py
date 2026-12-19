"""Check counted radius wrappers before literal typed radius parameters."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json,math,re,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,195,458)]
from arrays import inputs
from named_scalars import generic
from parameters import CONFIG,candidates,features_tag,keyword

def tag(label):
    return struct.pack('<3H',65535,1,len(label))+label.encode()
ITEM=tag('edgeRadiusObject_c')
RAD=tag('ThreeDRadiusDim_c')
VIEW=tag('moDisplayRadialDim_c')
TEXT=tag('moLengthParameter_c')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
U16=struct.Struct('<H')
U32=struct.Struct('<I')
D=struct.Struct('<d')
SHIFTS=(-4,-2,2,4)

def main(root,maps):
    versions=defaultdict(Counter)
    widths=Counter(); hits=[]; intervals=Counter(); shapes=Counter()
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version'];r=versions[c]
        all_s={s['type']:s for s in f['streams']}
        key=all_s.get('KeyWords',all_s.get('KeyWords__ZLB'))
        if key is None:continue
        try:fs,_=keyword(key)
        except BAD:continue
        for s in f['streams']:
            m=CONFIG.fullmatch(s['name']);b=s['data'];i=s['id']
            if not m or ITEM not in b:continue
            try:
                node=features_tag(b)
                F=sorted((a,j,fs[j,n])for a,_,j,n in candidates(b,node)if(j,n)in fs)
                names={a:(p,k,label,typ)for a,p,k,label,typ in generic(b,node,c)}
            except BAD:continue
            fpos=[a for a,*_ in F]
            Ds=[x.span() for x in re.compile(re.escape(RAD)).finditer(b)]
            parsed=[]
            for a,k in Ds:
                mode,=U32.unpack_from(b,k)
                if mode!=1:continue
                form='short';nameAt=k+6
                if b[k+4:k+4+len(TEXT)]==TEXT:
                    form='literal';nameAt=k+4+len(TEXT)
                if nameAt not in names:continue
                z,v,n,t=names[nameAt]
                v=z+(14 if c<6000 else 18 if c<10000 else 22)
                if v+8>len(b) or c<10000 and b[z+12:v]!=bytes(v-z-12):continue
                q,=D.unpack_from(b,v)
                if math.isfinite(q)and 1e-8<q<10:parsed.append((a,k,v,form,t))
            for x in re.compile(re.escape(ITEM)).finditer(b):
                a,k=x.span();r['radiusObjectLiteral']+=1
                if a<4 or k+2>len(b):continue
                Lt,n=struct.unpack_from('<2H',b,a-4)
                if not 0x8000<Lt<0xffff or not 0<n<200:continue
                r['countedCandidate']+=1
                j=bisect_left(fpos,a)-1
                q=F[j]if j>=0 else None
                if not q:continue
                right=F[j+1][0] if j+1<len(F)else len(b)
                which='literal' if b[k:k+len(VIEW)]==VIEW else 'short'if 0x8000<U16.unpack_from(b,k)[0]<0xffff else 'other'
                v=k+(len(VIEW)if which=='literal'else 2)
                words=[(p,z,o,f,t)for p,z,o,f,t in parsed if k<=p<min(k+650,right)]
                r['typedCandidates']+=bool(words)
                if len(words)!=1:continue
                p,z,o,form,ty=words[0]
                if p<v:continue
                patterns=[y for y in range(o+8,min(right,p+900,len(b))-7)if b[y:y+8]==b[o:o+8]]
                matches={y-o for y in patterns}
                starts=[y for y in matches if y+234 in matches and y+258 in matches]
                r['oneTypedRadius']+=1
                if len(starts)!=1 or n!=1:
                    r['noUniqueRadiusGroup']+=1
                    continue
                first,=starts
                if first not in (205,207,277,279,366,386):
                    r['otherFirstCopy']+=1
                    continue
                offsets=[first,first+234,first+258]
                r['checked']+=1
                r['shiftedCopyGroup']+=sum(all(y+j in matches for y in offsets)for j in SHIFTS)
                r['individualShiftedCopies']+=sum(y+j in matches for y in offsets for j in SHIFTS)
                for dist in matches: intervals[c,dist]+=1
                widths[c,which,p-v,n]+=1
                shapes[c,first]+=1
                hits.append([h,i,c,a,k,q[1],q[2],n,which,p,z,o,form,offsets])
    print(json.dumps(dict(counts=sum(versions.values(),Counter()),versions=versions,
                          copyGroups=[[*k,v]for k,v in sorted(shapes.items())],
                          widths=[[*k,v]for k,v in sorted(widths.items())],
                          commonCopies=[[*k,v]for k,v in intervals.most_common(100)],rows=sorted(hits)),
                     sort_keys=True,indent=1))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
