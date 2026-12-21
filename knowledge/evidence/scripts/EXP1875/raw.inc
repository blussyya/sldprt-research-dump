function auditRaw(xt,g,N,body){
 const fields=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const names={POINT:['pvec'],LINE:['pvec','direction'],PLANE:['pvec','normal','x_axis'],
   CYLINDER:['pvec','axis','x_axis','radius'],CIRCLE:['centre','normal','x_axis','radius']};
 const words={};
 function raw(n,k){
   const s=fields.get(n.index+':'+n.name+'.'+k),vs=[n.values[k]].flat();
   assert(s.end-s.start===8*vs.length);
   return vs.map((v,i)=>{
     const at=s.start+8*i, word=xt.readBigUInt64BE(at);
     assert(Object.is(xt.readDoubleBE(at),v)&&Number.isFinite(v)&&word!==0xc2bc928f996e0000n);
     return exact(v);
   });
 }
 for(const n of g.nodes)for(const k of names[n.name]??[]){
    const x=raw(n,k);words[n.name]=(words[n.name]??0)+x.length;
 }
 const counts={},first={};
 function hit(k,pass,ids){const q=k+(pass?':exact':':miss');counts[q]=(counts[q]??0)+1;if(!pass&&!first[k])first[k]=ids;}
 function point(fin){
    if(!fin.values.vertex)return null;
    const v=N.get(fin.values.vertex),p=N.get(v.values.point);
    assert(v.type===18&&v.values.owner===body.ptr&&p?.type===29&&p.values.owner===v.index);
    return {id:p.index,v:raw(p,'pvec')};
 }
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===body.ptr)){
    const a=N.get(e.values.fin),b=N.get(a?.values.other),cv=N.get(e.values.curve);
    assert(a?.type===17&&b?.type===17&&b.values.other===a.index&&a.values.edge===e.index&&b.values.edge===e.index);
    for(const fin of [a,b]){
      const p=point(fin);
      if(!p)continue;
      if(cv?.type===30&&cv.values.owner===e.index){
         const dir=raw(cv,'direction'),loc=raw(cv,'pvec');assert(dir.some(Boolean));
         hit('direct LINE endpoint',!cross(subtract(p.v,loc),dir).some(Boolean),[e.index,fin.index,p.id,cv.index]);
      }
      const face=N.get(N.get(fin.values.loop)?.values.face),carrier=N.get(face?.values.surface);
      if(carrier?.type===50){
         const n=raw(carrier,'normal'),a=raw(carrier,'pvec');assert(n.some(Boolean));
         hit('literal PLANE point',dot(n,subtract(p.v,a))===0n,[e.index,fin.index,p.id,carrier.index]);
      }else if(carrier?.type===51){
         const axis=raw(carrier,'axis'),r=raw(carrier,'radius')[0],a=raw(carrier,'pvec');
         assert(axis.some(Boolean)&&r>0n);
         const cp=cross(subtract(p.v,a),axis);
         hit('literal CYLINDER point',dot(cp,cp)===r*r*dot(axis,axis),[e.index,fin.index,p.id,carrier.index]);
      }
    }
 }
 return {words,counts,first};
}
