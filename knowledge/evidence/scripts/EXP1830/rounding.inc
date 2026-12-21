            from itertools import product
            from math import nextafter,inf,isfinite
            from struct import pack,unpack
            def cell(q):
                f=float(q)
                assert isfinite(f) and Q(f)==q
                lo,hi=nextafter(f,-inf),nextafter(f,inf)
                bits=int.from_bytes(pack('>d',f),'big')
                def integerFloat(n):
                    assert 0<=n<2**64
                    return unpack('>d',n.to_bytes(8,'big'))[0]
                if q>0: assert (lo,hi)==(integerFloat(bits-1),integerFloat(bits+1))
                if q<0: assert (lo,hi)==(integerFloat(bits+1),integerFloat(bits-1))
                if not q: assert Q(hi)==Q(2)**-1074 and Q(lo)==-Q(hi)
                return (Q(lo)+q)/2,(Q(hi)+q)/2
            boxes={k:list(map(cell,v)) for k,v in [('N',N),('X',X),('O',o)]}
            def ext(v):
                a=tuple(v)
                return min(a),max(a)
            def summed(v):
                a=list(v)
                return tuple(sum(q) for q in zip(*a))
            def product_box(a,b):
                return ext(x*y for x,y in product(a,b))
            def subtract_box(a,b):
                return a[0]-b[1],a[1]-b[0]
            def absolute_lower(q):
                return q[0] if q[0]>0 else -q[1] if q[1]<0 else Q(0)
            norm_hi=sum(max(abs(a),abs(b))**2 for a,b in boxes['N'])
            norm_lo=sum(absolute_lower(a)**2 for a in boxes['N'])
            assert norm_hi>=nn>=norm_lo>0
            normal_upper_exp=exponent(norm_hi)+1
            assert norm_hi<Q(2)**(2*normal_upper_exp)
            def enclosure(x):
                point=list(map(cell,x))
                r=summed(product_box(n,subtract_box(a,b)) for n,a,b in zip(boxes['N'],point,boxes['O']))
                corners=summed(ext(n*(a-b) for n,a,b in product(*items))
                               for items in zip(boxes['N'],point,boxes['O']))
                assert corners==r
                return r
            def summarize(q,nom,dist=False):
                low=absolute_lower(q)
                assert q[0]<=nom<=q[1]
                out={'strictSign':1 if q[0]>0 else -1 if q[1]<0 else 0,
                     'absBoundExponents':[pow2(low),pow2(max(map(abs,q)))]}
                if dist:
                    out['distanceLowerExponent']=exponent(low**2/norm_hi) if low else None
                    if low:
                        assert Q(2)**(2*out['distanceLowerExponent'])*norm_hi<=low**2
                return out
            xxn=summed(product_box(n,x) for n,x in zip(boxes['N'],boxes['X']))
            rounding.append({'fin':x['fin'],'plane':x['surfaceId'],'trim':x['curveId'],
                             'normalNormStrictUpperExponent':normal_upper_exp,
                             'trimAndOrderedFIN':[summarize(enclosure(p),q,True) for p,q in zip(saved,residual)],
                             'xAxisTangency':summarize(xxn,nx)})
