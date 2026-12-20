function maps(parsed,N){
 const H=new Set(parsed.hidden??[]);
 let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const M=[];
 for(const t of [14,16,18]){
  const owner=n=>t===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set(),F=new Map();
  for(const n of parsed.nodes.filter(n=>n.type===t).sort((a,b)=>H.has(owner(a))-H.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!H.has(owner(n))) F.set(id,n);
  }
  M.push(F);
 }
 return M;
}
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const subtract=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=a=>a.every(x=>x===0n);
function bcurve(N,b){
 if(b?.name!=='B_CURVE')return null;
 const k=N.get(b.values.nurbs)?.values;
 if(!k)return null;
 const {degree,n_vertices:n,vertex_dim:d}=k;
 const knots=N.get(k.knots)?.values.knots,m=N.get(k.knot_mult)?.values.mult;
 const c=N.get(k.bspline_vertices)?.values.vertices;
 if(k.periodic||k.closed||!knots||!m||!c||n<=degree||d!==(k.rational?4:3)||c.length!==n*d||
    knots.length!==m.length||m[0]!==degree+1||m.at(-1)!==degree+1||
    m.reduce((a,b)=>a+b,0)!==n+degree+1||
    !knots.every((x,i)=>Number.isFinite(x)&&(!i||knots[i-1]<x))||!c.every(Number.isFinite))return null;
 const p=Array.from({length:n},(_,i)=>({a:vec(c.slice(i*d,i*d+3)),w:k.rational?exact(c[i*d+3]):exact(1)}));
 if(p.some(x=>x.w<=0n))return null;
 return {knots,m,degree,n,p,rational:k.rational};
}
function transl(section,edge,d){
 if(edge.degree!==section.degree||edge.n!==section.n||!eq(edge.knots,section.knots)||!eq(edge.m,section.m))return null;
 if(edge.p.some((x,i)=>x.w!==section.p[i].w))return null;
 const v=edge.p[0].a.map((x,k)=>x-section.p[0].a[k]), w=edge.p[0].w;
 if(!zero(cross(v,d)))return null;
 if(edge.p.some((x,i)=>x.a.some((y,k)=>(y-section.p[i].a[k])*w!==v[k]*x.w)))return null;
 return {v,w};
}
function patch(M,N,F,E,V,f){
 const bad=(status,t={})=>({face:f.id,status,...t});
 const own=F.get(f.id),s=N.get(own?.values.surface),sec=N.get(s?.values.section),v=s?.values;
 if(s?.name!=='SWEPT_SURF'||s.values.node_id!==f.surface.node)return bad('not bound to literal SWEPT_SURF');
 const rawSection=sec?.name??null,section=bcurve(N,sec), hasRational=!!N.get(sec?.values.nurbs)?.values.rational;
 const info={rawSection,hasRational};
 if(!section)return bad('sweep basis is not a guarded positive-weight clamped B_CURVE',info);
 if(!v.sweep.every(Number.isFinite)||!Number.isFinite(v.scale)||!v.scale)return bad('invalid literal sweep frame',info);
 const d=vec(v.sweep);
 if(zero(d))return bad('zero literal sweep direction',info);
 if(f.loops.length!==1||f.loops[0].coedges.length!==4)return bad('not one four-FIN sweep loop',info);
 const l=N.get(own.values.loop);
 if(l?.name!=='LOOP'||l.values.face!==own.index||l.values.next)return bad('raw FACE LOOP scope mismatch',info);
 let i=l.values.fin;
 const list=[];
 for(const ce of f.loops[0].coedges){
    const fin=N.get(i),e=E.get(ce.edge),q=M.edges.get(ce.edge), peer=N.get(fin?.values.other),c=N.get(e?.values.curve),
        neighbor=N.get(N.get(peer?.values.loop)?.values.face);
    const nbody=N.get(neighbor?.values.shell)?.values.body||N.get(neighbor?.values.front_shell)?.values.body;
    if(fin?.name!=='FIN'||peer?.name!=='FIN'||peer.values.other!==fin.index||fin.values.loop!==l.index||
       fin.values.edge!==e?.index||peer.values.edge!==e.index||e.values.owner!==f.body||nbody!==f.body||
       fin.values.sense===peer.values.sense||ce.sense!==(fin.values.sense==='+')||
       e.values.fin!==(ce.sense?fin.index:peer.index)||fin.values.curve||peer.values.curve||q.tolerant||q.pcurves.length||
       N.get(fin.values.forward)?.values.backward!==fin.index||!q.v||q.v.length!==2)
        return bad('raw four-FIN incidence or auxiliary carrier refused',info);
    const ids=[peer.values.vertex,fin.values.vertex],pp=ids.map(k=>N.get(k)), pts=pp.map(k=>N.get(k?.values.point));
    const vs=ce.sense?q.v:q.v.slice().reverse();
    if(ids[0]===ids[1]||pp.some(x=>x?.name!=='VERTEX'||x.values.owner!==f.body)||
       pts.some((x,k)=>x?.name!=='POINT'||pp[k].index!==V.get(vs[k])?.index))
        return bad('native EDGE vertices do not bind',info);
    list.push({id:ce.edge,ids,xyz:pts.map(p=>vec(p.values.pvec)),type:c?.name??null,c,
       next:fin.values.forward,neighbor:neighbor?.values.node_id,sense:ce.sense});
    i=fin.values.forward;
 }
 if(i!==l.values.fin||list.some((e,i)=>e.ids[1]!==list[(i+1)%4].ids[0]))return bad('four-FIN loop does not close',info);
 const ends=list.filter(x=>x.type==='B_CURVE'),rails=list.filter(x=>x.type==='LINE');
 if(ends.length!==2||rails.length!==2||list.some((x,i)=>x.type===list[(i+1)%4].type))
     return bad('not alternating literal B_CURVE ends and LINE rails',{...info,carriers:list.map(x=>x.type)});
 const endTests=ends.map(e=>{
    const b=bcurve(N,e.c);const t=b?transl(section,b,d):null;
    const endsHere=b?[b.p[0],b.p.at(-1)]:null;
    if(endsHere&&e.sense!==(e.c.values.sense==='+'))endsHere.reverse();
    const endpointExact=endsHere?.map((p,i)=>p.a.every((x,k)=>x*exact(1)===e.xyz[i][k]*p.w))??null;
    return {id:e.id,t,endpointExact};
 });
 const railTests=rails.map(e=>{
    const p=vec(e.c.values.pvec),D=vec(e.c.values.direction),ch=subtract(e.xyz[1],e.xyz[0]);
    return {id:e.id,parallelSweep:!zero(ch)&&zero(cross(ch,d)),
      literalContainsBoth:!zero(D)&&e.xyz.every(x=>zero(cross(subtract(x,p),D))),
      senseExact:sign(dot(ch,D))===sense(e.c.values.sense)*(e.sense?1:-1)};
 });
 const t=endTests.map(x=>x.t);
 const distinct=t.every(Boolean)&&t[0].v.some((x,k)=>x*t[1].w!==t[1].v[k]*t[0].w);
 const localExact=distinct&&endTests.every(x=>x.endpointExact?.every(Boolean))&&
                  railTests.every(x=>x.parallelSweep&&x.literalContainsBoth&&x.senseExact);
 return {...bad(localExact?'exact literal four-boundary agreement':'literal sweep boundaries disagree',info),
            endTests:endTests.map(({id,t,endpointExact})=>({id,sameWordsTranslated:!!t,endpointExact})),railTests,distinct};
}
function completeCore(M,P,N,F,E,V){
 const hide=new Set(P.hidden??[]), bs=P.nodes.filter(x=>x.name==='BODY'&&!hide.has(x.index));
 if(bs.length!==1||bs[0].values.body_type!==1||bs[0].values.highest_node_id!==M.bodies[0].id)return null;
 const B=bs[0], rs=M.bodies[0].regions;
 if(rs.length!==2||rs.some(r=>r.shells.length!==1))return null;
 const so=rs.find(x=>x.type==='solid')?.shells[0],vo=rs.find(x=>x.type==='void')?.shells[0];
 if(!so||!vo||so.reversed.length||vo.faces.length)return null;
 const sets=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(x=>b.includes(x));
 const walk=(start,kind,n,p,owner)=>{
   const seen=new Set(),r=[];
   for(let i=start,last=0;i;){
     const x=N.get(i);
     if(seen.has(i)||x?.name!==kind||x.values[p]!==last||!owner(x))return null;
     seen.add(i);r.push(i);last=i;i=x.values[n];
   }return r;
 };
 const rg=walk(B.values.region,'REGION','next','previous',x=>x.values.body===B.index);
 const sf=N.get(so.index),vf=N.get(vo.index);
 if(!rg||rg.length!==2||!sets(rg,[sf?.values.region,vf?.values.region])||
    N.get(sf.values.region)?.values.type!=='S'||N.get(vf.values.region)?.values.type!=='V'||
    sf.name!=='SHELL'||vf.name!=='SHELL'||sf.values.next||vf.values.next||sf.values.body!==B.index||
    B.values.shell!==sf.index||sf.values.front_face||vf.values.face)return null;
 const guard=f=>f.values.shell===sf.index&&f.values.front_shell===vf.index;
 const rawFaces=M.faces.map(f=>F.get(f.id)?.index);
 const s=walk(sf.values.face,'FACE','next','previous',guard),r=walk(vf.values.front_face,'FACE','next_front','previous_front',guard);
 const e=walk(B.values.edge,'EDGE','next','previous',x=>x.values.owner===B.index);
 const t=walk(B.values.vertex,'VERTEX','next','previous',x=>x.values.owner===B.index);
 if(!s||!r||!e||!t||!sets(s,r)||!sets(s,rawFaces)||
    !sets(e,[...M.edges.keys()].map(id=>E.get(id)?.index))||
    !sets(t,[...M.vertices.keys()].map(id=>V.get(id)?.index)))return null;
 return {body:B.index,solidRegion:sf.values.region,voidRegion:vf.values.region,faces:s.length,edges:e.length,vertices:t.length};
}
function exactPlaneEvidence(M,N,F,E,V){
 const cases=[];
 for(const f of M.faces.filter(x=>x.surface.type==='plane')){
    const rf=F.get(f.id),pl=N.get(rf?.values.surface);if(pl?.name!=='PLANE')continue;
    const n=vec(pl.values.normal),o=vec(pl.values.pvec),U=exact(1);
    if(zero(n))continue;
    for(const ce of f.loops.flatMap(l=>l.coedges)){
       const raw=E.get(ce.edge),q=M.edges.get(ce.edge),c=N.get(raw?.values.curve);
       if(!['LINE','B_CURVE'].includes(c?.name)||q.pcurves.length||q.tolerant||q.v?.length!==2)continue;
       const a=N.get(raw.values.fin),b=N.get(a?.values.other);
       if(a?.name!=='FIN'||b?.name!=='FIN'||a.values.other!==b.index||b.values.other!==a.index||
          a.values.edge!==raw.index||b.values.edge!==raw.index||a.values.sense!=='+'||b.values.sense!=='-'||
          N.get(N.get((ce.sense?a:b).values.loop)?.values.face)?.index!==rf.index||a.values.curve||b.values.curve||
          b.values.vertex!==V.get(q.v[0])?.index||a.values.vertex!==V.get(q.v[1])?.index)continue;
       const pts=q.v.map(k=>N.get(N.get(V.get(k)?.index)?.values.point)).map(x=>x?.name==='POINT'?vec(x.values.pvec):null);
       if(pts.some(x=>!x))continue;
       const vertexTests=pts.map(x=>dot(n,subtract(x,o))===0n);
       const spline=bcurve(N,c);
       const linear=c.name==='LINE'?{literalSupport:dot(n,vec(c.values.direction))===0n&&dot(n,subtract(vec(c.values.pvec),o))===0n,
         exactLineVertices:pts.map(x=>zero(cross(subtract(x,vec(c.values.pvec)),vec(c.values.direction))))}:null;
       const shape=spline?{homogeneousCoplanar:spline.p.every(p=>dot(n,p.a.map((x,k)=>x*U-o[k]*p.w))===0n),
         controls:spline.n}:null;
       cases.push({face:f.id,edge:ce.edge,kind:c.name,vertexTests,linear,shape});
    }
 }
 return cases;
}
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.bodies!==1)continue;
 const M=graph(raw,q);
 if(M.bodies[0]?.type!=='solid')continue;
 const P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 const sf=M.faces.filter(x=>x.surface.type==='swept');
 const ellipse=[...M.edges].flatMap(([id,e])=>{
    const c=N.get(E.get(id)?.values.curve), k=c?.name==='TRIMMED_CURVE'?N.get(c.values.basis_curve):c;
    return k?.name==='ELLIPSE'&&k.values.major_radius!==k.values.minor_radius?[{id,wrapped:k!==c}]:[];
 });
 if(!sf.length&&!ellipse.length)continue;
 const faceTypes={};for(const f of M.faces)faceTypes[f.surface.type]=(faceTypes[f.surface.type]??0)+1;
 const swept=sf.map(f=>patch(M,N,F,E,V,f)), allSweptExact=!!swept.length&&swept.every(p=>p.status==='exact literal four-boundary agreement');
 const core=sf.length?completeCore(M,P,N,F,E,V):null;
 const planes=allSweptExact&&core?exactPlaneEvidence(M,N,F,E,V):[];
 out.push({h,group,code:q.code,config:q.sel.selected,faceTypes,ellipse,swept,core,allSweptExact,planes});
}
assert(!proof.size);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
