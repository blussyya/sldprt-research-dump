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
 const tor=faces.filter(f=>f.surface==='torus');
 assert(tor.length===2);
 const seen=faces.flatMap(f=>framed(f).flat().map(j=>[j,f])), finOwner=new Map(seen.map(([j,f])=>[j.f,f]));
 assert(seen.every(([j])=>!j.a&&!j.b&&j.c.name==='CIRCLE'));
 const q0=(z,t,r,A2)=>z*z+t*t*A2-r*r*A2;
 function branch(z,rho,R,r,A2){return [q0(z,rho-R,r,A2),q0(z,rho+R,r,A2)];}
 assert(branch(0n,1n,1n,2n,1n).map(sign).join(',')==='-1,0');
 assert(branch(0n,3n,1n,2n,1n).map(sign).join(',')==='0,1');
 assert(branch(0n,2n,1n,2n,1n).map(sign).join(',')==='-1,1');
 function band(v){
  if(!v)return null;
  const a=v<0n?-v:v,k=a.toString(2).length-1-4296;
  return [k,k+1];
 }
 const out=tor.map(f=>{
  const s=S(f),A=raw(s,'axis'),X=raw(s,'x_axis'),C0=raw(s,'centre'),[R]=raw(s,'major_radius',1),[r]=raw(s,'minor_radius',1);
  assert(sq(A)===units&&sq(X)===units&&dot(A,X)===0n&&R>0n&&r>0n&&R!==r);
  const loops=framed(f);assert(loops.length===2&&loops.every(l=>l.length===1));
  const rows=loops.map(([j])=>{
   const C=raw(j.c,'centre'),N0=raw(j.c,'normal'),U=raw(j.c,'x_axis'),[rho]=raw(j.c,'radius',1);
   assert(rho>0n&&sq(N0)===units&&sq(U)===units&&dot(N0,U)===0n&&zero(cross(A,N0))&&zero(cross(subtract(C,C0),A)));
   const b=finOwner.get(j.q),s=S(b);assert(b.face!==f.face);
   const z=dot(subtract(C,C0),A);
   const qq=branch(z,rho,R,r,units);
   assert(qq[1]-qq[0]===4n*rho*R*units);
   let peerExact;
   if(s.name==='PLANE'){
    const n=raw(s,'normal');
    peerExact=zero(cross(N0,n))&&dot(subtract(C,O(b)),n)===0n;
   }else if(s.name==='CYLINDER'){
    const a=raw(s,'axis'),[r0]=raw(s,'radius',1);
    peerExact=zero(cross(N0,a))&&zero(cross(subtract(C,O(b)),a))&&rho===r0;
   }else peerExact=null;
   return {edge:j.e,fin:j.f,peerFin:j.q,peerFace:b.face,peerType:s.name,peerExact,
     spindle:R<r,axialSide:sign(z),signedRadialBranches:qq.map(v=>({sign:sign(v),absoluteSquaredResidualMetres2:band(v)}))};
  });
  return {face:f.face,surface:s.index,kind:R<r?'spindle torus':'ring torus',rings:rows};
 });
 return {status:'two signed meridian branch tests per actual ring',torus:out,
     controls:['folded-only exact','unfolded-only exact','neither branch exact']};
}
