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
 const walked=faces.flatMap(f=>framed(f).flat().map(j=>[j,f])), finOwner=new Map(walked.map(([j,f])=>[j.f,f]));
 assert(walked.every(([j])=>!j.a&&!j.b&&j.c.name==='CIRCLE'));
 const failures=[];
 function exponent(n,d){
  let k=n.toString(2).length-d.toString(2).length;
  if(k>=0?n<(d<<BigInt(k)):(n<<BigInt(-k))<d)k--;
  return k;
 }
 function planeBin(d,n){
  if(!d||!sq(n))return null;
  const k=Math.floor((exponent(d*d,sq(n))-2148)/2);
  return [k,k+1];
 }
 function radiusBin(d){
  if(!d)return null;
  const k=(d<0n?-d:d).toString(2).length-1-1074;
  return [k,k+1];
 }
 const target=tor.map(f=>{
  const s=S(f),A=raw(s,'axis'),X=raw(s,'x_axis'),C=raw(s,'centre'),[R]=raw(s,'major_radius',1),[r]=raw(s,'minor_radius',1);
  assert(sq(A)===units&&sq(X)===units&&dot(A,X)===0n&&R>r&&r>0n);
  const loops=framed(f);assert(loops.length===2&&loops.every(l=>l.length===1));
  const rows=loops.map(([j])=>{
   const center=raw(j.c,'centre'),n=raw(j.c,'normal'),x=raw(j.c,'x_axis'),[b]=raw(j.c,'radius',1);
   assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n&&zero(cross(A,n))&&zero(cross(subtract(center,C),A))&&b>0n);
   const z=dot(subtract(center,C),A),rho=b-R,level=z*z+rho*rho*units-r*r*units;
   const peer=finOwner.get(j.q),q=S(peer);
   assert(peer.face!==f.face);
   let exactPeer=false, tangent=false;
   if(q.name==='PLANE'){
    const n1=raw(q,'normal');
    exactPeer=zero(cross(n,n1))&&dot(subtract(center,O(peer)),n1)===0n;
    tangent=exactPeer&&rho===0n&&z!==0n;
   }else if(q.name==='CYLINDER'){
    const a1=raw(q,'axis'),[s1]=raw(q,'radius',1);
    exactPeer=zero(cross(n,a1))&&zero(cross(subtract(center,O(peer)),a1))&&s1===b;
    tangent=exactPeer&&z===0n&&rho!==0n;
   }
   const squareNorm=level<0n?-level:level;
   const exponent=level?squareNorm.toString(2).length-1-4296:null;
   return {edge:j.e,fin:j.f,peerFin:j.q,peerFace:peer.face,peerType:q.name, z,rho, status:sign(level),
      peerExact:exactPeer,tangent, meridianSquaredAbsMetres2:exponent===null?null:[exponent,exponent+1],
      winding:sign(dot(n,A))*j.sg};
  });
  const a=rows.find(j=>j.winding===1),b=rows.find(j=>j.winding===-1);
  assert(a&&b);
  const det=a.z*b.rho-a.rho*b.z;
  const quarter=det!==0n&&[a,b].every(x=>x.z===0n||x.rho===0n);
  const sign0=signOfFace(f), fits=quarter&&sign(det)===-sign0;
  const quarterOnLiteralTorus=rows.every(j=>j.status===0)&&fits;
  const pass=quarterOnLiteralTorus&&rows.every(j=>j.tangent);
  const oppositeFails=quarter&&sign(-det)!==-sign0;
  return {face:f.face,storedFace:f.stored,surface:s.index,sign:sign0,quarter,quarterDirected:fits,oppositeFails,quarterOnLiteralTorus,pass,
          ordered:[a,b].map(({z,rho,...j})=>({...j,axialSide:sign(z),radialSide:sign(rho)}))};
 });
 for(const f of faces){
  const s=S(f);
  if(s.name!=='PLANE'&&s.name!=='CYLINDER')continue;
  for(const [j] of framed(f)){
   const cn=raw(j.c,'normal'),C0=raw(j.c,'centre'),[r]=raw(j.c,'radius',1);
   const A=s.name==='PLANE'?raw(s,'normal'):raw(s,'axis');
   if(s.name==='PLANE'){
    const d=dot(subtract(C0,O(f)),A);
    if(d||!zero(cross(A,cn)))failures.push({face:f.face,storedFace:f.stored,edge:j.e,support:s.name,
       exactFrameParallel:zero(cross(A,cn)),axialPlaneDotSign:sign(d),wholeRingPlaneDistanceMetres:zero(cross(A,cn))?planeBin(d,A):null});
   }else{
    const [R]=raw(s,'radius',1),sameAxis=zero(cross(A,cn))&&zero(cross(subtract(C0,O(f)),A));
    if(!sameAxis||r!==R)failures.push({face:f.face,storedFace:f.stored,edge:j.e,support:s.name,coaxial:sameAxis,radiusSign:sign(r-R),wholeRingCylinderDistanceMetres:sameAxis?radiusBin(r-R):null});
   }
  }
 }
 return {status:'exact local torus branch and independent whole-source support check',
         toroidal:target,otherCarrierFailures:failures};
}
