            def dot(a,b):
                return sum(x*y for x,y in zip(a,b))
            def sub(a,b):
                return tuple(x-y for x,y in zip(a,b))
            def sign(v):
                return (v>0)-(v<0)
            def pow2(v):
                if not v:return None
                q=abs(v);k=q.numerator.bit_length()-q.denominator.bit_length()
                k-=q<Q(2)**k
                assert Q(2)**k<=q<Q(2)**(k+1)
                return k
            nn,xx,nx=dot(N,N),dot(X,X),dot(N,X)
            assert nn>0 and xx>0
            saved=xyz+own_order
            residual=[dot(sub(p,o),N) for p in saved]
            Y=cross(N,X)
            assert dot(N,Y)==0
            record=dict(fin=x['fin'],surface=x['surfaceId'],peerFIN=peer['fin'],peerFace=peer['face'],
                        edgePrimaryPointerNull=x['edgeCurveDecoded']==0,trim=x['curveId'],
                        frameSigns=[sign(nn-1),sign(xx-1),sign(nx)],
                        frameDifferenceExponent=[pow2(nn-1),pow2(xx-1),pow2(nx)],
                        trimAndOrderedFINPlaneSigns=list(map(sign,residual)),
                        trimAndOrderedFINPlaneDistanceExponents=[exponent(q*q/nn) if q else None for q in residual])
            if nx==0:
                assert dot(Y,Y)>0
                ev=[tuple(z+a*x+b*y for z,x,y in zip(o,X,Y)) for a,b in uv]
                assert all(dot(sub(p,o),N)==0 for p in ev)
                record['rawAffine']={'lift':'O+uX+v(NcrossX)',
                    'trimAndOrderedFINGapExponents':[[gap(a,b) for a,b in zip(ev,z)] for z in [xyz,own_order,own_order[::-1]]]}
            else:
                record['rawAffine']=None
                record['offPlanePredictedByLiteralU']=[sign(u*nx) for u,_ in uv]
            peers.append(record)
