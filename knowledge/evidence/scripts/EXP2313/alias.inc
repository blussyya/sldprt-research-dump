const result=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='.git'||x==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),q=proof.get(h);
 if(!q||!h.startsWith('47b2b860'))continue;
 proof.delete(h);
 const G=graph(raw,q),P0=G.sourceParsed;
 const N=new Map(P0.nodes.map(n=>[n.index,n])),body=L.bodies({nodes:P0.nodes});
 for(const b of body){
    const F=G.faces.filter(f=>f.body===b.ptr);
    if(F.length!==1)continue;
    const f=F[0],xs=P0.nodes.filter(x=>x.name==='FACE'&&(x.values.section_node_id??x.values.node_id)===f.displayId&&
        [x.values.shell,x.values.front_shell].some(k=>N.get(k)?.values.body===b.ptr));
    assert(xs.length===1);
    result.push({h,config:q.sel.selected,body:b.ptr,atom:b.atom,member:b.member,rawFaceMerged:xs[0].index,
         rawSectionFaceId:xs[0].values.section_node_id??xs[0].values.node_id,hasFACEIDAlias:xs[0].values.section_node_id!==undefined});
 }
}
assert.equal(result.length,4);
console.log(JSON.stringify(result.sort((a,b)=>a.body-b.body)));
