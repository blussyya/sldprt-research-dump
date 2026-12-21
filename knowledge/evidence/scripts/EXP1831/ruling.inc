   const U=axes[0].nc,Vc=axes[1].nc;
   const shift=([m,e])=>m<<BigInt(e+1074);
   const homogeneous=(i,j)=>{
      const q=Array.from({length:dim},(_,k)=>shift(dyad(V.extent[0]+8*((i*Vc+j)*dim+k))));
      if(!rat)q.push(1n<<1074n);
      assert(q.length===4&&q[3]>0n);
      return q;
   };
   const ruling=axes.map((a,i)=>{
      const mult=a.M.v.slice(0,a.nk);
      const clamped=a.p===1&&a.nc===2&&a.nk===2&&mult[0]===2&&mult[1]===2&&!a.periodic;
      const axis=i?'V':'U',other=axes[1-i];
      const shared={axis,p:a.p,n:a.nc,uniqueKnots:a.nk,periodic:a.periodic,otherPeriodic:other.periodic,clamped};
      if(!clamped)return shared;
      const pairs=Array.from({length:other.nc},(_,j)=>i?[homogeneous(j,0),homogeneous(j,1)]:[homogeneous(0,j),homogeneous(1,j)]);
      const [A0,B0]=pairs[0];
      const equalWeights=pairs.every(([a,b])=>a[3]===b[3]);
      const proportional=pairs.every(([a,b])=>b[3]*A0[3]===a[3]*B0[3]);
      const T=A0.slice(0,3).map((v,k)=>B0[k]*A0[3]-v*B0[3]);
      const translation=proportional&&pairs.every(([a,b])=>T.every((q,k)=>
          (b[k]*a[3]-a[k]*b[3])*A0[3]*B0[3]===q*a[3]*b[3]));
      return {...shared,equalWeights,globalWeightRatio:proportional,translation,
        nonzeroTranslation:translation&&T.some(x=>x!==0n),nonzeroProfileCoefficients:pairs.length,
        unequalPairedProjectedControls:pairs.filter(([a,b])=>a.slice(0,3).some((q,k)=>q*b[3]!==b[k]*a[3])).length};
   });
