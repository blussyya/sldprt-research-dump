function sheet(M,P,N,F,E,V,B,f){
 const fail=(status,t={})=>({status,...t});
 const walk=(start,kind,n,p,w)=>{
   const seen=new Set(),r=[];
   for(let i=start,last=0;i;){
     const x=N.get(i);
     if(seen.has(i)||x?.name!==kind||x.values[p]!==last||!w(x))return null;
     seen.add(i);r.push(i);last=i;i=x.values[n];
   }
   return r;
 };
 const eqset=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(x=>b.includes(x));
 const r=N.get(B.values.region), sh=N.get(r?.values.shell), f0=F.get(f.id);
 if(r?.name!=='REGION'||r.values.type!=='V'||r.values.body!==B.index||r.values.next||r.values.previous||
    sh?.name!=='SHELL'||sh.values.body!==B.index||sh.values.region!==r.index||sh.values.next||
    sh.values.edge||sh.values.vertex||sh.values.face!==f0?.index||sh.values.front_face!==f0.index||
    f0.values.shell!==sh.index||f0.values.front_shell!==sh.index||
    f0.values.next||f0.values.previous||f0.values.next_front||f0.values.previous_front)
      return fail('not one native sheet face with both sides in the same shell');
 const ownedRegions=P.nodes.filter(x=>x.name==='REGION'&&x.values.body===B.index);
 const ownedShells=P.nodes.filter(x=>x.name==='SHELL'&&x.values.body===B.index);
 if(ownedRegions.length!==1||ownedShells.length!==1||B.values.shell!==sh.index)
      return fail('additional native sheet regions or shell');
 const re=walk(B.values.edge,'EDGE','next','previous',x=>x.values.owner===B.index);
 const rv=walk(B.values.vertex,'VERTEX','next','previous',x=>x.values.owner===B.index);
 const by=kind=>P.nodes.filter(x=>x.name===kind&&x.values.owner===B.index).map(x=>x.index);
 if(!re||!rv||!eqset(re,by('EDGE'))||!eqset(rv,by('VERTEX')))
     return fail('incomplete BODY edge or vertex chain');
 const edges=new Set(), vertices=new Set(),active=new Set(),opposed=new Set(),inactive={};
 let p=f0.values.loop;
 for(const dl of f.loops){
    const l=N.get(p),L=[];let q=l?.values.fin;
    if(l?.name!=='LOOP'||l.values.face!==f0.index||!dl.coedges.length)return fail('unknown raw sheet loop');
    for(const k of dl.coedges){
       const e=E.get(k.edge),a=N.get(q),o=N.get(a?.values.other);
       if(e?.name!=='EDGE'||e.values.owner!==B.index||edges.has(e.index)||a?.name!=='FIN'||active.has(a.index)||
          a.values.loop!==p||a.values.edge!==e.index||o?.name!=='FIN'||o.values.other!==a.index||
          o.values.edge!==e.index||a.values.sense===o.values.sense||k.sense!==(a.values.sense==='+')||
          e.values.fin!==(k.sense?a.index:o.index)||o.values.loop||a.values.curve||o.values.curve||opposed.has(o.index))
            return fail('not exactly one active sheet FIN and one unlooped opposed FIN',{edge:k.edge,
              guard:{activeAuxiliary:!!a?.values.curve,opposedAuxiliary:!!o?.values.curve,opposedLoop:!!o?.values.loop,
                     owned:e?.values.owner===B.index,carrier:N.get(e?.values.curve)?.name??null}});
       const x=M.edges.get(k.edge);
       if(!['LINE','CIRCLE'].includes(N.get(e.values.curve)?.name)||x.tolerant||x.pcurves.length)
            return fail('not a direct LINE or CIRCLE sheet carrier',{edge:k.edge});
       const ends=[o.values.vertex,a.values.vertex];
       if(ends[0]||ends[1]){
          if(!ends.every(i=>rv.includes(i)))return fail('sheet boundary vertex not owned by sheet',{edge:k.edge});
          for(const i of ends)vertices.add(i);
       }
       const mode=[o.values.forward,o.values.backward].map(i=>i===0?'null':i===o.index?'self':'native-linked').join('/');
       if(mode!=='null/null')return fail('unlooped opposed FIN has linked chain',{edge:k.edge,mode});
       inactive[mode]=(inactive[mode]??0)+1;
       active.add(a.index);opposed.add(o.index);edges.add(e.index);L.push(a);
       q=a.values.forward;
    }
    if(q!==L[0].index||L.some((x,j)=>x.values.backward!==L[(j+L.length-1)%L.length].index))
        return fail('active FIN loop chain incomplete');
    p=l.values.next;
 }
 if(p||!eqset(re,[...edges])||!eqset(rv,[...vertices])||
    P.nodes.some(x=>x.name==='FIN'&&edges.has(x.values.edge)&&!active.has(x.index)&&!opposed.has(x.index)))
      return fail('not a complete sheet boundary carrier inventory');
 const g=check(f,M,N,F,E,V);
 if(g.extended?.status!=='strict simple-loop containment')return fail('literal sheet support or loop geometry refused',
     {topologyComplete:true,geometryStatus:g.extended?.status??g.contain?.status??g.status,geometryWhere:g.where??null,
      exactOffPlane:g.exactOffPlane??null,edgeCount:edges.size,vertexCount:vertices.size,activeCount:active.size,inactive});
 return {status:'exact one-face open planar sheet',topologyComplete:true,region:r.index,shell:sh.index,face:f.id,
     edgeCount:edges.size,vertexCount:vertices.size,activeCount:active.size,inactive,
     outline:g.extended.outer,holes:g.extended.holes,loopDigests:g.loops.map(x=>x.chainDigest)};
}
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 for(const b of P.nodes.filter(x=>x.name==='BODY'&&x.values.body_type===3&&!(P.hidden??[]).includes(x.index))){
    const f=M.faces.filter(x=>x.body===b.index);
    const base={h,group,config:q.sel.selected,code:q.code,body:b.index,faceCount:f.length,selectedBodies:M.bodies.length};
    if(f.length!==1||f[0].surface.type!=='plane'){
      out.push({...base,status:f.length?'outside one-face literal plane scope':'sheet body has no visible native face'});continue;
    }
    out.push({...base,...sheet(M,P,N,F,E,V,b,f[0])});
 }
}
assert(proof.size===0&&out.length===120);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)));
