function whole(x,g,N,body,M,F,E,V,faces,top){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function ptr(n,k){
  const s=sp.get(n.index+':'+n.name+'.'+k);assert(s?.kind==='p');
  const a=x.readInt16BE(s.start),v=a>0?a-1:x.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 function raw(n,k,width=3){
  const s=sp.get(n.index+':'+n.name+'.'+k),vs=[n.values[k]].flat();
  assert(vs.length===width&&s.end-s.start===8*width&&s.start>=n.start&&s.end<=n.end);
  return vs.map((v,i)=>{assert(Number.isFinite(v)&&Object.is(x.readDoubleBE(s.start+8*i),v));return exact(v);});
 }
 const sq=a=>dot(a,a),zero=a=>!a.some(Boolean),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(x=>x*BigInt(s));
 const equal=(a,b)=>zero(subtract(a,b)),same=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(k=>b.includes(k));
 const get=(n,k)=>N.get(ptr(n,k));
 function savedSense(n){
  const a=sp.get(n.index+':'+n.name+'.sense');
  assert(a?.kind==='c'&&a.end===a.start+1&&a.start>=n.start&&a.end<=n.end);
  const c=String.fromCharCode(x[a.start]);
  assert(c===n.values.sense);
  return sense(c);
 }
 const units=exact(1)**2n;
 const S=f=>get(N.get(f.face),'surface');
 const O=f=>raw(S(f),'pvec');
 const signOfFace=f=>savedSense(N.get(f.face))*savedSense(S(f));
 const normal=f=>mul(raw(S(f),'normal'),signOfFace(f));
 function point(i){
  const v=N.get(i),p=get(v,'point');
  assert(v.type===18&&ptr(v,'owner')===body.ptr&&p.type===29&&ptr(p,'owner')===i);
  return raw(p,'pvec');
 }
 function ref(k){
  const f=N.get(k.fin),e=get(f,'edge'),q=get(f,'other'),c=get(e,'curve'),a=ptr(q,'vertex'),b=ptr(f,'vertex');
  assert(c.name===k.curveType&&c.index===k.curve&&c.values.owner===e.index&&ptr(c,'owner')===e.index&&ptr(e,'owner')===body.ptr);
  assert(q.type===17&&ptr(q,'other')===f.index&&ptr(q,'edge')===e.index&&ptr(f,'curve')===0&&ptr(q,'curve')===0);
  assert(savedSense(f)===-savedSense(q)&&[f.index,q.index].includes(ptr(e,'fin')));
  assert(a===0&&b===0||a!==b&&a>0&&b>0);
  return {e:e.index,f:f.index,q:q.index,a,b,A:a?point(a):null,B:b?point(b):null,c,sg:savedSense(f)*savedSense(c)};
 }
 function line(j){
  const o=raw(j.c,'pvec'),d=raw(j.c,'direction');
  assert(j.c.name==='LINE'&&j.A&&j.B&&!zero(d)&&zero(cross(subtract(j.A,o),d))&&zero(cross(subtract(j.B,o),d)));
  assert(sign(dot(subtract(j.B,j.A),d))===j.sg);
  return j;
 }
 function circle(j,ax,R,base){
  const C=raw(j.c,'centre'),n=raw(j.c,'normal'),x=raw(j.c,'x_axis'),[r]=raw(j.c,'radius',1);
  assert(j.c.name==='CIRCLE'&&sq(n)===units&&sq(x)===units&&dot(n,x)===0n&&r===R&&r>0n);
  assert(zero(cross(n,ax))&&zero(cross(subtract(C,base),ax)));
  const radial=j.A?subtract(j.A,C):null;
  if(radial)assert(sq(radial)===r*r&&dot(radial,n)===0n&&equal(subtract(j.B,C),mul(radial,-1)));
  return {...j,C,n,radial};
 }
 function framed(f){
  const F0=N.get(f.face),surface=S(f);assert(F0.type===14&&surface.index===ptr(F0,'surface'));
  assert(ptr(surface,'owner')===F0.index);
  const plans=f.loops.map(l=>l.map(ref));
  let l=get(F0,'loop');const seen=new Set();
  for(const p of plans){
   assert(l.type===15&&ptr(l,'face')===F0.index&&!seen.has(l.index)&&ptr(l,'fin')===p[0].f);
   seen.add(l.index);
   for(let i=0;i<p.length;i++){
    const a=p[i],b=p[(i+1)%p.length],fa=N.get(a.f),fb=N.get(b.f);
    assert(ptr(fa,'loop')===l.index&&a.b===b.a&&ptr(fa,'forward')===b.f&&ptr(fb,'backward')===a.f);
   }
   l=get(l,'next');
  }
  assert(!l&&g.nodes.filter(n=>n.type===15&&ptr(n,'face')===F0.index).length===plans.length);
  return plans;
 }
 assert(top.regions===2&&top.shells===2&&top.vertices===0&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const cap=faces.filter(f=>f.surface==='plane'), cone=faces.filter(f=>f.surface==='cone'), cyl=faces.filter(f=>f.surface==='cylinder');
 assert(cap.length===2&&cone.length>0&&cone.length+cyl.length+2===faces.length);
 let base=null, axis=null;
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map(),own=new Map();
 for(const f of faces)for(const j of framed(f).flat())own.set(j.f,f);
 for(const j of visits){
  const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);
  assert(!j.a&&!j.b&&j.c.name==='CIRCLE');
 }
 assert(by.size===M.edges.size&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===by.size);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 const U=exact(1);
 function log2positive(q,scale=1074){
  const [n,d]=q;assert(n>0n&&d>0n);
  let k=n.toString(2).length-d.toString(2).length;
  if(k>=0?n<(d<<BigInt(k)):(n<<BigInt(-k))<d)k--;
  return k-scale;
 }
 function radiusTest(r,R,level,S,C,AA,t){
  assert(AA===U*U&&C>0n);
  const d=C*U, shift=BigInt(t)*level*S, n=(r-R)*d-shift;
  const lhs=(r-R)*C, rhs=BigInt(t)*level*S;
  const squared=lhs*lhs*AA===rhs*rhs, exact=squared&&sign(lhs)===sign(rhs);
  assert(exact===(n===0n));
  const supportPositive=R*d+shift>0n;
  const round=log2positiveIfNonzero(n,d);
  return exact?{exact,sign:0,supportPositive}:{exact,sign:sign(n),distanceMetres:round,supportPositive};
 }
 function planeDistance(level,norm2){
  const k=Math.floor(log2positive([level*level,norm2],2148)/2);
  return [k,k+1];
 }
 function log2positiveIfNonzero(n,d){
  if(!n)return null;
  const k=log2positive([n<0n?-n:n,d]);
  return [k,k+1];
 }
 for(const f of [...cone,...cyl]){
  const s=S(f),A=raw(s,'axis'),X=raw(s,'x_axis'),O0=O(f);
  assert(sq(A)>0n&&sq(X)>0n&&dot(A,X)===0n);
  if(!axis){axis=A;base=O0;}else assert(zero(cross(A,axis))&&zero(cross(subtract(O0,base),axis)));
 }
 function inspect(f){
  const s=S(f),O0=O(f),R=f.surface==='plane'?null:raw(s,'radius',1)[0];
  const A=f.surface==='plane'?normal(f):raw(s,'axis');
  const X=raw(s,'x_axis');
  assert(zero(cross(A,axis))&&dot(A,X)===0n&&sq(A)>0n);
  const angle=f.surface==='cone'?[raw(s,'sin_half_angle',1)[0],raw(s,'cos_half_angle',1)[0]]:null;
  if(angle)assert(angle[0]!==0n&&angle[1]>0n&&R>=0n);
  const F=framed(f);
  assert(F.length===2||f.surface==='plane'&&F.length===1);
  const rings=F.map(q=>{
   assert(q.length===1);
   const [j]=q,[r]=raw(j.c,'radius',1), c=circle(j,axis,r,base);
   const peer=own.get(j.q);assert(peer&&peer.face!==f.face&&ptr(j.c,'owner')===j.e);
   const level=dot(subtract(c.C,O0),A);
   const directed=sign(dot(c.n,A))*c.sg;
   const relation=angle?[1,-1].map(t=>radiusTest(r,R,level,...angle,sq(A),t)):null;
   const otherExact=f.surface==='plane'?level===0n:f.surface==='cylinder'?r===R:null;
   const otherDiscrepancy=otherExact===false?(f.surface==='plane'?
      {sign:sign(level),distanceMetres:planeDistance(level,sq(A))}:
      {sign:sign(r-R),distanceMetres:log2positiveIfNonzero(r-R,1n)}):null;
   return {level,e:j.e,ring:j.c.index,fin:j.f,peerFIN:j.q,peerFace:peer.face,peerType:peer.surface,directed,
           atReference:level===0n,relation,otherExact,otherDiscrepancy};
  });
  if(f.surface!=='plane'){
   rings.sort((a,b)=>sign(a.level-b.level));
   assert(rings[0].level!==rings[1].level&&rings[0].directed===signOfFace(f)&&rings[1].directed===-signOfFace(f));
  }
  return {face:f.face,storedFace:f.stored,type:f.surface,axisUnit:sq(A)===U*U,
    rings:rings.map(({level,...o})=>o)};
 }
 const checked=faces.map(inspect);

 return {status:'literal analytic band recheck',faces:faces.length,edges:by.size,vertices:0,
         inspected:checked,
         badConeFaces:checked.filter(f=>f.type==='cone'&&!f.rings.every(q=>q.relation[0].exact)).map(f=>f.storedFace)};
}
