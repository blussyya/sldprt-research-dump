function polyInput(M,P,N,F,E,V){
 const fail=(status,x={})=>({status,...x});
 const hidden=new Set(P.hidden??[]);
 const raw=P.nodes.filter(n=>n.name==='BODY'&&!hidden.has(n.index));
 if(M.bodies.length!==1||M.bodies[0].type!=='solid'||raw.length!==1||
    raw[0].values.body_type!==1||raw[0].values.highest_node_id!==M.bodies[0].id)
      return fail('not one selected raw solid');
 const body=raw[0].index,rr=M.bodies[0].regions,s=rr.filter(r=>r.type==='solid'),v=rr.filter(r=>r.type==='void');
 if(rr.length!==2||s.length!==1||v.length!==1||s[0].shells.length!==1||v[0].shells.length!==1)
    return fail('not one solid and void shell pair');
 const sh=s[0].shells[0],vo=v[0].shells[0],rs=N.get(sh.index),rv=N.get(vo.index);
 const B=raw[0],rg=rawChain(N,B.values.region,'REGION','next','previous',r=>r.values.body===body);
 if(rg?.size!==2||rs?.name!=='SHELL'||rv?.name!=='SHELL'||!rg.has(rs.values.region)||!rg.has(rv.values.region)||
    B.values.shell!==rs.index||N.get(rs.values.region)?.values.type!=='S'||N.get(rv.values.region)?.values.type!=='V')
    return fail('raw solid and void shell roles');
 const owns=x=>x.values.shell===sh.index&&x.values.front_shell===vo.index;
 const sf=rawChain(N,rs.values.face,'FACE','next','previous',owns),vf=rawChain(N,rv.values.front_face,'FACE','next_front','previous_front',owns);
 const wantF=new Set(M.faces.map(f=>F.get(f.id)?.index));
 if(!sf||!vf||!setEq(wantF,sf)||!setEq(sf,vf)||!M.faces.every(f=>f.body===body)||
    sh.reversed.length||vo.faces.length||!setEq(new Set(sh.faces),new Set(vo.reversed)))
    return fail('raw reciprocal solid and void face chains');
 const er=rawChain(N,B.values.edge,'EDGE','next','previous',e=>e.values.owner===body);
 if(!er||!setEq(er,new Set([...M.edges.keys()].map(i=>E.get(i)?.index))))return fail('raw BODY edge chain mismatch');
 const seen=new Set(),pts=[];
 for(const [id,p]of M.vertices){
   const r=V.get(id),w=N.get(r?.values.point);
   if(r?.name!=='VERTEX'||r.values.owner!==body||w?.name!=='POINT'||!eq(w.values.pvec,p.p))return fail('raw VERTEX binding mismatch');
   const k=key(vec(p.p));if(seen.has(k))return fail('duplicate native point');seen.add(k);pts.push([id,p.p]);
 }
 const use=new Map(),all=[];
 for(const f of M.faces){
   const r=check(f,M,N,F,E,V);
   if(r.extended?.status!=='strict simple-loop containment'||r.loops.some(l=>l.shape!=='line polygon'))
      return fail('exact planar line-loop refused',{face:f.id});
   const rawFace=F.get(f.id),s=N.get(rawFace.values.surface),loops=[];
   for(const l of f.loops){
     const arr=[];
     for(const c of l.coedges){
       const e=M.edges.get(c.edge);
       if(e.tolerant||e.pcurves.length||e.curve.type!=='line'||e.v?.length!==2)return fail('not direct primary LINE alone');
       const [a,b]=c.sense?e.v:e.v.slice().reverse();
       arr.push([e.id,a,b]);
       if(!use.has(e.id))use.set(e.id,[]);
       use.get(e.id).push([f.id,c.sense]);
     }
     loops.push(arr);
   }
   all.push({id:f.id,n:s.values.normal.map(x=>x*r.direction),O:s.values.pvec,outer:r.outerOrdinal,
             loops,loopDigests:r.loops.map(l=>l.chainDigest)});
 }
 if(use.size!==M.edges.size||[...use.values()].some(x=>x.length!==2||x[0][0]===x[1][0]||x[0][1]===x[1][1]))
   return fail('not complete opposite shared edges');
 return {status:'eligible exact source plane shell',points:pts,faces:all};
}
const output=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.bodies!==1)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 if(M.faces.length<4||M.faces.some(f=>f.surface.type!=='plane'))continue;
 output.push({h,group,code:q.code,config:q.sel.selected,...polyInput(M,P,N,F,E,V)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(output.sort((a,b)=>a.h.localeCompare(b.h))));
