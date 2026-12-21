 assert(top.regions===2&&top.shells===2&&top.vertices===0&&top.edges===2&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
 assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')==='0,3;3,0');
 const Tor=faces.filter(f=>f.surface==='torus'),Pl=faces.filter(f=>f.surface==='plane');
 assert(Tor.length===1&&Pl.length===2);
 const T=Tor[0], surface=S(T), C=raw(surface,'centre'), A=raw(surface,'axis'), X=raw(surface,'x_axis'),
       [R]=raw(surface,'major_radius',1),[r]=raw(surface,'minor_radius',1);
 const U=exact(1),U2=U*U;
 assert(sq(A)===U2&&sq(X)===U2&&dot(A,X)===0n&&R>r&&r>0n);
 const band=framed(T);
 assert(band.length===2&&band.every(l=>l.length===1));
 const cases=[],input=[];
 function bin(n,d){
   if(!n)return null;n=n<0n?-n:n;
   let k=n.toString(2).length-d.toString(2).length;
   if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;return [k,k+1];
 }
 for(const f of Pl){
   const nodes=framed(f);assert(nodes.length===1&&nodes[0].length===1);
   const [pj]=nodes[0], slot=band.find(([j])=>j.e===pj.e);assert(slot);
   const [j]=slot;
   assert(j.c.index===pj.c.index&&j.f===pj.q&&j.q===pj.f&&j.sg===-pj.sg&&!j.a&&!j.b&&!pj.a&&!pj.b);
   const n=raw(j.c,'normal'),W=raw(j.c,'x_axis'),P0=raw(j.c,'centre'),[rad]=raw(j.c,'radius',1),
         p=raw(S(f),'normal'),Q=raw(S(f),'pvec');
   const d=subtract(P0,C),rho2=sq(d),dR=rho2-R*R;
   assert(rad===r&&!zero(n)&&!zero(W)&&!zero(p)&&dot(n,W)===0n&&dot(n,A)===0n&&zero(cross(n,p)));
   assert(dot(subtract(P0,Q),p)===0n&&dot(d,A)===0n);
   const exactFrame=sq(n)===U2&&sq(W)===U2;
   const meridian=dot(n,d)===0n&&zero(cross(cross(A,d),n));
   const fullMinorCircle=exactFrame&&meridian&&dR===0n;
   // Keep coordinates at common denominator U², so the axial witness is dyadic.
   const Y=d.map((v,i)=>v*U+r*A[i]),R2=R*R*U2,r2=r*r*U2;
   assert(dot(Y.map((v,i)=>v-d[i]*U),n)===0n);
   assert(sq(Y.map((v,i)=>v-d[i]*U))===r2&&dot(Y.map((v,i)=>v-d[i]*U),p)===0n);
   const d0=dot(Y,A);
   assert(d0*d0===r2*U2);
   const rhoY=sq(Y)-d0*d0/U2;
   const implicit=(sq(Y)+R2-r2)**2n-4n*R2*rhoY;
   assert(rhoY===rho2*U2&&implicit===dR*dR*U2*U2);
   // The opposite axial point lies on the same circle and supplies the same residual.
   const Z=d.map((v,i)=>v*U-r*A[i]),dz=dot(Z,A);
   assert((sq(Z)+R2-r2)**2n-4n*R2*(sq(Z)-dz*dz/U2)===implicit);
   if(fullMinorCircle){
     assert(rho2===R*R&&rho2>r*r&&implicit===0n);
     assert([1n,-1n].every(k=>{
       const H=d.map(v=>(R+k*r)*v);
       return (sq(H)+R2*R*R/U2-r2*R*R/U2)**2n-4n*(R2*R*R/U2)*sq(H)===0n;
     }));
   }else assert(dR>0n&&implicit>0n&&!meridian&&!exactFrame);
   // Separate control: evaluate the raw-affine frame without choosing it as circle semantics.
   const rotation=cross(n,W), scaleR=R*U2, scaler=r*U2;
   const rawFrameControls=[W.map(y=>y*U),rotation].flatMap(a=>[1n,-1n].map(k=>{
    const P=d.map((x,i)=>x*U2+k*r*a[i]), t=dot(P,A), v=sq(P);
    return bin((v+scaleR*scaleR-scaler*scaler)**2n*U2-4n*scaleR*scaleR*(v*U2-t*t),U**14n);
   }));
   assert(fullMinorCircle?rawFrameControls.every(k=>k===null):rawFrameControls.some(k=>k!==null));
   cases.push({rawFrameQuarticControlAbsoluteBinsMetres4:rawFrameControls,edge:j.e,circle:j.c.index,cap:f.face,capPlane:S(f).index,finUse:[j.f,pj.f],exactFrame,meridian,
       fullMinorCircle,capPlaneContainsCompleteCircle:true,radialCentreSquaredExcessMetres2:bin(dR,U2),
       axialWitnessQuarticResidualMetres4:bin(implicit,U**8n),implicitAxialSign:sign(implicit),
       capWinding:sign(dot(p,n))*pj.sg*signOfFace(f)});
   input.push([C,A,X,R,r,P0,n,W,rad,p,Q].flat().map(String));
 }
 assert(cases.length===2&&cases.filter(q=>q.fullMinorCircle).length===1&&cases.every(q=>q.capWinding===1));
 assert(cases.filter(q=>q.implicitAxialSign===1).length===1);
 return {torus:surface.index,wall:T.face,rawRims:cases.sort((a,b)=>a.edge-b.edge),
   literalBoundarySignature:hash(JSON.stringify(input)),noOpenCommonArcAtRefusedRim:true};
}
