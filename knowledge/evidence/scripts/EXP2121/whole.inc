 const U=exact(1),Q=U*U;
 assert(top.regions===2&&top.shells===2&&top.edges===30&&top.vertices===19,JSON.stringify(top));
 assert(top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null)&&top.roles.twoAttachedFINs===30);
 assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')==='0,16;16,0');
 const b=N.get(body.ptr),
       cones=faces.filter(f=>S(f).name==='CONE'),cyls=faces.filter(f=>S(f).name==='CYLINDER');
 assert(cones.length===3&&cyls.length===3);
 function bin(v,d){
   if(!v)return null;
   const n=v<0n?-v:v;let k=n.toString(2).length-d.toString(2).length;
   if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;
   return [k,k+1];
 }
 const physical=(n,d)=>{if(!n)return null;const k=Math.floor(bin(n,d)[0]/2);return [k,k+1];};
 function gcd(a,b){if(a<0n)a=-a;while(b){const t=a%b;a=b;b=t;}return a;}
 function dyadicProof(n,d){
   const w=gcd(n,d),r=d/w;return {dyadic:(r&(r-1n))===0n,reducedDenominatorBitLength:r.toString(2).length};
 }
 function single(f,l){
   const z=get(l,'fin');assert(z.name==='FIN'&&ptr(l,'face')===f.index&&ptr(z,'loop')===l.index&&
     ptr(z,'forward')===z.index&&ptr(z,'backward')===z.index&&ptr(z,'curve')===0&&ptr(z,'next_at_vx')===0);
   return z;
 }
 function faceOnSide(code,fin){
   const l=get(fin,'loop'),f=get(l,'face'),s=get(f,'surface');
   assert(l.name==='LOOP'&&f.name==='FACE'&&s.name===code);
   assert([get(f,'shell'),get(f,'front_shell')].every(a=>a?.name==='SHELL'&&
        (ptr(a,'body')===body.ptr||ptr(get(a,'region'),'body')===body.ptr)));
   return {f,l,s};
 }
 function ring(fin){
   const other=get(fin,'other'),E0=get(fin,'edge'),C=get(E0,'curve');
   assert(other.type===17&&E0.type===16&&C.name==='CIRCLE'&&ptr(E0,'owner')===body.ptr&&ptr(C,'owner')===E0.index&&
     ptr(other,'other')===fin.index&&ptr(other,'edge')===E0.index&&ptr(fin,'vertex')===0&&ptr(other,'vertex')===0&&ptr(other,'curve')===0);
   assert(savedSense(fin)===-savedSense(other)&&[fin.index,other.index].includes(ptr(E0,'fin')));
   const O=raw(C,'centre'),n=raw(C,'normal'),v=raw(C,'x_axis'),[r]=raw(C,'radius',1);
   assert(sq(n)===Q&&sq(v)===Q&&!dot(n,v)&&r>0n);
   return {other,E0,C,O,n,r};
 }
 const out=[];
 for(const fc of cones){
   const f=N.get(fc.face),co=S(fc),A=raw(co,'axis'),X=raw(co,'x_axis'),O=raw(co,'pvec'),[R]=raw(co,'radius',1),
     [s]=raw(co,'sin_half_angle',1),[c]=raw(co,'cos_half_angle',1);
   assert(equal(A,[-U,0n,0n])&&sq(X)===Q&&dot(A,X)===0n&&R>0n&&s>0n&&c>0n&&signOfFace(fc)===-1);
   const a=get(f,'loop'),j=get(a,'next');assert(ptr(j,'next')===0&&ptr(co,'owner')===f.index);
   const tip=single(f,a),cf=single(f,j),w=get(tip,'vertex'),p=get(w,'point');
   assert(w.name==='VERTEX'&&p.name==='POINT'&&ptr(w,'owner')===body.ptr&&ptr(p,'owner')===w.index&&ptr(w,'fin')===tip.index);
   assert(ptr(tip,'edge')===0&&ptr(tip,'other')===0&&ptr(cf,'vertex')===0&&
     String.fromCharCode(x[sp.get(tip.index+':FIN.sense').start])==='?'&&tip.values.sense==='?');
   const rr=ring(cf),cyl=faceOnSide('CYLINDER',rr.other);
   assert(single(cyl.f,cyl.l).index===rr.other.index&&ptr(cyl.s,'owner')===cyl.f.index);
   const b0=get(cyl.f,'loop'),b1=get(b0,'next');assert(ptr(b1,'next')===0&&[b0.index,b1.index].includes(cyl.l.index));
   const capFin=single(cyl.f,b0.index===cyl.l.index?b1:b0),rim=ring(capFin),plane=faceOnSide('PLANE',rim.other);
   assert(single(plane.f,plane.l).index===rim.other.index);
   const D=raw(cyl.s,'axis'),Y=raw(cyl.s,'x_axis'),C0=raw(cyl.s,'pvec'),[r0]=raw(cyl.s,'radius',1);
   assert(equal(A,D)&&sq(Y)===Q&&!dot(Y,D)&&R===rr.r&&R===rim.r&&R===r0&&
       zero(cross(rr.n,A))&&zero(cross(rim.n,A))&&zero(cross(subtract(rr.O,O),A))&&
       zero(cross(subtract(rr.O,C0),D))&&zero(cross(subtract(rim.O,C0),D)));
   const join=dot(subtract(rr.O,O),A), capN=raw(plane.s,'normal'), pz=dot(subtract(rim.O,raw(plane.s,'pvec')),capN);
   const joinsRadiusResidual=(rr.r-R)*c*U-join*s;
   const mouthPlaneParallel=zero(cross(rim.n,capN));
   const mouthPlaneGap=physical(pz*pz,sq(capN)*Q);
   const dd=subtract(raw(p,'pvec'),O),T=dot(dd,A);
   const radial=sq(cross(dd,A));assert(radial===sq(dd)*Q-T*T);
   const radiusNum=R*c*U+T*s;
   const radDen=U*U*c;
   const radialResidual=radial*c*c-radiusNum*radiusNum;
   // radial has denominator U^4; the radius ratio has denominator U^2*c.
   const axNum=T*s+R*c*U,axDen=s*Q;
   const apX=O[0]*s+R*c,apDen=s*U,repr=dyadicProof(apX,apDen);
   const reverse=T*s-R*c*U;
   assert(radial!==0n&&axNum!==0n&&radialResidual!==0n&&!repr.dyadic);
   const P0=raw(p,'pvec');
   assert(T===U*(O[0]-P0[0])&&axNum===U*(apX-P0[0]*s));
   assert(radial===Q*((P0[1]-O[1])**2n+(P0[2]-O[2])**2n));
   assert(join===0n&&joinsRadiusResidual===0n&&mouthPlaneParallel&&mouthPlaneGap!==null);
   const gapNum=radial*axDen*axDen+axNum*axNum*U**4n;
   const gapDen=U**4n*axDen*axDen;
   assert(gapNum>0n);
   out.push({cone:co.index,coneFace:f.index,apexLoop:a.index,apexFIN:tip.index,actualVertex:w.index,actualPoint:p.index,
      cylinder:cyl.s.index,cylinderFace:cyl.f.index,cylinderConeRing:rr.E0.index,mouthRing:rim.E0.index,capPlane:plane.s.index,
      bothRingsExactOnCylinder:true,coneJoinAtReference:join===0n,coneJoinRadialResidualMetresPower:bin(joinsRadiusResidual,U*U*c),
      mouthPlaneParallel,mouthPlaneGapMetresPower:mouthPlaneGap,axisUnit:true,frameOrthogonal:true,
      actualPointAxisGapMetresPower:physical(radial,U**4n),
      actualAxialMinusApex:{sign:sign(axNum),metresPower:bin(axNum,axDen)},
      actualPointToLiteralApexDistanceMetresPower:physical(gapNum,gapDen),
      expectedLocalRadiusSign:sign(radiusNum),
      actualPointConeSquaredRadialResidual:{sign:sign(radialResidual),metres2Power:bin(radialResidual,radDen*radDen)},
      reverseSlopeApexControlSign:sign(reverse),literalApexXBinary64Possible:repr.dyadic,
      exactReducedApexDenominatorBits:repr.reducedDenominatorBitLength});
 }
 assert(new Set(out.map(q=>q.cylinder)).size===3&&new Set(out.flatMap(q=>[q.cylinderConeRing,q.mouthRing])).size===6);
 return {tips:out,ownedApexCount:out.length};
}
