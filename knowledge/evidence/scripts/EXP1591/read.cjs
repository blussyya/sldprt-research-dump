const selected=new Map(baseline.map(r=>[r.h,new Set(r.rows.filter(x=>x.status==='exact finite supports').map(x=>x.face))]));
assert.equal([...selected.values()].reduce((n,q)=>n+q.size,0),38);
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 if(!selected.get(h)?.size)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 for(const f of M.faces.filter(x=>selected.get(h).has(x.id))){
   const witness=check(f,M,N,F,E,V);
   assert.equal(witness.status,'exact finite supports');
   const fr=F.get(f.id),pl=N.get(fr.values.surface);
   const faceSense=sense(fr.values.sense)*sense(pl.values.sense);
   let l=N.get(fr.values.loop);
   const loops=[];
   for(const [i,w] of witness.loops.entries()){
     const loop=[];
     let fin=N.get(l.values.fin);
     for(const co of f.loops[i].coedges){
       const e=E.get(co.edge),c=N.get(e.values.curve),v=N.get(fin.values.vertex),peer=N.get(fin.values.other);
       const b=N.get(peer.values.vertex);
       const points=[v,b].map(x=>x?[x.index,N.get(x.values.point).values.pvec]:null);
       const g=c.values;
       if(c.name==='LINE')loop.push({kind:'line',edge:e.index,points});
       else {
         assert.equal(c.name,'CIRCLE');
         loop.push({kind:v?'arc':'ring',edge:e.index,points,center:g.centre,radius:g.radius,axis:g.normal,
             sense:sense(g.sense)*sense(fin.values.sense)});
       }
       fin=N.get(fin.values.forward);
     }
     loops.push({loop,chainDigest:w.chainDigest});
     l=N.get(l.values.next);
   }
   console.log(JSON.stringify({h,group,code:q.code,config:q.sel.selected,face:f.id,normal:pl.values.normal,faceSense,loops}));
 }
}
assert.equal(proof.size,0);
