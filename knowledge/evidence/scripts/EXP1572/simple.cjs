// Exact planar segment and disk separation for raw finite LINE and full-circle loops.
function simpleContainment(L,outer,n,direction,coplanar,placement){
 if(!coplanar||!placement)return null;
 const axis=n.findIndex(x=>x!==0n);
 assert(axis>=0);
 const keep=[0,1,2].filter(i=>i!==axis);
 const proj=v=>keep.map(i=>v[i]);
 const o=(a,b,p)=>(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);
 const between=(a,b,p)=>p>=(a<b?a:b)&&p<=(a<b?b:a);
 const on=(a,b,p)=>o(a,b,p)===0n&&between(a[0],b[0],p[0])&&between(a[1],b[1],p[1]);
 let segmentTests=0,diskTests=0,windingTests=0,simpleTests=0,outerReflex=0,outerCollinear=0;
 function meet(a,b,c,d){
    segmentTests++;
    if(on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b))return true;
    return sign(o(a,b,c))*sign(o(a,b,d))<0&&sign(o(c,d,a))*sign(o(c,d,b))<0;
 }
 function inPoly(Q,p){
    windingTests++;
    let w=0;
    for(let i=0;i<Q.length;i++){
      const a=Q[i],b=Q[(i+1)%Q.length],d=o(a,b,p);
      if(on(a,b,p))return 0;
      if(a[1]<=p[1]&&p[1]<b[1]&&d>0n)w++;
      if(b[1]<=p[1]&&p[1]<a[1]&&d<0n)w--;
    }
    return w!==0?1:-1;
 }
 const segments=Q=>Q.map((a,i)=>[a,Q[(i+1)%Q.length]]);
 function diskAway(a,b,C){
    diskTests++;
    const d=subtract(b,a),e=subtract(C.centre,a),E=squared(e),D=squared(d),r=C.radius*C.radius,j=dot(e,d);
    assert(D>0n);
    if(j<=0n)return E>r;
    if(j>=D)return squared(subtract(C.centre,b))>r;
    return E*D-j*j>r*D;
 }
 const shape=L.map(g=>g.type==='polygon'?{...g,xy:g.vertices.map(proj)}:{...g,xy:proj(g.centre)});
 const outerLoop=shape[outer],holes=shape.filter((_,i)=>i!==outer);
 const kinds={polygons:shape.filter(x=>x.type==='polygon').length,circles:shape.filter(x=>x.type==='circle').length,polygonHoles:holes.filter(x=>x.type==='polygon').length};
 function end(status){return {status,outer:outerLoop.type,holes:holes.length,...kinds,segmentTests,diskTests,windingTests,simpleTests,outerReflex,outerCollinear};}
 for(const g of shape){
    if(g.type!=='polygon')continue;
    const Q=g.xy,m=Q.length,A=segments(Q);
    const winds=sign(A.reduce((s,[a,b])=>s+a[0]*b[1]-a[1]*b[0],0n));
    if(!winds)return end('polygon has zero signed area');
    for(let i=0;i<m;i++){
      const a=Q[(i+m-1)%m],b=Q[i],c=Q[(i+1)%m];
      simpleTests++;
      const turn=sign(o(a,b,c));
      if(g===outerLoop){
        outerReflex+=turn*winds<0;
        outerCollinear+=turn===0;
      }
      if(turn===0&&dot(subtract(b,a),subtract(c,b))<0n)
        return end('polygon backtracks at adjacent sides');
      for(let j=i+2;j<m;j++){
        if(i===0&&j===m-1)continue;
        if(meet(...A[i],...A[j]))return end('polygon self-intersects or touches');
      }
    }
 }
 for(const h of holes){
    if(outerLoop.type==='circle'){
      if(h.type==='circle'){
        const r=outerLoop.radius-h.radius;
        diskTests++;
        if(!(r>0n&&squared(subtract(outerLoop.centre,h.centre))<r*r))
          return end('hole crosses or touches circular outer');
      } else {
        for(const p of h.vertices){
          diskTests++;
          if(squared(subtract(p,outerLoop.centre))>=outerLoop.radius*outerLoop.radius)
            return end('hole crosses or touches circular outer');
        }
      }
    } else if(h.type==='circle'){
      if(inPoly(outerLoop.xy,h.xy)!==1)return end('hole centre outside polygon outer');
      if(segments(outerLoop.vertices).some(([a,b])=>!diskAway(a,b,h)))
        return end('hole crosses or touches polygon outer');
    } else {
      if(h.xy.some(p=>inPoly(outerLoop.xy,p)!==1))
        return end('hole vertex outside polygon outer');
      for(const a of segments(outerLoop.xy))for(const b of segments(h.xy)){
        if(meet(...a,...b))return end('hole crosses or touches polygon outer');
      }
    }
 }
 for(let i=0;i<holes.length;i++)for(let j=i+1;j<holes.length;j++){
    const a=holes[i],b=holes[j];
    if(a.type==='circle'&&b.type==='circle'){
      const r=a.radius+b.radius;diskTests++;
      if(squared(subtract(a.centre,b.centre))<=r*r)return end('holes touch or overlap');
    }else if(a.type==='polygon'&&b.type==='polygon'){
      if(inPoly(a.xy,b.xy[0])!==-1||inPoly(b.xy,a.xy[0])!==-1)return end('holes touch or contain one another');
      for(const x of segments(a.xy))for(const y of segments(b.xy)){
        if(meet(...x,...y))return end('holes touch or overlap');
      }
    }else{
      const P=a.type==='polygon'?a:b,C=a.type==='circle'?a:b;
      if(inPoly(P.xy,C.xy)!==-1||segments(P.vertices).some(([a,b])=>!diskAway(a,b,C)))
        return end('holes touch or overlap');
    }
 }
 return end('strict simple-loop containment');
}
const sp=q=>({type:'polygon',vertices:q.map(([x,y])=>[BigInt(x),BigInt(y),0n])});
const sc=(x,y,r)=>({type:'circle',centre:[BigInt(x),BigInt(y),0n],radius:BigInt(r)});
const L0=sp([[0,0],[12,0],[12,4],[4,4],[4,12],[0,12]]), N0=[0n,0n,1n];
assert.equal(simpleContainment([L0,sc(2,8,1)],0,N0,1,true,true).status,'strict simple-loop containment');
assert.notEqual(simpleContainment([L0,sc(2,8,2)],0,N0,1,true,true).status,'strict simple-loop containment');
assert.notEqual(simpleContainment([L0,sc(8,8,1)],0,N0,1,true,true).status,'strict simple-loop containment');
assert.notEqual(simpleContainment([sp([[0,0],[12,12],[0,12],[12,0]]),sc(2,2,1)],0,N0,1,true,true).status,'strict simple-loop containment');
assert.notEqual(simpleContainment([L0,sc(2,8,1),sp([[1,7],[3,7],[3,9],[1,9]])],0,N0,1,true,true).status,'strict simple-loop containment');
assert.equal(simpleContainment([sc(0,0,10),sp([[1,1],[3,1],[3,3],[1,3]])],0,N0,1,true,true).status,'strict simple-loop containment');
assert.notEqual(simpleContainment([sc(0,0,10),sp([[0,1],[12,1],[1,3]])],0,N0,1,true,true).status,'strict simple-loop containment');
