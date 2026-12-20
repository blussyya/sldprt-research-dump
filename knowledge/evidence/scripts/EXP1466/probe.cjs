const {interval,samples}=require(R+'/src/brep/compare');
const eventEps=+(process.env.EVENT_EPS??1e-9);
assert(eventEps>0&&eventEps<=1e-8);
const finiteCurves=new Set(['line','circle','ellipse']);
function face(f,M,N){
 const s=f.surface, ids=f.loops.flatMap(l=>l.coedges.map(c=>c.edge)), repeated=ids.length-new Set(ids).size;
 const loops=f.loops.map(l=>{
  if(!l.coedges.length)return {refuse:'vertex loop'};
  let P=[],types=[];
  for(const c of l.coedges){
   const e=M.edges.get(c.edge),b=e.curve.type==='trimmed'?e.curve.basis:e.curve;
   types.push(b.type);
   if(!finiteCurves.has(b.type)||e.tolerant)return {refuse:b.type};
   const I=interval(e,M.vertices),xyz=samples(I,N);
   if(!Number.isFinite(I.t0)||!Number.isFinite(I.t1)||I.t0===I.t1)return {refuse:'edge interval'};
   if(c.sense!==e.sameSense)xyz.reverse();
   if(e.v?.every(x=>x!==null)&&e.v[0]!==e.v[1]){
     const V=(c.sense?e.v:e.v.slice().reverse()).map(i=>M.vertices.get(i).p);
     if(Math.max(G.dist(V[0],xyz[0]),G.dist(V[1],xyz.at(-1)))>1e-7)return {refuse:'FIN endpoint'};
   }
   P.push(xyz);
  }
  const closure=Math.max(...P.map((q,i)=>G.dist(q.at(-1),P[(i+1)%P.length][0])));
  if(closure>1e-7)return {refuse:'FIN join'};
  const residual=Math.max(...P.flat().map(p=>Math.abs(G.surfaceDistance(s,p).d)));
  if(!(residual<=1e-7))return {refuse:'support residual'};
  const uv=P.flatMap((q,i)=>i?q.slice(1):q).map(p=>G.surfaceInverse(s,p));
  const L=[[uv[0].u,uv[0].v]];
  let maxJump=0;
  for(let i=1;i<uv.length;i++){
   const a=uv[i-1],b=uv[i],j=b.u-a.u,k=b.v-a.v;
   const u=Math.atan2(Math.sin(j),Math.cos(j)),v=s.type==='torus'?Math.atan2(Math.sin(k),Math.cos(k)):k;
   maxJump=Math.max(maxJump,Math.abs(u),s.type==='torus'?Math.abs(v):0);
   L.push([L.at(-1)[0]+u,L.at(-1)[1]+v]);
  }
  if(maxJump>1)return {refuse:'angular sampling'};
  const du=L.at(-1)[0]-L[0][0],dv=L.at(-1)[1]-L[0][1];
  const U=Math.round(du/G.TAU),V=s.type==='torus'?Math.round(dv/G.TAU):0;
  if(Math.abs(du-U*G.TAU)>1e-4||Math.abs(dv-V*G.TAU)>1e-4)return {refuse:'UV closure'};
  const us=L.map(x=>x[0]),vs=L.map(x=>x[1]),area=U||V?null:L.slice(1).reduce((n,[x,y],i)=>n+((L[i][0]-L[0][0])*(y-L[0][1])-(L[i][1]-L[0][1])*(x-L[0][0]))/2,0);
  const torusIso=()=>{
   if(s.type!=='torus'||Math.abs(U)+Math.abs(V)!==1||types.some(x=>x!=='circle'))return null;
   const C=l.coedges.map(x=>M.edges.get(x.edge).curve);
   if(C.some(c=>c.type!=='circle'))return null;
   const [u,v]=L[0],rad=G.add(G.mul(s.x,Math.cos(u)),G.mul(G.cross(s.a,s.x),Math.sin(u)));
   const center=G.add(s.c,U?G.mul(s.a,s.r*Math.sin(v)):G.mul(rad,s.R));
   const normal=U?s.a:G.cross(s.a,rad), radius=U?s.R+s.r*Math.cos(v):s.r;
   const path=U?us:vs,turn=U||V;
   let minOrientedStep=Infinity,finsAgreed=0;
   for(let j=1;j<path.length;j++)minOrientedStep=Math.min(minOrientedStep,turn*(path[j]-path[j-1]));
   for(let j=0;j<C.length;j++){
    const e=M.edges.get(l.coedges[j].edge),f=l.coedges[j],rawSign=Math.sign(G.dot(C[j].n,normal))*(f.sense===e.sameSense?1:-1);
    // For the minor ring, phi increases in the direction opposite the local azimuth axis.
    if(rawSign*(U?1:-1)===turn)finsAgreed++;
   }
   if(finsAgreed!==C.length||minOrientedStep<=0)return null;
   const T=U?vs:us;
   return {c:U?v:u,degree:turn,axis:U?0:1,finsAgreed,minOrientedStep,centreError:Math.max(...C.map(c=>G.dist(center,c.c))),
           normalError:Math.max(...C.map(c=>G.norm(G.cross(c.n,normal)))),radiusError:Math.max(...C.map(c=>Math.abs(c.r-radius))),
           crossSpread:Math.max(...T)-Math.min(...T)};
  };
  return {wv:[U,V],finCount:l.coedges.length,range:[Math.min(...vs),Math.max(...vs)],closure,residual,maxJump,area,types,iso:torusIso()};
 });
 let band=null;
 if(s.type==='torus'&&loops.length===2&&loops.every(l=>l.iso)){
  const [a,b]=loops.map(l=>l.iso);
  if(a.axis===b.axis&&a.degree===-b.degree&&
     Math.max(...[a,b].flatMap(x=>[x.centreError,x.radiusError,x.normalError,x.crossSpread]))<=1e-7){
    const dir=(f.sameSense?1:-1)*(a.axis===0?1:-1), tau=2*Math.PI;
    const [lo,hi]=a.degree===dir?[a,b]:[b,a];
    const wrap=x=>((x%tau)+tau)%tau, width=wrap(hi.c-lo.c);
    if(Math.min(width,tau-width)>1e-7){
      const area=x=>a.axis===0?tau*s.r*(s.R*x+s.r*(Math.sin(lo.c+x)-Math.sin(lo.c))):tau*s.r*s.R*x;
      const A=area(width),total=tau*tau*s.R*s.r;
      const shiftedWidth=wrap(hi.c+tau*3-(lo.c-tau*2));
      band={axis:a.axis,wraps:wrap(hi.c)<wrap(lo.c),width,area:A,complementArea:total-A,fullArea:total,shiftError:Math.abs(width-shiftedWidth),
            alignedBoundarySigns:[lo.degree*dir,-hi.degree*dir],complementBoundarySigns:[hi.degree*dir,-lo.degree*dir]};
    }
  }
 }
 return {id:f.id,s:s.type,orientation:f.sameSense?1:-1,loops,repeated,band};
}
function trigExtrema(h,a,b){
 const [c,x,y]=h,p=Math.atan2(y,x),r=Math.hypot(x,y),v=t=>c+x*Math.cos(t)+y*Math.sin(t);
 const values=[v(a),v(b)], hypot=[p,p+Math.PI];
 for(const [i,t] of hypot.entries()){
  const k=Math.ceil((a-t)/G.TAU);
  if(t+k*G.TAU<=b)values.push(c+(i?-r:r));
 }
 return [Math.min(...values),Math.max(...values)];
}
function cylinderFace(face,M,n,seam){
 const s=face.surface,T=G.TAU,X=s.x,Y=G.cross(s.a,X);
 const mod=x=>((x-seam)%T+T)%T+seam;
 const tol=1e-10;
 let maxRadialEquationM2=0,maxPlaneError=0,minSlope=Infinity,maxFinJoin=0,maxVertJoin=0;
 const loops=[];
 for(const [id,l] of face.loops.entries()){
  const F=[];let prev=null,initial=null,basePoint=null,prevP=null;
  for(const f of l.coedges){
   const e=M.edges.get(f.edge),I=interval(e,M.vertices),c=I.c;
   const P=samples(I,n);if(f.sense!==e.sameSense)P.reverse();
   if(e.v?.every(i=>i!==null)&&e.v[0]!==e.v[1]){
    const V=(f.sense?e.v:e.v.slice().reverse()).map(i=>M.vertices.get(i).p);
    maxVertJoin=Math.max(maxVertJoin,G.dist(V[0],P[0]),G.dist(V[1],P.at(-1)));
   }
   if(prevP)maxFinJoin=Math.max(maxFinJoin,G.dist(prevP,P[0]));else basePoint=P[0];
   prevP=P.at(-1);
   const uv=P.map(p=>G.surfaceInverse(s,p));
   if(initial===null)initial=uv[0].u;
   let u=prev??initial;const a=u;
   let maxAngle=0;
   for(let i=1;i<uv.length;i++){const d=uv[i].u-uv[i-1].u,v=Math.atan2(Math.sin(d),Math.cos(d));u+=v;maxAngle=Math.max(maxAngle,Math.abs(v));}
   prev=u;
   if(maxAngle>0.75)return {failure:'angular unwrap'};
   if(c.type==='line'){
    if(G.norm(G.cross(c.d,s.a))>1e-10||Math.abs(u-a)>1e-8)return {failure:'line not axial'};
    const v=G.sub(c.p,s.p),rho=Math.hypot(G.dot(v,X),G.dot(v,Y));
    maxRadialEquationM2=Math.max(maxRadialEquationM2,Math.abs(rho*rho-s.r*s.r));
    continue;
   }
   if(!['circle','ellipse'].includes(c.type))return {failure:'non-analytic FIN'};
   const H=G.cross(c.n,c.x),p=G.sub(c.c,s.p),r1=c.r??c.r1,r2=c.r??c.r2;
   const C=[G.dot(p,X),G.dot(p,Y)],A=[r1*G.dot(c.x,X),r1*G.dot(c.x,Y)],B=[r2*G.dot(H,X),r2*G.dot(H,Y)];
   const dot=(a,b)=>a[0]*b[0]+a[1]*b[1],det=(a,b)=>a[0]*b[1]-a[1]*b[0];
   const a2=dot(A,A),b2=dot(B,B);
   const err=Math.abs(dot(C,C)+(a2+b2)/2-s.r*s.r)+2*Math.abs(dot(C,A))+2*Math.abs(dot(C,B))+Math.abs(a2-b2)/2+Math.abs(dot(A,B));
   maxRadialEquationM2=Math.max(maxRadialEquationM2,err);
   const denom=G.dot(c.n,s.a),speed=Math.abs(det(A,B))-Math.hypot(det(C,B),det(C,A));
   if(Math.abs(denom)<1e-8||speed<=0||Math.abs(u-a)<1e-8)return {failure:'not an azimuth graph'};
   const expected=Math.sign(det(A,B))*(f.sense===e.sameSense?1:-1);
   if(Math.sign(u-a)!==expected)return {failure:'FIN parameter sign'};
   minSlope=Math.min(minSlope,speed/(s.r*s.r+err));
   const h=[G.dot(c.n,p)/denom,-s.r*G.dot(c.n,X)/denom,-s.r*G.dot(c.n,Y)/denom];
   const evalV=t=>h[0]+h[1]*Math.cos(t)+h[2]*Math.sin(t);
   maxPlaneError=Math.max(maxPlaneError,...uv.map(x=>Math.abs(evalV(x.u)-x.v)));
   F.push({id,h,dir:expected,a:Math.min(a,u),b:Math.max(a,u)});
  }
  maxFinJoin=Math.max(maxFinJoin,G.dist(prevP,basePoint));
  const d=(prev-initial)/T,w=Math.round(d);
  if(Math.abs(d-w)>1e-8||Math.abs(w)>1)return {failure:'loop winding'};
  loops.push({id,w,F});
 }
 if(Math.max(maxVertJoin,maxFinJoin,maxPlaneError)>tol||maxRadialEquationM2>1e-15)return {failure:'model agreement',maxVertJoin,maxFinJoin,maxPlaneError,maxRadialEquationM2};
 const dir=face.sameSense?1:-1, lower=loops.find(q=>q.w===dir),upper=loops.find(q=>q.w===-dir), holes=loops.filter(q=>q.w===0);
 if(!lower||!upper)return {failure:'band winding'};
 const F=loops.flatMap(q=>q.F.flatMap(e=>{
  const lo=mod(e.a), hi=lo+(e.b-e.a);
  return hi<=seam+T?[{...e,a:lo,b:hi}]:[{...e,a:lo,b:seam+T},{...e,a:seam,b:hi-T}];
 }));
 const events=[seam,...F.flatMap(e=>[e.a,e.b]),seam+T].sort((a,b)=>a-b);
 const groups=[];
 for(const t of events){
  const last=groups.at(-1);
  if(last&&t-last[0]<=eventEps)last[1]=t;
  else groups.push([t,t]);
 }
 const knot=groups.map(x=>x[0]),maxEventSpread=Math.max(...groups.map(([a,b])=>b-a));
 const slabs=[];

 if(knot.at(-1)<seam+T-eventEps)return {failure:'chart end'};
 let cells=0,withHole=0,maxHoles=0,checks=0,multiStripCells=0,maxOuterSections=0,outerArea=0,holeArea=0,minBand=Infinity,minHoleBand=Infinity,minGap=Infinity,minHoleThickness=Infinity;
 const val=(e,t)=>e.h[0]+e.h[1]*Math.cos(t)+e.h[2]*Math.sin(t);
 const minimum=(U,L,a,b)=>trigExtrema(U.h.map((x,i)=>x-L.h[i]),a,b)[0];
 const area=(e,a,b)=>s.r*(e.h[0]*(b-a)+e.h[1]*(Math.sin(b)-Math.sin(a))-e.h[2]*(Math.cos(b)-Math.cos(a)));
 for(let i=1;i<knot.length;i++){
  const a=knot[i-1],b=knot[i],m=(a+b)/2,active=F.filter(e=>m>e.a&&m<e.b);
  const outer=active.filter(e=>e.id===lower.id||e.id===upper.id).sort((x,y)=>val(x,m)-val(y,m)); 
  if(!outer.length||outer.length%2)return {failure:'unpaired outer section'};
  const strips=[];
  for(let j=0;j<outer.length;j+=2){
   const L=outer[j],U=outer[j+1];
   if(L.dir!==dir||U.dir!==-dir)return {failure:'outer FIN orientation'};
   const gap=minimum(U,L,a,b);
   if(gap < -tol||val(U,m)-val(L,m)<=1e-13)return {failure:'crossing band boundaries'};
   if(j&&minimum(L,outer[j-1],a,b)<-tol)return {failure:'interleaved outer boundaries'};
   minBand=Math.min(minBand,gap);strips.push([L,U]);outerArea+=area(U,a,b)-area(L,a,b);
  }
  if(strips.length>1)multiStripCells++;
  maxOuterSections=Math.max(maxOuterSections,strips.length);
  cells++;
  const inside=[],ownerRows=[];
  for(const q of holes){
   const u=active.filter(e=>e.id===q.id).sort((x,y)=>val(x,m)-val(y,m));
   if(!u.length)continue;
   if(u.length!==2)return {failure:'ambiguous hole section'};
   if(u[0].dir!==-dir||u[1].dir!==dir)return {failure:'hole FIN orientation'};
   const thick=minimum(u[1],u[0],a,b),width=val(u[1],m)-val(u[0],m);
   if(thick < -tol||width<=1e-13)return {failure:'crossing hole chains'};
   const fits=strips.map(([L,U])=>Math.min(minimum(u[0],L,a,b),minimum(U,u[1],a,b)));
   const margin=Math.max(...fits);
   if(margin<=tol)return {failure:'hole touches outer band'};
   holeArea+=area(u[1],a,b)-area(u[0],a,b);minHoleThickness=Math.min(minHoleThickness,thick);minHoleBand=Math.min(minHoleBand,margin);inside.push(u);ownerRows.push([q.id,fits.findIndex(x=>x>tol)]);
  }
  slabs.push({widthRadians:b-a,occupied: strips.length,owners:ownerRows});
  if(inside.length)withHole++;
  maxHoles=Math.max(maxHoles,inside.length);
  inside.sort((x,y)=>val(x[0],m)-val(y[0],m));
  for(let j=1;j<inside.length;j++){
   const margin=minimum(inside[j][0],inside[j-1][1],a,b);
   if(margin<=tol)return {failure:'overlapping hole sections'};
   minGap=Math.min(minGap,margin);checks++;
  }
 }
 if(!(outerArea>holeArea&&holeArea>0))return {failure:"integrated area"};
 return {eventEps,maxEventSpread,slabs,cells,withHole,maxHoles,checks,multiStripCells,maxOuterSections,outerArea,holeArea,faceArea:outerArea-holeArea,minBand,minHoleBand,minGap,minHoleThickness,
         maxRadialEquationM2,maxPlaneError,minSlope,maxFinJoin,maxVertJoin};
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);const M=graph(raw,q),rows=[];for(const f of M.faces)if(['cone','cylinder','torus'].includes(f.surface.type)){const z=face(f,M,+(process.env.FIN_STEPS??24)); if(z.s==='cylinder'&&z.loops.length>2&&z.loops.every(l=>l.wv)&&z.loops.some(l=>l.wv[0]===1)&&z.loops.some(l=>l.wv[0]===-1))z.membership=[0,0.173].map(seam=>cylinderFace(f,M,+(process.env.FIN_STEPS??24),seam)),z.reversedFaceControl=cylinderFace({...f,sameSense:!f.sameSense},M,+(process.env.FIN_STEPS??24),0).failure; rows.push(z);}if(rows.length)result.push({h,group,code:q.code,rows});}const parts=result.map(p=>({...p,rows:p.rows.filter(r=>(
 r.s==='torus'&&r.loops.length===2&&r.loops.every(l=>l.wv)&&r.loops.some(l=>l.finCount>1)
 ||r.s==='cylinder'&&r.loops.length>2&&r.loops.every(l=>l.wv)&&r.loops.some(l=>l.wv[0]===1)&&r.loops.some(l=>l.wv[0]===-1)
))})).filter(p=>p.rows.length).sort((a,b)=>a.h.localeCompare(b.h));
for(const p of parts)for(const r of p.rows)for(const l of r.loops){
 delete l.range;
 if(l.iso)delete l.iso.c;
}
console.log(JSON.stringify({parts,unmatchedFixtureHashes:proof.size}));
