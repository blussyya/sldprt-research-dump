{
const target=new Set([1293,1453,1456]),out=[];
for(const name of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(NET,name)),h=hash(raw),q=proof.get(h);
 if(!q||!h.startsWith('bc6cecd6'))continue;proof.delete(h);
 assert(q.code===11000&&q.sel.selected===0);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 const bodyOwner=f=>N.get(f?.values.shell)?.values.body||N.get(f?.values.front_shell)?.values.body;
 for(const id of target){
    const dl=M.edges.get(id);
    const [e]=P.nodes.filter(z=>z.name==='EDGE'&&z.values.node_id===dl.displayId&&
        N.get(z.values.curve)?.values.node_id===dl.curve.node);
    assert(e&&dl.sameSense&&dl.curve.type==='intersection'&&!dl.pcurves.length&&!dl.tolerant);
    const c=N.get(e.values.curve),a=N.get(e.values.fin),b=N.get(a?.values.other);
    assert(c.name==='INTERSECTION'&&a.name==='FIN'&&b.name==='FIN'&&a.values.sense==='+'&&b.values.sense==='-'&&
           a.values.other===b.index&&b.values.other===a.index&&!a.values.curve&&!b.values.curve&&
           e.index===a.values.edge&&e.index===b.values.edge);
    const faces=[a,b].map(t=>N.get(N.get(t.values.loop)?.values.face)),
      verts=[b,a].map(t=>N.get(t.values.vertex)), point=verts.map(t=>N.get(t.values.point));
    assert(faces.every(x=>x?.name==='FACE'&&bodyOwner(x)===e.values.owner)&&faces[0].index!==faces[1].index&&
           verts.every(x=>x?.name==='VERTEX'&&x.values.owner===e.values.owner)&&point.every(x=>x?.name==='POINT'));
    assert(point.every((x,i)=>x.values.pvec.every((y,j)=>Object.is(y,M.vertices.get(dl.v[i]).p[j]))));
    const surfaces=faces.map(f=>f.values.surface);
    assert(surfaces.every(x=>c.values.surface.includes(x))&&new Set(surfaces).size===2);
    const L=N.get(c.values.start),T=N.get(c.values.end),chart=N.get(c.values.chart);
    assert(L.name==='LIMIT'&&T.name==='LIMIT'&&L.values.type==='L'&&T.values.type==='T'&&c.values.sense==='+');
    out.push({h,edge:id,rawEdge:e.index,rawCurve:c.index,rawBody:e.values.owner,
       ownerFaceIndices:faces.map(x=>x.index),ownerFaceSense:faces.map(x=>x.values.sense),
       rawSupportOrder:c.values.surface,finOwnedSurfaceOrder:surfaces,
       finIndices:[a.index,b.index],rawVertexIndices:verts.map(x=>x.index),
       rawL:L.index,rawT:T.index,rawChart:chart.index});
 }
}
assert(out.length===3);
console.log(JSON.stringify(out.sort((a,b)=>a.edge-b.edge)));
}
