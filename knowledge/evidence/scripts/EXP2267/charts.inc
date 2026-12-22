def square_root_bounds(x):
    assert x>0
    s=2**224
    k=isqrt(x.numerator*s*s//x.denominator)
    lo,hi=Q(k,s),Q(k+1,s)
    assert 0<lo and lo*lo<=x<hi*hi
    return lo,hi

def reciprocal_norm(v):
    a,b=square_root_bounds(sq(v))
    return 1/b,1/a

def product_box(x,y):
    v=[a*b for a in x for b in y]
    return min(v),max(v)

def pair_box_d2(A,B):
    D=[(a-d,b-c) for (a,b),(c,d) in zip(A,B)]
    return (sum(0 if a<=0<=b else min(a*a,b*b) for a,b in D),
            sum(max(a*a,b*b) for a,b in D))

def complete_linear_uv(raw):
    UV,meta=classify(raw)
    p,d,n,nk=raw['shape']
    if UV is None or p!=1 or not meta.get('continuousLiteralUV') or not meta['spSensePredictsOrder']:
        return None,{'degree':p,'reason':'degree, literal knot domain, continuity or SP order not admitted'}
    rat=raw['flags'][1]
    coeff=words(raw['controls'])
    T=list(map(lambda w:words(w)[0],raw['params']))
    weightCount=len(set(coeff[d-1::d])) if rat else 1
    if weightCount!=1 or meta['cells']!=1 or UV[0]==UV[1]:
        return None,{'degree':p,'occupiedCells':meta['cells'],'distinctWeights':weightCount,
                     'reason':'one nondegenerate affine native cell was not demonstrated'}
    return UV,{'degree':p,'occupiedCells':1,'rational':rat,'fullSavedDomain':True,
               'orderedSPParameters':True}

def compare_chart(y,x,C,edgeWord):
    # Test chart interpretations separately; neither is an adopted decoder.
    raw={'shape':y['n'],'flags':y['flags'],'knots':y['K'],'mult':y['M'],
         'controls':y['C'],'params':y['p'],'senses':y['senses']}
    U,meta=complete_linear_uv(raw)
    V,cmeta=complete_linear_uv(x['uv'])
    if U is None or V is None:
        return {'planeCurve':meta,'cylinderCurve':cmeta}
    assert V[0][0]==V[1][0] and V[0][1]!=V[1][1]
    O,N,X=map(words,y['plane'])
    if not (sq(N)>0 and sq(X)>0 and dot(N,X)==0):
        return {'planeCurve':meta,'cylinderCurve':cmeta,'reason':'literal nonzero orthogonal axes not verified'}
    Y=cross(N,X)
    assert dot(N,Y)==dot(X,Y)==0 and sq(Y)==sq(N)*sq(X)
    tx,ty=reciprocal_norm(X),reciprocal_norm(Y)
    F=list(map(words,y['fin']))
    saved=list(map(words,y['xyz']))
    assert F==saved
    result={'planeCurve':meta,'cylinderCurve':cmeta}
    for normalized in (False,True):
        ax=tx if normalized else (Q(1),Q(1))
        ay=ty if normalized else (Q(1),Q(1))
        B=[[add((o,o),add(mul(ax,u*a),mul(ay,v*b))) for o,a,b in zip(O,X,Y)] for u,v in U]
        pair=[pair_box_d2(a,b) for a,b in zip(C,reversed(B))]
        wrong=[pair_box_d2(a,b) for a,b in zip(C,B)]
        m=lambda L:(max(a for a,b in L),max(b for a,b in L))
        result['normalizedOrthogonalChart' if normalized else 'rawAffineChart']={
            'wholeIdentityOrderedAffinePairing':bound_result(m(pair),edgeWord),
            'wrongOrderPairing':bound_result(m(wrong),edgeWord),
            'orderedFINEndpointsVsSavedVertexWord':[bound_result(box_dist2(b,p),number(v)) for b,p,v in zip(B,F,y['vertices'])],
            'correspondingPairEndsVsSavedEdgeWord':[bound_result(v,edgeWord) for v in pair],
        }
    return result
