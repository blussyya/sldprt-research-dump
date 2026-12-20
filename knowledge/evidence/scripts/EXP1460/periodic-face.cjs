const {interval,samples}=require(R+'/src/brep/compare');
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
   if(s.type!=='torus'||Math.abs(U)+Math.abs(V)!==1||l.coedges.length!==1||types[0]!=='circle')return null;
   const e=M.edges.get(l.coedges[0].edge);
   if(e.curve.type!=='circle'||(e.v&&e.v[0]!==e.v[1]))return null;
   const c=e.curve,[u,v]=L[0],rad=G.add(G.mul(s.x,Math.cos(u)),G.mul(G.cross(s.a,s.x),Math.sin(u)));
   const center=G.add(s.c,U?G.mul(s.a,s.r*Math.sin(v)):G.mul(rad,s.R));
   const normal=U?s.a:G.cross(s.a,rad), radius=U?s.R+s.r*Math.cos(v):s.r;
   const T=U?vs:us;
   return {c:U?v:u,degree:U||V,axis:U?0:1,centreError:G.dist(center,c.c),
           normalError:G.norm(G.cross(c.n,normal)),radiusError:Math.abs(c.r-radius),
           crossSpread:Math.max(...T)-Math.min(...T)};
  };
  return {wv:[U,V],range:[Math.min(...vs),Math.max(...vs)],closure,residual,maxJump,area,types,iso:torusIso()};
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
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);const M=graph(raw,q),rows=[];for(const f of M.faces)if(['cone','cylinder','torus'].includes(f.surface.type))rows.push(face(f,M,+(process.env.FIN_STEPS??24)));if(rows.length)result.push({h,group,code:q.code,rows});}const census={}; for(const p of result)for(const r of p.rows){const k=JSON.stringify([p.group,r.s,r.loops.map(l=>l.wv??l.refuse).sort(),!!r.repeated]);census[k]=(census[k]??0)+1;} const parts=result.map(p=>({...p,rows:p.rows.filter(r=>r.s==="torus"&&r.loops.length===2&&r.loops.every(l=>l.wv)).map(r=>({...r}))})).filter(p=>p.rows.length).sort((a,b)=>a.h.localeCompare(b.h)); console.log(JSON.stringify({unmatchedFixtureHashes:proof.size,matchedParts:result.length,census:Object.entries(census).sort(),parts}));
