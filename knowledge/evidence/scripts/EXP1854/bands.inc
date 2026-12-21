  const power=1n<<1074n;
  const B=Buffer.allocUnsafe(8),low=(1n<<52n)-1n;
  function dyadic(v){
    assert(Number.isFinite(v));B.writeDoubleBE(v);
    const w=B.readBigUInt64BE(),e=Number(w>>52n&2047n),m=w&low;
    return ((w>>63n)?-1n:1n)*(e?((1n<<52n)+m)<<BigInt(e-1):m);
  }
  const unit=power**2n, dot=(a,b)=>a.reduce((v,u,i)=>v+u*b[i],0n), sub=(a,b)=>a.map((v,i)=>v-b[i]);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const notZero=a=>a.some(x=>x!==0n),sign=n=>(n>0n?1:n<0n?-1:0),sense=v=>v===43?1:-1;
  function raw(n,k,length){
    const a=span(n,k);assert(a?.end-a?.start===length*8&&a.start>=n.start&&a.end<=n.end);
    const P=Array.isArray(a.value)?a.value:[a.value];assert(P.length===length);
    assert(P.every((v,i)=>Object.is(b.readDoubleBE(a.start+i*8),v)));
    if(P.some(v=>!Number.isFinite(v)||v===-3.14158e13))return null;
    return P.map(dyadic);
  }
  function slot(n,k){
    const a=span(n,k);
    if(!a)return null;
    assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
    const w=ptr(a.start);assert(w?.[0]===a.value&&w[0]===n.values[k]&&w[1]===a.end-a.start);
    return w[0];
  }
  const got=(n,k)=>nBy.get(slot(n,k));
  function ring(l,F,s,a,o,R){
    if(l?.type!==15||slot(l,'face')!==F.index)return null;
    const p=got(l,'fin'),q=got(p,'other'),e=got(p,'edge');
    if(p?.type!==17||q?.type!==17||e?.type!==16||slot(p,'loop')!==l.index||
      slot(p,'forward')!==p.index||slot(p,'backward')!==p.index||slot(q,'other')!==p.index||
      slot(q,'edge')!==e.index||!([p.index,q.index].includes(slot(e,'fin')))||
      slot(p,'vertex')!==0||slot(q,'vertex')!==0||slot(p,'curve')!==0||slot(q,'curve')!==0||
      signed(p)[1]===signed(q)[1])return null;
    const c=got(e,'curve');
    if(c?.type!==31||slot(c,'owner')!==e.index)return null;
    const C=raw(c,'centre',3),n=raw(c,'normal',3),X=raw(c,'x_axis',3),r=raw(c,'radius',1);
    if(!C||!n||!X||!r||r[0]!==R||dot(n,n)!==unit||dot(X,X)!==unit||dot(n,X)||
       notZero(cross(n,a))||notZero(cross(sub(C,o),a)))return null;
    const z=dot(sub(C,o),a),w=sign(dot(n,a))*sense(signed(c)[1])*sense(signed(p)[1]);
    assert(w!==0);
    return {z,w,c:c.index,fin:p.index,edge:e.index,loop:l.index,peer:q.index};
  }
  for(const F of g.nodes.filter(n=>n.type===14)){
    const s=got(F,'surface');
    if(s?.type!==51)continue;
    const [fs,fo]=signed(F),[ss,so]=signed(s);
    bump('ownFaceCylinder');
    const sh=got(F,'shell'),fb=got(F,'front_shell');
    if(sh?.type!==13||fb?.type!==13)continue;
    const a=raw(s,'axis',3),x=raw(s,'x_axis',3),o=raw(s,'pvec',3),r=raw(s,'radius',1);
    if(!a||!x||!o||!r||r[0]<=0n||dot(a,a)!==unit||dot(x,x)!==unit||dot(a,x))continue;
    const l1=got(F,'loop'),l2=got(l1,'next');
    if(l1?.type!==15||l2?.type!==15||l1.index===l2.index||slot(l2,'next')!==0)continue;
    const A=ring(l1,F,s,a,o,r[0]),C=ring(l2,F,s,a,o,r[0]);
    if(!A||!C||A.edge===C.edge||A.z===C.z)continue;
    const [l,h]=A.z<C.z?[A,C]:[C,A];
    assert(l.w===1||l.w===-1);
    orders.push([F.index,s.index,fs,ss,fo,so,[l.edge,l.fin,l.c,l.w],[h.edge,h.fin,h.c,h.w]]);
    bump('qualifiedFullRingBands');
  }
