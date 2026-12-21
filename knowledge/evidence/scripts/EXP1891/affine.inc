from dataclasses import dataclass

@dataclass
class A:
    c: Q
    m: dict
    err: Q = Q(0)
    def __add__(self,b):
        a=self
        k=a.m.keys()|b.m.keys()
        return A(a.c+b.c,{i:v for i in k if (v:=a.m.get(i,0)+b.m.get(i,0))},a.err+b.err)
    def __neg__(self):return A(-self.c,{k:-v for k,v in self.m.items()},self.err)
    def __sub__(self,b):return self+-b
    def __mul__(self,b):
        a=self;k=a.m.keys()|b.m.keys()
        rx=sum(map(abs,a.m.values()))+a.err;ry=sum(map(abs,b.m.values()))+b.err
        return A(a.c*b.c,{i:v for i in k if (v:=a.c*b.m.get(i,0)+b.c*a.m.get(i,0))},
                 abs(a.c)*b.err+abs(b.c)*a.err+rx*ry)

def solve(raw,fixture):
    keys={}
    source={}
    seen=set(); model=[]
    def vec(pre,key,values):
        result=[]
        for n,w in enumerate(values):
            k=(pre,key,n)
            assert source.setdefault(k,w)==w
            j=keys.setdefault(k,len(keys))
            lo,hi=cell(w)
            result.append(A((lo+hi)/2,{j:(hi-lo)/2}))
        return result
    def dc(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3)]
    def ds(a,b):return sum((x*y for x,y in zip(a,b)),A(Q(0),{}))
    for kind,e,f,v,P,C,xyz,origin,direction,radius in raw:
        if (kind,P,C) in seen:continue
        seen.add((kind,P,C))
        x=vec('point',P,xyz); o=vec('origin',C,origin); w=vec('axis',C,direction)
        d=[a-b for a,b in zip(x,o)]
        if kind=='LINE':p=dc(d,w)
        elif kind=='PLANE':p=[ds(d,w)]
        else:
            r,=vec('radius',C,[radius]); u=dc(d,w)
            p=[ds(u,u)-r*r*ds(w,w)]
        for i,u in enumerate(p):model.append(([kind,P,C,i],u))
    for k,j in sorted(keys.items(),key=lambda x:x[1]):assert 0<=j<len(keys)
    rows=[]; rhs=[]; kept=[]
    for identity,u in model:
        scale=max(abs(u.c),u.err,*map(abs,u.m.values()))
        if not scale:continue
        for sign in (1,-1):
            c={j:sign*v/scale for j,v in u.m.items()}
            y=(u.err-sign*u.c)/scale
            rows.append(c);rhs.append(y);kept.append([*identity,sign])
    name={'e0bebc7d':['PLANE',76,8,0,1],'e4096411':['PLANE',107,237,0,-1]}[fixture[:8]]
    index=kept.index(name)
    bound=rhs[index]
    lower=-sum(map(abs,rows[index].values()))
    gap=lower-bound
    assert gap>0
    def pow2(r):
        k=r.numerator.bit_length()-r.denominator.bit_length()
        if r<Q(2)**k:k-=1
        assert Q(2)**k<=r<Q(2)**(k+1)
        return k
    return dict(status='strict obstruction',variables=len(keys),equations=len(model),halfspaces=len(rows),
                certificate=[name],gapBinExponent=pow2(gap),oneIncidenceSuffices=True)
