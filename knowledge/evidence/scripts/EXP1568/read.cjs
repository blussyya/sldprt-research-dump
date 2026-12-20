const RRR=[];
const target=new Map([['0d68d32df4721e0f8c092a7ee104359aac8b69741e39835335baba46201799aa',[892,934,2306,2307]],
['60f842350752b4e21f7e61d68c032d956df1da264d8b17c56925b2bab8deffc2',[1419]]]);
function exactEq(a,b){return JSON.stringify(a)===JSON.stringify(b);}
function legitimateLoop(N,a){
 const l=N.get(a.values.loop);if(l?.name!=='LOOP')return null;
 const seen=new Set();let x=l.values.fin;
 while(x&&!seen.has(x)){
  seen.add(x);const q=N.get(x),f=N.get(q?.values.forward),b=N.get(q?.values.backward);
  if(q?.name!=='FIN'||q.values.loop!==l.index||f?.values.backward!==x||b?.values.forward!==x)return null;
  x=q.values.forward;
 }
 return x===l.values.fin&&seen.has(a.index)?l:null;
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group||!target.has(h))continue;const needed=target.get(h);target.delete(h);
 const g=graph(raw,q),ns=g.sourceParsed.nodes,N=new Map(ns.map(n=>[n.index,n])),hidden=new Set(g.sourceParsed.hidden??[]);
 const E=new Map(),V=new Map();
 let next=ns.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 for(const [type,map]of [[14,new Map()],[16,E],[18,V]]){
   const owner=n=>type===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
   const seen=new Set();
   for(const n of ns.filter(n=>n.type===type).sort((a,b)=>hidden.has(owner(a))-hidden.has(owner(b))||a.index-b.index)){
      const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
      if(!hidden.has(owner(n)))map.set(id,n);
   }
 }
 for(const e of g.edges.values()){
    if(e.tolerant||!needed.includes(e.id))continue;
    let cv=e.curve,depth=0;while(cv.type==='trimmed'){cv=cv.basis;depth++;}
    if(cv.type!=='bspline'||cv.dim!==3)continue;
    const r={h,group,code:q.code,config:q.sel.selected,edge:e.id,depth};
    const raw=E.get(e.id),primary=N.get(raw?.values.curve);
    const end=x=>RRR.push({...r,...x});
    if(depth>1){end({status:'nested wrapper'});continue;}
    const basis=depth===1?N.get(primary?.values.basis_curve):primary;
    if(primary?.name!==(depth?'TRIMMED_CURVE':'B_CURVE')||basis?.name!=='B_CURVE'||
       primary.values.node_id!==e.curve.node||basis.values.node_id!==cv.node){end({status:'raw carrier binding'});continue;}
    const p=N.get(raw.values.fin),o=N.get(p?.values.other),body=N.get(raw.values.owner);
    if(p?.name!=='FIN'||o?.name!=='FIN'||p.values.sense!=='+'||o.values.sense!=='-'||o.values.other!==p.index||
      p.values.edge!==raw.index||o.values.edge!==raw.index||body?.name!=='BODY'){end({status:'raw reciprocal FIN binding'});continue;}
    const fs=[];
    let invalid=false;
    for(const v of [p,o]){
      const lo=legitimateLoop(N,v),face=N.get(lo?.values.face),s=N.get(face?.values.surface);
      if(!lo||face?.name!=='FACE'||![face.values.shell,face.values.front_shell].some(k=>N.get(k)?.values.body===body.index)||!s){invalid=true;break;}
      let geo=null;
      if(['PLANE','CYLINDER'].includes(s.name)){const x=s.values;geo={p:x.pvec,a:x.normal??x.axis,x:x.x_axis,r:x.radius??null};}
      if(s.name==='B_SURFACE'){
        const b=N.get(s.values.nurbs).values, kv=(m,k)=>[N.get(m).values.mult,N.get(k).values.knots];
        geo={degree:[b.u_degree,b.v_degree],grid:[b.n_u_vertices,b.n_v_vertices],dim:b.vertex_dim,rational:b.rational,
            knots:[kv(b.u_knot_mult,b.u_knots),kv(b.v_knot_mult,b.v_knots)],controls:N.get(b.bspline_vertices).values.vertices,
            closure:[b.u_closed,b.v_closed,b.u_periodic,b.v_periodic]};
      }
      fs.push({fin:v.index,face:face.values.node_id,loop:lo.index,type:s.name,signature:geo,surface:s.values.node_id,rawSurface:s.index,body:body.index,orientation:v.values.sense,curveOverride:N.get(v.values.curve)?.name??null});
    }
    if(invalid){end({status:'raw LOOP or face owner failure'});continue;}
    const der=N.get(basis.values.nurbs),v=der?.values;
    if(!v){end({status:'missing raw basis geometry'});continue;}
    const xyz=N.get(v.bspline_vertices)?.values.vertices,knots=N.get(v.knots)?.values.knots,mult=N.get(v.knot_mult)?.values.mult;
    if(!xyz||!knots||!mult){end({status:'missing raw controls or knots'});continue;}
    const a=[o.values.vertex||0,p.values.vertex||0],vr=[];
    let ok=true;
    for(let i=0;i<2;i++){
      if(!a[i]){if(e.v?.[i]!=null)ok=false;vr.push(null);continue;}
      const rs=N.get(a[i]),w=N.get(rs?.values.point),key=e.v?.[i];
      if(rs?.name!=='VERTEX'||w?.name!=='POINT'||V.get(key)?.index!==rs.index||!exactEq(g.vertices.get(key)?.p,w.values.pvec)){ok=false;break;}
      vr.push(w.values.pvec);
    }
    if(!ok){end({status:'raw vertex order mismatch'});continue;}
    const d={periodic:v.periodic,closed:v.closed,degree:v.degree,dim:v.vertex_dim,nc:v.n_vertices,rat:v.rational,xyz,knots,mult};
    end({status:'bound 3D B_CURVE',basis:basis.values.node_id,wrapper:depth?primary.values.node_id:null,fs,
      topology:a[0]===a[1]?(a[0]?'same raw vertex':'vertexless'):a.some(x=>!x)?'one missing vertex':'two distinct vertices',
      sense:e.sameSense,flags:[primary.values.sense,basis.values.sense],
      params:depth?[primary.values.parm_1,primary.values.parm_2]:null,
      wp:depth?[primary.values.point_1,primary.values.point_2]:null,c:d,vr});
 }
}
assert.equal(target.size,0);assert.equal(RRR.length,5);
console.log(JSON.stringify(RRR.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
