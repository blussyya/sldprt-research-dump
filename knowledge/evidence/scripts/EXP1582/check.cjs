const bandProof=new Map(JSON.parse(fs.readFileSync(process.env.BANDS)).map(x=>[x.h,x]));

function mixed(M,P,N,F,E,V,W){
 const bad=(status,x={})=>({status,...x});
 const B=M.bodies,hidden=new Set(P.hidden??[]);
 const raw=P.nodes.filter(n=>n.name==='BODY'&&!hidden.has(n.index));
 if(B.length!==1||B[0].type!=='solid'||raw.length!==1||raw[0].values.body_type!==1||B[0].id!==raw[0].values.highest_node_id)
   return bad('not one selected solid BODY');
 const body=raw[0].index,rr=B[0].regions,s=rr.filter(r=>r.type==='solid'),v=rr.filter(r=>r.type==='void');
 if(rr.length!==2||s.length!==1||v.length!==1||s[0].shells.length!==1||v[0].shells.length!==1)
   return bad('not one solid and exterior shell pair');
 const sh=s[0].shells[0],vo=v[0].shells[0];
 if(sh.reversed.length||vo.faces.length||!setEq(new Set(vo.reversed),new Set(sh.faces))||
    sh.faces.length!==M.faces.length||new Set(sh.faces).size!==M.faces.length||!M.faces.every(f=>f.body===body&&sh.faces.includes(f.id)))
   return bad('not complete selected solid and exterior face membership');
 const nr=rawChain(N,raw[0].values.region,'REGION','next','previous',x=>x.values.body===body);
 const rs=N.get(sh.index),rv=N.get(vo.index);
 if(nr?.size!==2||rs?.name!=='SHELL'||rv?.name!=='SHELL'||!nr.has(rs.values.region)||!nr.has(rv.values.region)||
    raw[0].values.shell!==rs.index||N.get(rs.values.region)?.values.type!=='S'||N.get(rv.values.region)?.values.type!=='V')
   return bad('raw solid and void shell pointers');
 const fa=new Set(M.faces.map(f=>F.get(f.id)?.index));
 const owner=x=>x.values.shell===sh.index&&x.values.front_shell===vo.index;
 const rsf=rawChain(N,rs.values.face,'FACE','next','previous',owner);
 const rvf=rawChain(N,rv.values.front_face,'FACE','next_front','previous_front',owner);
 if(!rsf||!rvf||!setEq(fa,rsf)||!setEq(fa,rvf))return bad('raw solid and reversed exterior FACE chains');
 const use=new Map(),elt=new Map(),points=new Map(),inv=new Map();
 for(const [id,e]of M.edges){
   const er=E.get(id);
   if(e.tolerant||e.pcurves.length||er?.values.owner!==body)return bad('auxiliary FIN or unowned EDGE refused');
   const c=N.get(er.values.curve);
   if(c?.name==='LINE'&&e.v?.length===2){elt.set(id,{type:'LINE',uv:e.v});continue;}
   if(c?.name!=='CIRCLE'||e.v!==null)return bad('not direct LINE or vertexless full CIRCLE');
   const z=c.values,A=vec(z.normal),X0=vec(z.x_axis),C=vec(z.centre),R=exact(z.radius);
   if(!A.some(Boolean)||!X0.some(Boolean)||dot(A,X0)!==0n||R<=0n)return bad('invalid raw circle support');
   elt.set(id,{type:'CIRCLE',A,C,R});
 }
 const rawE=rawChain(N,raw[0].values.edge,'EDGE','next','previous',x=>x.values.owner===body);
 if(!rawE||!setEq(rawE,new Set([...M.edges.keys()].map(k=>E.get(k)?.index))))return bad('raw BODY EDGE set disagreement');
 for(const [id,p]of M.vertices){
   const R=V.get(id),t=vec(p.p);
   if(R?.name!=='VERTEX'||R.values.owner!==body||!eq(N.get(R.values.point)?.values.pvec??[],p.p)||inv.has(key(t)))
     return bad('native vertex or point binding');
   points.set(id,t);inv.set(key(t),id);
 }
 if(!points.size)return bad('pure coaxial case belongs to earlier proof');
 const planes=[],walls=[];
 for(const f of M.faces){
   let source=F.get(f.id), S0=N.get(source?.values.surface);
   const loopEdges=f.loops.flatMap(l=>l.coedges);
   for(const e of loopEdges){
     if(!elt.has(e.edge))return bad('unbuilt shell EDGE');
     if(!use.has(e.edge))use.set(e.edge,[]);
     use.get(e.edge).push([f.id,e.sense]);
   }
   if(f.surface.type==='plane'){
      const r=check(f,M,N,F,E,V);
      if(r.extended?.status!=='strict simple-loop containment')return bad('exact plane loop refused',{face:f.id});
      const lines=[],circs=[],vs=new Set();
      for(const [i,l]of f.loops.entries())for(const c of l.coedges){
        const e=elt.get(c.edge);
        if(e.type==='LINE'){
          const [a,b]=c.sense?e.uv:e.uv.slice().reverse();vs.add(a);vs.add(b);
          lines.push({id:c.edge,uv:[a,b]});
        }else circs.push({...e,id:c.edge,winding:r.loops[i].winding});
      }
      planes.push({id:f.id,A:signvec(vec(S0.values.normal),r.direction),O:vec(S0.values.pvec),r,lines,circs,vs});
   }else{
      const old=W.rows.find(x=>x.face===f.id);
      if(old?.status!=='strict exact annular band'||f.loops.length!==2||loopEdges.length!==2||
         loopEdges.some(x=>elt.get(x.edge).type!=='CIRCLE'))
        return bad('exact EXP1522 cylinder side refused',{face:f.id});
      const z=S0.values;
      walls.push({id:f.id,A:vec(z.axis),R:exact(z.radius),sign:sense(z.sense)*sense(source.values.sense),
                  rings:new Set(loopEdges.map(x=>x.edge))});
   }
 }
 if(use.size!==M.edges.size||[...use.values()].some(x=>x.length!==2||x[0][0]===x[1][0]||x[0][1]===x[1][1]))
    return bad('not complete reciprocal ring and line uses');
 let attemptedPairs=0;const cert=[];
 for(let i=0;i<planes.length;i++)for(let j=i+1;j<planes.length;j++){
   const L=planes[i],U=planes[j];
   if(!L.circs.length||L.circs.length!==U.circs.length||!L.lines.length||L.lines.length!==U.lines.length||
      L.vs.size!==U.vs.size||L.r.loops.length!==U.r.loops.length||cross(L.A,U.A).some(Boolean)||dot(L.A,U.A)>=0n)
      continue;
   if([...points.keys()].some(id=>L.vs.has(id)===U.vs.has(id)))continue;
   attemptedPairs++;
   const l0=[...L.vs][0],a=points.get(l0);
   for(const u0 of U.vs){
     const d=subtract(points.get(u0),a);
     if(dot(L.A,d)>=0n||dot(U.A,d)<=0n||cross(L.A,d).some(Boolean))continue;
     const mp=new Map([...L.vs].map(k=>[k,inv.get(key(plus(points.get(k),d)))]));
     if(![...mp.values()].every(k=>U.vs.has(k)))continue;
     for(let k=0;k<3;k++){
       const trial=d.slice();trial[k]+=1n;
       assert(![...L.vs].every(id=>U.vs.has(inv.get(key(plus(points.get(id),trial))))));
     }
     const used=new Set(),linePairs=[],ringPairs=[];
     const ul=new Map(U.lines.map(l=>[pair(...l.uv),l]));
     let pass=true;
     for(const l of L.lines){
       const [a,b]=l.uv,[c,d0]=[mp.get(a),mp.get(b)];
       const u=ul.get(pair(c,d0)); 
       if(!u||u.uv[0]!==d0||u.uv[1]!==c){pass=false;break;}
       const q=use.get(l.id).find(v=>v[0]!==L.id);
       const m=planes.find(x=>x.id===q[0]);
       if(!m||m===L||m===U||used.has(m.id)||m.circs.length||m.lines.length!==4||m.r.loops.length!==1||
          dot(m.A,cross(d,subtract(points.get(b),points.get(a))))<=0n||
          !setEq(new Set(m.lines.map(v=>pair(...v.uv))),new Set([pair(a,b),pair(c,d0),pair(a,c),pair(b,d0)]))||
          !m.lines.some(x=>x.id===u.id)||!use.get(u.id).some(x=>x[0]===m.id)){
         pass=false;break;
       }
       used.add(m.id);linePairs.push([l.id,u.id,m.id]);
     }
     if(!pass)continue;
     for(const c of L.circs){
       const qq=U.circs.filter(e=>e.R===c.R&&e.winding===c.winding&&eq(e.C,plus(c.C,d)));
       if(qq.length!==1){pass=false;break;}
       const u=qq[0],id=use.get(c.id).find(v=>v[0]!==L.id)[0];
       const w=walls.find(x=>x.id===id);
       if(!w||used.has(w.id)||!w.rings.has(u.id)||!use.get(u.id).some(x=>x[0]===w.id)||
          w.sign!==c.winding||w.R!==c.R||cross(w.A,d).some(Boolean)){
         pass=false;break;
       }
       assert(-w.sign!==c.winding);
       used.add(w.id);ringPairs.push([c.id,u.id,w.id]);
     }
     if(!pass||used.size!==M.faces.length-2)continue;
     const holes=L.r.loops.length-1;
     const lineEdgeCount=[...elt.values()].filter(e=>e.type==='LINE').length;
     if(points.size-lineEdgeCount+planes.reduce((s,f)=>s+2-f.r.loops.length,0)!==2-2*holes)continue;
     cert.push({caps:[L.id,U.id],outerType:L.r.extended.outer,holes,circularHoles:L.circs.filter(x=>x.winding===-1).length,
                faces:M.faces.length,vertices:points.size,linePairs,ringPairs,
                edgeAndRingDigest:hash(Buffer.from(JSON.stringify({linePairs,ringPairs})))});
   }
 }
 return cert.length?{status:'exact mixed straight-and-round profile extrusion',certificates:cert,attemptedPairs}:
                    bad('no complete exact translated cap pair',{attemptedPairs});
}

const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 const old=bandProof.get(h);
 if(!old?.rows.some(x=>x.status==='strict exact annular band')||!q.native.vertices)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 if(!M.faces.some(f=>f.surface.type==='plane')||M.faces.some(f=>!['plane','cylinder'].includes(f.surface.type)))continue;
 assert.equal(q.sel.selected,old.config);
 result.push({h,group,code:q.code,config:q.sel.selected,...mixed(M,P,N,F,E,V,old)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h))));
