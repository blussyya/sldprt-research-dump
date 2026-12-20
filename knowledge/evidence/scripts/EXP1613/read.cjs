{
const Q=JSON.parse(fs.readFileSync(process.env.SPUN));
const W=new Map();
for(const r of Q){
 if(r.status!=='ring torus support'&&r.status!=='sphere support')continue;
 if(!W.has(r.h))W.set(r.h,[]);
 W.get(r.h).push(r);
}
const out=[];
function row(p,N,raw,source,basis){
 const a=source.values,c=basis.values;
 const bad=status=>({status});
 let l=raw.values.loop;
 if(!l)return bad('no native trim loop');
 const seen=new Set(), rings=[];
 const body=N.get(raw.values.shell)?.values.body||N.get(raw.values.front_shell)?.values.body;
 for(let i=0;l;i++){
    if(i>=2||seen.has(l))return bad('not one or two independent raw loops');
    seen.add(l);
    const L=N.get(l),f=N.get(L?.values.fin),e=N.get(f?.values.edge),g=N.get(f?.values.other);
    const first=N.get(e?.values.fin),neighbor=N.get(N.get(g?.values.loop)?.values.face);
    if(L?.name!=='LOOP'||L.values.face!==raw.index||f?.name!=='FIN'||f.values.loop!==l||
       f.values.forward!==f.index||f.values.backward!==f.index)
        return bad('not one raw FIN per loop');
    if(e?.name!=='EDGE'||e.values.owner!==body||g?.name!=='FIN'||g.values.edge!==e.index||
       g.values.other!==f.index||g.values.sense===f.values.sense||first?.name!=='FIN'||first.values.sense!=='+'||
       first.index!==(f.values.sense==='+'?f.index:g.index))
        return bad('raw EDGE or paired FIN ownership');
    if(neighbor?.name!=='FACE'||neighbor.index===raw.index||![neighbor.values.shell,neighbor.values.front_shell].some(k=>N.get(k)?.values.body===body))
        return bad('opposed FIN has no different same-BODY face');
    if(f.values.vertex||g.values.vertex||f.values.curve||g.values.curve)
        return bad('seam vertex or auxiliary FIN not admitted');
    const R=N.get(e.values.curve);
    if(R?.name!=='CIRCLE')return bad('not a literal native circle');
    const n=R.values;
    rings.push({edge:e.index,orbit:n.normal,frame:n.x_axis,centre:n.centre,radius:n.radius,
        chain:hash(Buffer.from(JSON.stringify([l,f.index,g.index,e.index,R.index,neighbor.index])))});
    l=L.values.next;
 }
 return {status:'bound direct ring groups',basis:{centre:c.centre,radius:c.radius},axis:a.axis,base:a.base,rings};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 const found=W.get(h);
 if(!found)continue;
 W.delete(h);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 for(const r of found)for(const i of r.faceIndices){
     const f=N.get(i),v=N.get(f?.values.surface),c=N.get(v?.values.profile);
     assert(f?.name==='FACE'&&v?.name==='SPUN_SURF'&&v.index===r.rawSurface&&c?.name==='CIRCLE');
     let p=r.axisUnitExactly&&r.storedFrameOrthogonal?row(P,N,f,v,c):{status:'unsupported exact spin frame'};
     out.push({h,group,code:q.code,config:q.sel.selected,face:f.index,surface:v.index,kind:r.status,...p});
 }
}
assert(proof.size===0&&W.size===0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face)));
}
