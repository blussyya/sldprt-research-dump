  const bounds={};
  const countBound=(scope,kind,key,state)=>{
    const group=bounds[scope+':'+kind]??={};
    const q=group[key]??={};
    q[state]=(q[state]??0)+1;
  };
  function threshold(r,T){
    assert(T>0n);
    let L,V;
    if(r.squaredRational){
      const [n,d]=r.squaredRational;
      L=n*power**2n-T*T*d;
      return L<0n?'strictlyBelow':L===0n?'equal':'strictlyAbove';
    }
    const [Q,R,Z]=r.radial;
    assert(Q>=0n&&R>0n&&Z>=0n);
    // Q and Z have scale 2^4296. R and T have scale 2^1074.
    L=Q+Z+(R*R-T*T)*power**2n;
    V=4n*R*R*Q*power**2n;
    if(L<0n)return 'strictlyBelow';
    const u=L*L-V;
    return u<0n?'strictlyBelow':u===0n?'equal':'strictlyAbove';
  }
  function rs(v,k){
    if(!v)return [null,'notApplicable'];
    const state=narrow(v,k);
    return [state==='positive'?real(v,k):null,state];
  }
  const bodyRes=rs(body,'res_linear');
  assert(bodyRes[0]>0n);
  const bodyWord=bytes.subarray(span.get(body.index+':BODY.res_linear').start,span.get(body.index+':BODY.res_linear').end).toString('hex');
  function limits(e,F,V,s,r,scope){
   const out={};
   for(const [k,[n,state]] of [
       ['BODY.res_linear',bodyRes],
       ['EDGE.tolerance',rs(e,'tolerance')],
       ['VERTEX.tolerance',rs(N.get(V.i),'tolerance')],
       ['FACE.tolerance',rs(F,'tolerance')],
     ]){
       const verdict=n===null?state:threshold(r,n);
       countBound(scope,s.name,k,verdict);
       out[k]=verdict;
   }
   return out;
  }
