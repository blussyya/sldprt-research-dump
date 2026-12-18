"""EXP-800. Read complete relation tables immediately before an independent display boundary."""
from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'EXP799'),str(BASE/'EXP530')]
from coverage import ATLAS_DELTAS,merge,read,checked
from extended_sketch_dimensions import arrays,dim,inputs,recover,u16,u32
M=bytes.fromhex('feff0000');N=bytes.fromhex('ffffffff')
BAR=1e-9

def relation(b,p,c,ar,base):
    assert b[p+8:p+12]==N,'prefix sentinel'
    opts=[]
    for off in (26,28,29):
        k=u32(b,p+off);w=u16(b,p+off+4);q=p+off+(16 if off==26 else 14)
        if 1<=k<=100 and 1<=w<=32 and b[q-4:q] in (M,bytes(4)):
            opts.append((k,w,q,off))
    assert len(opts)==1,'dispatch header'
    k,w,q,off=opts[0]
    if base:assert w==2,'fixed dispatch control'
    H=[]
    for j in range(ar):
        t=u16(b,q); assert 0x8000<=t<=0xffff,'handle tag'
        tag_at=q;q+=2
        if t==65535:
            v,n=struct.unpack_from('<HH',b,q)
            assert v==1 and 0<n<=64
            q+=4+n
        s,cp,tail=struct.unpack_from('<HII',b,q)
        assert tail==0 and (cp==0xffffffff or cp<65536),'handle trailer'
        H.append((tag_at,t,s,cp,q))
        q+=10
    return q+{1:0,2:40,3:6}[ar],k,w,H,off

def read_groups(b,p,c,z,base=False):
    G=[]
    for ar in (1,2,3):
        start=p;n=u16(b,p);p+=2
        assert n<400,'count'
        rows=[]
        for j in range(n):
            e,k,w,h,off=relation(b,p,c,ar,base)
            assert e<=z-14,'record beyond fixed trailer'
            rows.append([p,e,k,w,h,off]);p=e
        G.append([start,p,rows])
    assert any(e>p+2 for p,e,_ in G),'empty table'
    assert p+14==z,'next display boundary'
    assert b[p:p+10]==bytes(10) and 0x8000<=u16(b,p+10)<0xffff and 0<u16(b,p+12)<=256,'display list header'
    return G

def shapes(b,sketch,G):
    _,_,P,L,A,_=sketch
    Y=tuple(struct.unpack_from('<dd',b,p[3]+2) for p in P)
    Ll=[tuple(struct.unpack_from('<HH',b,p[3])) for p in L]
    Aa=[(u16(b,p[2]),tuple(struct.unpack_from('<HH',b,p[3]))) for p in A]
    stop=Counter()
    def ep(s):
        if 0<=s<len(Ll) and max(Ll[s])<len(Y):
            return Ll[s]
    def circ(s):
        if 0<=s<len(Aa) and max(Aa[s][0],*Aa[s][1])<len(Y):
            return Aa[s]
    def site(p,l):
        a,z=l; (x,y),(u,v)=Y[a],Y[z];X,Z=Y[p]
        d=math.hypot(u-x,v-y)
        return abs((u-x)*(Z-y)-(v-y)*(X-x))/d if d>BAR else math.inf
    for ar,(_,_,rows) in enumerate(G,1):
        for lo,hi,k,w,H,off in rows:
            S=[h[2] for h in H]
            if ar==1 and k in (4,5):
                v=S[0];axis=1 if k==4 else 0
                for dx,key in ((0,'axis'),(1,'axisShiftPlus'),(-1,'axisShiftMinus')):
                    if not (L:=ep(v+dx)):continue
                    p,q=L
                    if math.dist(Y[p],Y[q])<=BAR:continue
                    stop[key+'Tested']+=1
                    if abs(Y[p][axis]-Y[q][axis])<=BAR:
                        stop[key+'Matched']+=1
            if ar==2 and k==6:
                for a,l in ((S[0],S[1]),(S[1],S[0])):
                    C= circ(a)
                    L=ep(l)
                    if C and L:
                        stop['tangentTested']+=1
                        cn,ends=C
                        if len(set(ends)&set(L))==1 and abs(site(cn,L)-math.dist(Y[cn],Y[ends[0]]))<=BAR:
                            stop['tangentMatched']+=1
            if ar==3 and k==13:
                a,z,r=S
                V,W=ep(a),ep(z)
                if V and W and r<len(Y):
                    stop['intersectionTested']+=1
                    if r not in (*V,*W) and max(site(r,V),site(r,W))<=BAR:
                        stop['intersectionMatched']+=1
    return stop

