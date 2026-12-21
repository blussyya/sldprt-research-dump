 assert(top.regions===2&&top.shells===2&&top.vertices===0&&top.edges===12&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(x=>x[1]===1&&x[2][0]===1&&x[2][1]===null));
 assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')==='0,13;13,0');
 const U=exact(1),U2=U*U;
 const bin=(p,q)=>{
   if(!p)return null;p=p<0n?-p:p;
   let k=p.toString(2).length-q.toString(2).length;
   if(k<0?(p<<BigInt(-k))<q:p<(q<<BigInt(k)))k--;return [k,k+1];
 };
 const sqrtBin=(p,q)=>{const b=bin(p,q);if(!b)return null;const k=Math.floor(b[0]/2);return [k,k+1];};
 function integerSqrt(n){
  assert(n>0n);
  let h=1n<<BigInt(Math.ceil(n.toString(2).length/2));
  for(;;){const u=(h+n/h)/2n;if(u>=h){assert(h*h<=n&&(h+1n)*(h+1n)>n);return h;}h=u;}
 }
 const seen=new Map(), counts={},out=[], inc=k=>counts[k]=(counts[k]??0)+1;
 for(const f of faces){
   const surface=S(f), kind=f.surface,O0=O(f),axis=raw(surface,kind==='plane'?'normal':'axis'),a2=sq(axis);
   const X=raw(surface,'x_axis');
   assert(a2>0n&&!zero(X)&&dot(axis,X)===0n);
   const k=kind==='cone'?{
     r:raw(surface,'radius',1)[0],s:raw(surface,'sin_half_angle',1)[0],c:raw(surface,'cos_half_angle',1)[0]
   }:null;
   if(k)assert(k.r>=0n&&k.c>0n&&k.s!==0n);
   const shell=framed(f);
   assert([1,2].includes(shell.length)&&shell.every(a=>a.length===1)&&(kind==='plane'||shell.length===2));
   for(const [j] of shell){
    assert(!j.a&&!j.b&&!j.A&&!j.B&&j.c.name==='CIRCLE');
    const v=seen.get(j.e)??[];v.push([f.face,j.f,j.q]);seen.set(j.e,v);
    const C=raw(j.c,'centre'),n=raw(j.c,'normal'),y=raw(j.c,'x_axis'),[r]=raw(j.c,'radius',1),
          n2=sq(n),d=subtract(C,O0),ad=dot(axis,d),nc=sq(cross(axis,n)),p2=sq(d)*a2-ad*ad;
    assert(r>0n&&n2>0n&&sq(y)>0n&&dot(n,y)===0n&&p2>=0n&&p2===sq(cross(axis,d)));
    assert(nc===a2*n2-dot(axis,n)**2n);
    const exactFrame=n2===U2&&sq(y)===U2;
    let verdict, centerGap=null, maxResidualLower=null, coneSigned=null, rawCardinals=null, oppositeSlope=null, coneGap=null;
    if(kind==='plane'){
      if(nc){verdict='normal tilt';maxResidualLower=sqrtBin(r*r*nc,U2*a2*n2)?.[0];}
      else if(ad){verdict='parallel offset';centerGap=sqrtBin(ad*ad,a2*U2);}
      else verdict='whole circle on plane';
    }else{
      const R0=k?k.r:raw(surface,'radius',1)[0];
      assert(R0>0n);
      if(nc){
       verdict='normal tilt';
       const factor=k?k.c*k.c+k.s*k.s:1n, den=k?k.c*k.c:1n;
       // Antipodal averages differ in the two perpendicular circle directions by twice this lower bound.
       maxResidualLower=bin(r*r*nc*factor,2n*U2*a2*n2*den)[0];
      }else if(p2){
       verdict='off-axis centre';
       // The circle lies at fixed axial height. Opposite transverse values of radial squared differ by 4 r |D_perp|.
       maxResidualLower=sqrtBin(4n*r*r*p2,a2*U2*U2)[0];
      }else if(kind==='cone'){
       const l=(r-R0)*k.c,rh=k.s*ad;
       const difference=l*l*a2-rh*rh;
       coneSigned={radialDifferenceSign:sign(l),slopeDifferenceSign:sign(rh),squaredDifferenceSign:sign(difference)};
       const match=t=>difference===0n&&sign(l)===t*sign(rh);
       verdict=match(1)?'whole circle on signed cone':'signed cone radius differs';
       oppositeSlope=match(-1);
       const floor=integerSqrt(a2), ceil=floor*floor===a2?floor:floor+1n;
       const at=[floor,ceil].map(q=>[l*q-rh,U*k.c*q]);
       assert(sign(at[0][0])===sign(at[1][0]));
       const bns=at.map(([n,d])=>bin(n,d));
       if(difference!==0n||sign(l)!==sign(rh))assert(bns.every(Boolean));
       else assert(bns.every(b=>b===null));
       const alternatives=[[l*U-rh,U2*k.c],[l*a2-rh*U,U*k.c*a2]];
       coneGap={literalAxisLineSignedDistanceResidualSign:sign(at[0][0]),
                literalAxisLineResidualBoundsMetres:bns.every(Boolean)?
                  [Math.min(...bns.map(b=>b[0])),Math.max(...bns.map(b=>b[1]))]:null,
                rawDotAndAffineAlternatives:alternatives.map(([n,d])=>({sign:sign(n),binMetres:bin(n,d)}))};
      }else if(r!==R0){
       verdict='cylinder radius differs';
       maxResidualLower=bin(r*r-R0*R0,U2)[0];
      }else verdict='whole circle on cylinder';
      if(kind==='cylinder'&&exactFrame){
       const X2=cross(n,y),R=raw(surface,'radius',1)[0];
       const card=[y.map(z=>z*U),X2].flatMap(v=>[1n,-1n].map(t=>{
        // Positions are at common denominator U³; the exact projection does not change the axis word.
        const c=d.map((p,i)=>p*U2+t*r*v[i]),a=dot(c,axis);
        const residual=(sq(c)-R*R*U2*U2)*a2-a*a;
        return {sign:sign(residual),bin:bin(residual,a2*U**6n)};
       }));
       rawCardinals=card;
       if(verdict!=='whole circle on cylinder')assert(card.some(x=>x.sign));
      }
    }
    inc(kind+':'+verdict);
    out.push({face:f.face,savedFace:f.stored,kind,surface:surface.index,edge:j.e,circle:j.c.index,fin:j.f,peer:j.q,
       exactCircleFrame:exactFrame,exactSurfaceAxisUnit:a2===U2,circleAxisParallel:!nc,centreCoaxial:!p2,
       verdict,centrePlaneGapMetres:centerGap,quadraticResidualLowerPowerMetres2:kind==='plane'?null:maxResidualLower,
       linearResidualLowerPowerMetres:kind==='plane'?maxResidualLower:null,
       coneSigned,oppositeSlope,coneGap,rawCardinals,faceSense:signOfFace(f)});
   }
 }
 assert(seen.size===12&&top.roles.twoAttachedFINs===12&&out.length===24);
 assert([...seen.values()].every(([a,b,...q])=>b&&!q.length&&a[0]!==b[0]&&a[1]===b[2]&&b[1]===a[2]));
 const full=g.nodes.filter(n=>n.type===17);assert(full.length===24&&g.nodes.filter(n=>n.type===15).length===24);
 const rim=out.filter(x=>x.edge===43);
 assert(rim.length===2&&rim.every(x=>x.exactCircleFrame));
 assert(rim.some(x=>x.kind==='cone'&&x.verdict==='whole circle on signed cone'&&x.exactSurfaceAxisUnit));
 assert(rim.some(x=>x.kind==='cylinder'&&x.verdict==='normal tilt'&&x.rawCardinals.some(c=>c.sign!==0)));
 return {counts,uses:out.sort((a,b)=>a.face-b.face||a.edge-b.edge)};
}
