if variation(coeff)>0:
    for k,L,M,Q2,a,b,D in peer_pieces:
        def scalar(i,j,role):
            *G,w=control(i,j)
            f,g=G[a]-w*L[a],G[b]-w*L[b]
            return (f*Q2[b]-g*Q2[a],M[a]*g-M[b]*f,w)[role]
        def project(role):
            rows=[bore(B,pb,j,v,[[scalar(x,y,role)] for y in range(j-pb,j+1)])
                  for x in range(i-pa,i+1)]
            return bore(A,pa,i,u,rows)
        U,V,W=[project(role) for role in range(3)]
        necessary=add(scale(mul(V,W),D),scale(mul(U,U),-1))
        degrees=coprime_reduction(polynomial,necessary)
        gcd_rows.append(dict(edge=edge,cellParameter=[pc,depth,addr],peerSpan=k,
                             degrees=degrees,gcdDegree=0,modulus=1000000007))