def witness(d,c,i,start,b,S,G):
    check={('0739c559',688335),('4803f393',603279)}
    if (d,start) not in check:
        return []
    assert S is not None
    Y=[struct.unpack_from('<2d',b,p[3]+2) for p in S[2]]
    L=[struct.unpack_from('<HH',b,l[3]) for l in S[3]]
    A=[(u16(b,l[2]),struct.unpack_from('<HH',b,l[3])) for l in S[4]]
    def dist(pt,l):
        x,y=(Y[k] for k in L[l])
        u,v=(s-t for s,t in zip(y,x))
        a,b=(s-t for s,t in zip(Y[pt],x))
        return abs(u*b-v*a)/math.hypot(u,v)
    R=[]
    for p,q,k,w,H,_ in G[1][2]:
        if w==2:
            continue
        a,z=[h[2] for h in H]
        if k==6 and w==6:
            centre,ends=A[z]
            radius=math.dist(Y[centre],Y[ends[0]])
            e=abs(dist(centre,a)-radius)
            cs=[abs(dist(centre,a+shift)-radius) for shift in (-1,1) if 0<=a+shift<len(L)]
            assert e<=BAR and len(set(ends)&set(L[a]))==1 and cs and min(cs)>BAR
            mode='tangent'
        elif k==12 and w==3:
            e=dist(a,z)
            cs=[dist(a+shift,z) for shift in (-1,1)]
            assert e<=BAR and min(cs)>BAR
            mode='pointOnLine'
        else:
            assert k==9 and w==3
            e=math.dist(Y[a],Y[z])
            assert e>BAR
            mode='notCoincident'
            cs=[]
        R.append([d,c,i,p,k,w,mode,e,cs])
    return R

def ranges(d,i,a,z,G):
    F=[]
    def add(x,y,k):
        if x<y:
            F.append([d,i,x,y,'embeddedRelation.'+k])
    add(a,a+32,'leadUnknown')
    for start,stop,rows in G:
        add(start,start+2,'count')
        for p,q,k,w,H,off in rows:
            add(p,p+8,'prefixUnknown')
            add(p+8,p+12,'prefixSentinel')
            add(p+12,p+off,'headerUnknown')
            add(p+off,p+off+4,'kind')
            add(p+off+4,p+off+6,'dispatchWord')
            tag=H[0][0]
            add(p+off+6,tag-4,'dispatchTailUnknown')
            add(tag-4,tag,'handleGateWord')
            for h,t,s,companion,slot in H:
                add(h,slot,'handleClass')
                add(slot,slot+2,'handleSlot')
                add(slot+2,slot+6,'handleSentinel' if companion==0xffffffff else 'handleCompanionUnknown')
                add(slot+6,slot+10,'handleTailUnknown')
            last=H[-1][4]+10
            add(last,q,'bodyTailUnknown')
    add(z-14,z-4,'listTrailerUnknown')
    add(z-4,z-2,'nextListTag')
    add(z-2,z,'nextListWordUnknown')
    assert all(x[3]==y[2] for x,y in zip(F,F[1:]))
    assert F[0][2]==a and F[-1][3]==z
    return F

def main(root,maps,dest):
    F=read(186,'atlas')
    L={(d,i):r for d,i,r in read(186,'ledger')}
    P=defaultdict(list)
    for n in ATLAS_DELTAS:
        for d,i,j,r in checked(n,'delta'):
            if j is None:P[d,i].append(r)
    T={}
    for sha,(code,_,_,_,streams) in F.items():
        d=sha[:8]
        for i,(kind,n,_) in enumerate(streams):
            if kind!='Config-N-ResolvedFeatures':continue
            mp=L[d,i]
            for delta in P[d,i]:mp=merge(mp,delta,n)
            Q=[]
            for j,((a,z,k,*_),(_,_,after,*_)) in enumerate(zip(mp,mp[1:])):
                if k!='outside' or z-a<60:continue
                if 'display' not in after.lower() or not after.lower().endswith('tag'):continue
                if j==0:continue
                Q.append((a,z,mp[j-1][2],after))
            if Q:T[d,i]=Q
    size=Counter();codes=defaultdict(Counter);failed=Counter();out=[];fields=[];witnesses=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            b,i=s['data'],s['id']
            if (d,i) not in T:continue
            Q=T.pop((d,i))
            A=list(arrays(b,c));V,_=recover(b,c,A);A=sorted(A+[r[0] for r in V])
            for a,z,before,after in Q:
                if b[a:a+32]!=bytes(32):continue
                size['zeroPrefixTested']+=1
                try:G=read_groups(b,a+32,c,z)
                except (AssertionError,ValueError,struct.error,IndexError) as e:
                    failed[c,str(e)]+=1
                    continue
                wrong=0
                for shift in (30,34):
                    try:read_groups(b,a+shift,c,z)
                    except (AssertionError,ValueError,struct.error,IndexError):wrong+=1
                assert wrong==2
                try:read_groups(b,a+32,c,z,True);strict=True
                except (AssertionError,ValueError,struct.error,IndexError):strict=False
                S=max((x for x in A if x[1]<a),key=lambda r:r[1],default=None)
                exact=shapes(b,S,G) if S and a-S[1]<50000 else Counter()
                g=codes[c];g['tables']+=1;g['bytes']+=z-a;g['notFixedTwo']+=not strict
                g['relations']+=sum(len(rs) for _,_,rs in G)
                g.update(exact)
                geom=witness(d,c,i,a,b,S,G)
                witnesses.extend(geom)
                if geom:
                    g['nonTwoWitnesses']+=len(geom)
                fields.extend(ranges(d,i,a,z,G))
                out.append([d,c,i,a,z,before,after,strict,[len(rs) for _,_,rs in G],exact,G])
    assert not T
    totals=sum(codes.values(),Counter())
    totals['distinctParts']=len({r[0] for r in out})
    assert len(witnesses)==4 and totals['bytes']==56656
    dest.write_text(json.dumps(dict(totals=totals,byCode=codes,failed=[[c,k,n] for (c,k),n in failed.items()],
                               scan=size,rows=out,fields=sorted(fields),witnesses=witnesses),
                               indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
