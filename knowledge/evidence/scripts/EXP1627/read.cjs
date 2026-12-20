const W=new Map();
for(const q of JSON.parse(fs.readFileSync(process.env.SPUN))){
 if(!['ring torus support','sphere support'].includes(q.status))continue;
 if(!W.has(q.h))W.set(q.h,[]);
 W.get(q.h).push(q);
}
const out=[];
function carriers(N,f,s,b){
 const G=new Set(),E=new Set(),rows=[];
 const body=N.get(f.values.shell)?.values.body||N.get(f.values.front_shell)?.values.body;
 for(let l=f.values.loop;l;l=N.get(l)?.values.next){
    assert(!G.has(l)&&G.size<10000);G.add(l);
    const L=N.get(l);assert(L?.name==='LOOP'&&L.values.face===f.index);
    let i=L.values.fin;
    do{
      assert(!E.has(i)&&E.size<200000);E.add(i);
      const F=N.get(i),edge=N.get(F?.values.edge),g=N.get(F?.values.other);
      assert(F?.name==='FIN'&&F.values.loop===l);
      const base={loop:l,fin:i,edge:edge?.index??null};
      if(edge?.name!=='EDGE'||edge.values.owner!==body||g?.name!=='FIN'||g.values.edge!==edge.index||
         g.values.other!==i||g.values.sense===F.values.sense){
          rows.push({...base,status:'no reciprocal owned EDGE'});
          i=F.values.forward;continue;
      }
      const other=N.get(N.get(g.values.loop)?.values.face),peer=N.get(other?.values.surface);
      const vertices=[F,g].map(x=>N.get(x.values.vertex));
      const points=vertices.map(v=>N.get(v?.values.point)?.values.pvec??null);
      const ownVertices=vertices.map(v=>!v?null:v.name==='VERTEX'&&v.values.owner===body);
      let t=N.get(edge.values.curve),trim=null;
      const t0=t?.name??null;
      if(t?.name==='TRIMMED_CURVE'&&N.get(t.values.basis_curve)?.name==='CIRCLE'){
          trim={span:[t.values.parm_1,t.values.parm_2],p:[t.values.point_1,t.values.point_2],node:t.index};
          t=N.get(t.values.basis_curve);
      }
      if(t?.name!=='CIRCLE')rows.push({...base,status:'other or FIN-only carrier',type:t0});
      else{
         rows.push({...base,status:'direct native CIRCLE',ownedCircle:t.index,type:t0,
           centre:t.values.centre,normal:t.values.normal,x:t.values.x_axis,radius:t.values.radius,
           other:other?.index??null,otherLoop:g.values.loop??null,peer:peer?.name??null,
           peerBody:other?(N.get(other.values.shell)?.values.body||N.get(other.values.front_shell)?.values.body):null,body,points,ownVertices,trim,
           auxiliary:!!F.values.curve||!!g.values.curve});
      }
      i=F.values.forward;
    }while(i!==L.values.fin);
 }
 return {family:b.name,majorCircle:b.values,spin:s.values,rows};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),found=W.get(h);
 if(!q||!found||q.group!==group)continue;W.delete(h);
 const M=graph(raw,q),N=new Map(M.sourceParsed.nodes.map(n=>[n.index,n]));
 for(const r of found){
    for(const j of r.faceIndices){
       const f=N.get(j),s=N.get(f?.values.surface),b=N.get(s?.values.profile);
       assert(f?.name==='FACE'&&s?.name==='SPUN_SURF'&&s.index===r.rawSurface&&b?.name==='CIRCLE');
       out.push({h,group,code:q.code,cfg:q.sel.selected,face:j,kind:r.status,
           evidence:r.axisUnitExactly&&r.storedFrameOrthogonal?carriers(N,f,s,b):null});
    }
 }
}
assert(!W.size);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face)));
