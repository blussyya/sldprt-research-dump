const conBands=new Map(JSON.parse(fs.readFileSync(process.env.CONES)).map(x=>[x.h,x]));
const cylBands=new Map(JSON.parse(fs.readFileSync(process.env.CYLS)).map(x=>[x.h,x]));
function screen(M,P,N,F,E,V,h,cfg){
 const bad=status=>({status,bodyCount:M.bodies.length});
 const hide=new Set(P.hidden??[]);
 const B=P.nodes.filter(x=>x.name==='BODY'&&!hide.has(x.index)),bb=new Map();
 if(M.bodies.length!==B.length||M.bodies.some(x=>x.type!=='solid')||B.some(x=>x.values.body_type!==1))
     return bad('not all visible selected bodies are solid and bound');
 for(const x of M.bodies){
    const sh=new Set(x.regions.flatMap(r=>r.shells.map(s=>s.index)));
    const y=B.filter(b=>b.values.highest_node_id===x.id&&sh.has(b.values.shell));
    if(y.length!==1||bb.has(y[0].index))return bad('nonunique raw body binding');
    bb.set(y[0].index,x);
 }
 const W=new Set(bb.keys());
 const fx=f=>N.get(f.values.shell)?.values.body||N.get(f.values.front_shell)?.values.body;
 const rawF=P.nodes.filter(n=>n.name==='FACE'&&W.has(fx(n)));
 const rawE=P.nodes.filter(n=>n.name==='EDGE'&&W.has(n.values.owner));
 const rawV=P.nodes.filter(n=>n.name==='VERTEX'&&W.has(n.values.owner));
 const uniqueJoin=(live,raw)=>raw.length===live.length&&setEq(new Set(raw.map(x=>x.index)),new Set(live));
 if(!M.faces.every(f=>W.has(f.body)&&F.has(f.id)&&fx(F.get(f.id))===f.body)||
    !uniqueJoin(M.faces.map(f=>F.get(f.id).index),rawF)||
    !uniqueJoin([...M.edges.keys()].map(k=>E.get(k)?.index),rawE)||
    !uniqueJoin([...M.vertices.keys()].map(k=>V.get(k)?.index),rawV))
   return bad('selected raw face, edge or vertex coverage differs');
 const parts=[], coaxial=[];
 const C=conBands.get(h),Y=cylBands.get(h);
 if(C)assert(C.config===cfg);
 if(Y)assert(Y.config===cfg);
 const allPlane=M.faces.every(f=>f.surface.type==='plane');
 const allCoaxial=M.faces.every(f=>['plane','cone','cylinder'].includes(f.surface.type));
 if(!allCoaxial)return bad('not all selected faces planar, conical or cylindrical');

 for(const [body,b]of bb){
   const faces=M.faces.filter(f=>f.body===body);
   if(!faces.length)return bad('visible solid body has no bound faces');
   const edges=new Map([...M.edges].filter(([e])=>E.get(e)?.values.owner===body));
   const vertices=new Map([...M.vertices].filter(([v])=>V.get(v)?.values.owner===body));
   if(faces.some(f=>f.loops.some(l=>l.coedges.some(c=>!edges.has(c.edge))))||
      [...edges.values()].some(e=>e.v?.some(x=>!vertices.has(x))))
         return bad('body references another selected body EDGE or VERTEX');
   const slice={...M,bodies:[b],faces,edges,vertices};
   const pp={...P,hidden:[...(P.hidden??[]),...[...W].filter(k=>k!==body)]};
   if(!allPlane){
      if(faces.every(f=>f.surface.type==='plane')){
        coaxial.push({body,faces:faces.length,status:'planar sibling outside this all-coaxial pass'});continue;
      }
      const refuses=faces.flatMap(f=>{
        if(f.surface.type==='plane')return [1,2].includes(f.loops.length)&&f.loops.every(l=>l.coedges.length===1&&
             edges.get(l.coedges[0].edge)?.curve.type==='circle')?[]:[{face:f.id,status:'not one or two single-circle loops'}];
        const record=(f.surface.type==='cone'?C:Y)?.rows.find(x=>x.face===f.id);
        const wanted=f.surface.type==='cone'?'strict exact conical band':'strict exact annular band';
        return record?.status===wanted&&!record.rings.some(r=>r.hasNativeSeamVertex)?[]:[{face:f.id,status:record?.status===wanted?'has a native seam vertex':record?.status??'no pinned band record'}];
      });
      if(refuses.length){coaxial.push({body,faces:faces.length,status:'face band or cap screen refused',refuses});continue;}
      const r=coaxCertify(slice,pp,N,F,E);
      if(r.status!=='exact stepped meridian'){coaxial.push({body,faces:faces.length,...r});continue;}
      const bounds=[],rings=[];
      for(const [id] of edges){
         const c=N.get(E.get(id).values.curve);
         assert(c.name==='CIRCLE');const centre=vec(c.values.centre),radius=exact(c.values.radius);
         rings.push({centre,radius,axis:vec(c.values.normal)});
         bounds.push(centre.map(x=>[x-radius,x+radius]));
      }
      const min=(a,b)=>a<b?a:b,max=(a,b)=>a>b?a:b;
      const exactBox=[0,1,2].map(k=>[bounds.map(a=>a[k][0]).reduce(min),bounds.map(a=>a[k][1]).reduce(max)]);
      coaxial.push({body,faces:faces.length,...r,exactBox,rings});
      continue;
   }
   const checkBody=polyInput(slice,pp,N,F,E,V);
   parts.push({...checkBody,body,counts:{faces:faces.length,edges:edges.size,vertices:vertices.size}});
 }
 if(allPlane)return {status:'all-plane selected multibody shell scope',parts};
 const exactStatus='exact stepped meridian', boxPairs=[];
 if(coaxial.every(x=>x.status===exactStatus))for(let i=0;i<coaxial.length;i++)for(let j=i+1;j<coaxial.length;j++){
   const A=coaxial[i].exactBox,B=coaxial[j].exactBox, axes=[];
   for(let k=0;k<3;k++)if(A[k][1]<B[k][0]||B[k][1]<A[k][0])axes.push([k,A[k][1]<B[k][0]?1:-1]);
      const a=coaxial[i],b=coaxial[j]; let tubeSeparation=null;
   if(!axes.length&&[a,b].every(x=>x.faces===4&&x.rings.length===4&&
        x.meridian.filter(r=>r.type==='CYLINDER').length===2)){
      const C=a.rings[0].centre,D=a.rings[0].axis;
      const all=[...a.rings,...b.rings];
      if(all.every(r=>cross(D,r.axis).every(x=>x===0n)&&cross(D,subtract(r.centre,C)).every(x=>x===0n))){
         const extrema=arr=>{arr.sort((x,y)=>sign(x-y));return [arr[0],arr.at(-1)];};
         const range=x=>[extrema(x.rings.map(r=>dot(subtract(r.centre,C),D))),extrema(x.rings.map(r=>r.radius))];
         const U=range(a),V=range(b);
         tubeSeparation=U.map((u,k)=>u[1]<V[k][0]?1:V[k][1]<u[0]?-1:0);
      }
   }
   boxPairs.push({first:a.body,second:b.body,axes,tubeSeparation});
 }
 for(const x of coaxial){delete x.exactBox;delete x.rings;}
 return {status:coaxial.some(x=>x.status!==exactStatus)?'not all bodies qualify as exact coaxial shells':
   boxPairs.some(x=>!x.axes.length&&!x.tubeSeparation?.some(Boolean))?'coaxial body boxes overlap or touch':
   'complete disjoint exact coaxial shells',coaxial,boxPairs};
}
const output=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.bodies<=1)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 assert(M.bodies.length===q.native.bodies);
 output.push({h,group,code:q.code,config:q.sel.selected,...screen(M,P,N,F,E,V,h,q.sel.selected)});
}
assert(proof.size===0);
console.log(JSON.stringify(output.sort((a,b)=>a.h.localeCompare(b.h))));
