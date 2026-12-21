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
 const check=(ok,reason,detail={})=>{
  if(!ok)throw Object.assign(new Error(reason),{nativeRefusal:true,detail});
 };
 assert(top.regions===2&&top.shells===2&&!Object.keys(top.failures).length);
 assert(top.regionShells.length===2&&top.regionShells.every(row=>row[2][0]===1&&row[2][1]===null));
 const caps=faces.filter(f=>f.surface==='plane'), walls=faces.filter(f=>f.surface==='cylinder');
 const nw=walls.length;
 assert(caps.length===2&&nw>=3&&nw<=12&&caps.length+nw===faces.length&&M.vertices.size===0&&top.vertices===0);
 const wallIndex=new Map();
 for(const f of walls){
  const s=S(f),A=raw(s,'axis'),X=raw(s,'x_axis'),[R]=raw(s,'radius',1),loops=framed(f);
  assert(sq(A)===units&&sq(X)===units&&dot(A,X)===0n&&loops.length===2&&loops.every(l=>l.length===1));
  for(const [e] of loops){
   assert(!e.a&&!e.b&&!wallIndex.has(e.e));
   wallIndex.set(e.e,{f,A,X,R,sign:signOfFace(f),origin:O(f),side:e});
  }
 }
 assert(wallIndex.size===2*nw);
 const data=caps.map(cap=>{
  const n=normal(cap),x=raw(S(cap),'x_axis');
  assert(sq(n)===units&&sq(x)===units&&dot(n,x)===0n);
  const loops=framed(cap);
  assert(loops.length===nw&&loops.every(l=>l.length===1&&!l[0].a&&!l[0].b));
  const rings=loops.map(([j])=>{
   const w=wallIndex.get(j.e);
   assert(w&&j.f===w.side.q&&j.q===w.side.f&&zero(cross(n,w.A)));
   const [r]=raw(j.c,'radius',1),c=circle(j,w.A,r,w.origin);
   const planeDot=dot(subtract(c.C,O(cap)),n), radiusDelta=r-w.R;
   if(radiusDelta||planeDot){
    const band=(v,scale)=>{
     if(!v)return null;
     const k=(v<0n?-v:v).toString(2).length-1-scale;
     return [k,k+1];
    };
    check(false,'saved whole ring disagrees with owned analytic support',
       {cap:cap.face,wall:w.f.face,curve:j.c.index,edge:j.e,
        circleMinusCylinderSign:sign(radiusDelta),wholeRingCylinderDistanceMetres:band(radiusDelta,1074),
        signedCapDistance:sign(planeDot),wholeRingCapDistanceMetres:band(planeDot,2148)});
   }
   const orientation=sign(dot(c.n,n))*c.sg;
   assert(orientation===w.sign);
   return {...c,w,orientation};
  });
  const shell=rings.filter(j=>j.orientation===1), holes=rings.filter(j=>j.orientation===-1);
  assert(shell.length===1&&holes.length===nw-1);
  const [outer]=shell, inside=[], separate=[];
  for(const h of holes){
   const M=outer.w.R-h.w.R;
   check(M>0n&&sq(subtract(outer.C,h.C))<M*M,'bore disk not strictly inside cap',{cap:cap.face,wall:h.w.f.face});
   inside.push(h.w.f.face);
  }
  for(let i=0;i<holes.length;i++)for(let k=i+1;k<holes.length;k++){
   const a=holes[i],b=holes[k],rr=a.w.R+b.w.R;
   check(sq(subtract(a.C,b.C))>rr*rr,'bore disks touch or overlap',{cap:cap.face,walls:[a.w.f.face,b.w.f.face]});
   separate.push([a.w.f.face,b.w.f.face]);
  }
  return {cap,n,outer,holes,inside,separate};
 });
 const [a,b]=data,T=subtract(b.outer.C,a.outer.C);
 assert(!zero(T)&&zero(cross(T,a.outer.w.A))&&dot(a.n,T)<0n&&dot(b.n,T)>0n);
 assert(dot(a.n,mul(T,-1))>0n&&dot(b.n,mul(T,-1))<0n);
 const match=[], registered=[];
 for(const x of [a.outer,...a.holes]){
  const y=[b.outer,...b.holes].find(r=>r.w.f.face===x.w.f.face);
  assert(y&&x.orientation===y.orientation&&x.w.R===y.w.R&&equal(add(x.C,T),y.C));
  assert(zero(cross(T,x.w.A)));
  const winding=(c,j)=>sign(dot(j.n,T))*c.sg;
  assert(winding(x.w.side,x)===x.orientation&&winding(y.w.side,y)===-y.orientation);
  match.push([x.w.f.face,x.e,y.e,x.orientation]);
  registered.push(JSON.stringify([x.orientation,String(x.w.R),[x.C.map(String),y.C.map(String)].sort()]));
 }
 const visits=faces.flatMap(f=>framed(f).flat()),by=new Map();
 for(const j of visits){const a=by.get(j.e)??[];a.push(j);by.set(j.e,a);}
 assert(by.size===2*nw&&g.nodes.filter(j=>j.type===16&&ptr(j,'owner')===body.ptr).length===2*nw);
 assert([...by.values()].every(([a,b,...c])=>b&&!c.length&&a.f===b.q&&a.q===b.f));
 const ris=[a.outer,...a.holes];
 const intrinsic={thicknessSquared:String(sq(T)),radii:ris.map(x=>[x.orientation,String(x.w.R)]).sort(),centrePairs:[]};
 for(let i=0;i<ris.length;i++)for(let j=i+1;j<ris.length;j++){
  const x=ris[i],y=ris[j],ends=[x,y].map(q=>[q.orientation,String(q.w.R)]).sort();
  intrinsic.centrePairs.push(JSON.stringify([ends,String(sq(subtract(x.C,y.C)))]));
 }
 intrinsic.centrePairs.sort();
 const unlabeledD2=[];
 for(let i=0;i<ris.length;i++)for(let j=i+1;j<ris.length;j++)unlabeledD2.push(String(sq(subtract(ris[i].C,ris[j].C))));
 unlabeledD2.sort();
 return {status:'exact native circular plate with disjoint parallel through-bores',body:body.ptr,bores:nw-1,
   caps:data.map(z=>[z.cap.face,z.outer.e,z.inside,z.separate]), matchedAxialWalls:match,
   faces:faces.length,edges:by.size,vertices:0,wrongCapDirectionRefused:true,
   placedShapeDigest:hash(JSON.stringify(registered.sort())),
   intrinsicDistanceDigest:hash(JSON.stringify(intrinsic)),
   unlabelledCentreDistanceDigest:hash(JSON.stringify(unlabeledD2)),
   intrinsicComponentDigests:Object.fromEntries(Object.entries(intrinsic).map(([k,v])=>[k,hash(JSON.stringify(v))]))};
}
