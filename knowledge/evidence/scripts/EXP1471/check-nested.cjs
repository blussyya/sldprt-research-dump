const {interval,samples}=require(R+'/src/brep/compare');
const {dot,sub,add,mul,cross,norm,dist}=G;
function certify(s,c){
 const q=sub(c.c,s.p),a=mul(c.x,c.r1),b=mul(cross(c.n,c.x),c.r2);
 if(s.type==='plane')return {offset:dot(q,s.n),error:Math.hypot(dot(a,s.n),dot(b,s.n))};
 const perp=x=>sub(x,mul(s.a,dot(s.a,x))),Q=perp(q),A=perp(a),B=perp(b);
 const aa=dot(A,A),bb=dot(B,B),mid=dot(Q,Q)+(aa+bb)/2;
 const spread=2*Math.abs(dot(Q,A))+2*Math.abs(dot(Q,B))+Math.abs(aa-bb)/2+Math.abs(dot(A,B));
 const high=Math.sqrt(mid+spread),low=Math.sqrt(Math.max(0,mid-spread));
 return {offset:Math.sqrt(mid)-s.r,error:Math.max(high-Math.sqrt(mid),Math.sqrt(mid)-low)};
}
function sampleEdge(e,M){
 if(e.curve.type==='intersection')return {kind:'chart',P:e.curve.chart};
 let c=e.curve;while(c.type==='trimmed')c=c.basis;
 if(!['line','circle','ellipse','bspline'].includes(c.type))return {kind:c.type,P:[]};
 return {kind:'native',P:samples(interval(e,M.vertices),16)};
}
function test(f,M){
 const b=f.surface,c=b.spine.type==='trimmed'?b.spine.basis:b.spine,r=Math.abs(b.range[0]), rows=b.surfaces.map(s=>certify(s,c));
 const spans=[b.start,b.end].map(l=>l?.p?{type:l.type,arity:l.hvec.length,toSpine:dist(l.p,G.curvePoint(c,G.curveProject(c,l.p).t))}:null);
 const rims=[],sections=[],caps=[b.start?.p,b.end?.p].filter(Boolean);
 const peers=M.faces.filter(q=>q.id!==f.id);
 for(const l of f.loops)for(const k of l.coedges){
  const e=M.edges.get(k.edge);
  const j=b.surfaces.findIndex(s=>peers.some(q=>q.surface.node===s.node&&q.loops.some(x=>x.coedges.some(y=>y.edge===e.id))));
  if(j<0){
   let z=e.curve;while(z.type==='trimmed')z=z.basis;
   if(z.type==='circle'){
    const t=G.curveProject(c,z.c).t,T=G.unit(G.curveTangent(c,t));
    const centreOnSpine=dist(z.c,G.curvePoint(c,t));
    const vertexErrors=(e.v??[]).filter(x=>x!==null).map(i=>{
     const p=M.vertices.get(i).p,D=sub(p,z.c);
     return [Math.abs(dot(D,z.n)),Math.abs(norm(D)-r)];
    });
    let orientedArc=null;
    if(e.v?.every(k=>k!==null)&&e.v[0]!==e.v[1]){
     const V=(k.sense?e.v:e.v.slice().reverse()).map(i=>M.vertices.get(i).p);
     const Q=b.surfaces.map((s,i)=>sub(z.c,mul(G.surfaceDistance(s,z.c).n,rows[i].offset)));
     const direct=Math.max(dist(V[0],Q[0]),dist(V[1],Q[1])),swap=Math.max(dist(V[0],Q[1]),dist(V[1],Q[0]));
     const target=direct<swap?Q:Q.slice().reverse(),I=interval(e,M.vertices),sign=k.sense===e.sameSense?1:-1;
     const h=target.map(q=>G.curveProject(z,q).t),tau=G.TAU,wrap=t=>((t%tau)+tau)%tau;
     const sweep=wrap(sign*(h[1]-h[0]));
     const boundary=M.faces.filter(g=>g.id!==f.id&&g.loops.some(l=>l.coedges.some(y=>y.edge===e.id))).map(g=>({face:g.id,type:g.surface.type,ownSupports:g.surface.surfaces?.map(s=>s.node)}));
     const endpointAdj=(k.sense?e.v:e.v.slice().reverse()).map(v=>{
      return f.loops.flatMap(l=>l.coedges).filter(y=>y.edge!==e.id&&M.edges.get(y.edge).v?.includes(v)).map(y=>{
       const m=M.edges.get(y.edge),t=m.curve.type==='trimmed'?m.curve.basis:m.curve;
       const point=M.vertices.get(v).p;
       const witness=t.type==='intersection'?{
        startLimitError:t.start?.p?dist(point,t.start.p):null,endLimitError:t.end?.p?dist(point,t.end.p):null,
        nearestChart:t.chart.length?Math.min(...t.chart.map(q=>dist(point,q))):null,
        planeError:t.surfaces.filter(s=>s.type==='plane').map(s=>Math.abs(G.surfaceDistance(s,point).d)),
        nestedBlend:t.surfaces.filter(s=>s.type==='blendBound').map(s=>[s.node,s.blend.node])
       }:null;
       return {edge:y.edge,kind:t.type,curveSupports:t.surfaces?.map(s=>s.type),witness,peers:M.faces.filter(g=>g.id!==f.id&&g.loops.some(l=>l.coedges.some(w=>w.edge===y.edge))).map(g=>[g.id,g.surface.type,g.surface.node])};
      });
     });
     orientedArc={pointToContacts:V.map(v=>Q.map(q=>dist(v,q))),boundary,endpointAdj,ownSupports:b.surfaces.map(s=>s.node),endpointFit:Math.min(direct,swap),alternateEndpointFit:Math.max(direct,swap),sweep,
         nativeSweep:I.t1-I.t0,reversedSweep:tau-sweep};
    }
    sections.push({orientedArc,edge:e.id,kind:z.type,centreOnSpine,radiusError:Math.abs(z.r-r),
      axisCross:norm(cross(T,z.n)),minLimit:caps.length?Math.min(...caps.map(p=>dist(p,z.c))):null,vertexErrors});
   }else if(z.type==='intersection'){
    const W=z.chart.map(p=>{const t=G.curveProject(c,p).t,q=G.curvePoint(c,t);return Math.abs(dist(p,q)-r);});
    sections.push({edge:e.id,kind:z.type,chartN:W.length,maxOffsetError:W.length?Math.max(...W):null});
   }else sections.push({edge:e.id,kind:z.type});
   continue;
  }
  const s=b.surfaces[j],d=rows[j].offset,{kind,P}=sampleEdge(e,M);if(!P.length)continue;
  const U=P.map(p=>{const D=G.surfaceDistance(s,p);if(!D.n)return null;const x=add(p,mul(D.n,d));const y=sub(p,mul(D.n,d));return [Math.abs(D.d),dist(x,G.curvePoint(c,G.curveProject(c,x).t)),dist(y,G.curvePoint(c,G.curveProject(c,y).t))];}).filter(Boolean);
  const capDistance=P.length? [P[0],P.at(-1)].map(p=>{
   const D=G.surfaceDistance(s,p);return D.n?caps.map(x=>dist(x,add(p,mul(D.n,d)))):null;
  }):[];
  if(U.length)rims.push({capDistance,edge:e.id,peer:j,kind,points:U.length,maxSupport:Math.max(...U.map(x=>x[0])),maxSpine:Math.max(...U.map(x=>x[1])),wrongSideMax:Math.max(...U.map(x=>x[2]))});
 }
 return {face:f.id,surface:b.node,radius:r,senses:b.senses,spineSense:b.spineSense,rows,spans,rims,sections};
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group||!h.startsWith('0739c559'))continue;
 proof.delete(h);const M=graph(raw,q),rows=[];
 for(const f of M.faces){const b=f.surface;
  if(b.type==='blend'&&b.blendType==='R'&&Math.abs(b.range[0])===Math.abs(b.range[1])&&
     (b.spine.type==='trimmed'?b.spine.basis:b.spine).type==='ellipse'&&b.surfaces.every(s=>['cylinder','plane'].includes(s.type))){
   const supports=b.surfaces.map(s=>s.type).sort().join('/');
   if(supports.startsWith('cylinder'))rows.push({supports,...test(f,M)});
  }
 }
 if(rows.length)result.push({h,group,code:q.code,rows});
}
console.log(JSON.stringify({parts:result.sort((a,b)=>a.h.localeCompare(b.h)),unmatched:proof.size}));
