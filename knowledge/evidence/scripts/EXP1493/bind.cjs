function f64(x){
    assert(Number.isFinite(x));const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');
}
const words=x=>x.map(f64), sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const old=new Set(fs.readFileSync(process.env.TORUS_OLD,'utf8').trim().split('\n').map(x=>{const q=JSON.parse(x);return q.h+':'+q.edge;}));
const stats=[];
function examine(e,M,N,E,q,h,group){
    const wrap=[];let c=e.curve;
    while(c.type==='trimmed'){wrap.push(c);c=c.basis;}
    const key={h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,old:old.has(h+':'+e.id),wrapped:wrap.length,limitTypes:[c.start?.type??null,c.end?.type??null],nativeVertexPresence:(e.v??[null,null]).map(v=>v!==null)};
    const refusal=(reason)=>({...key,reason});
    let raw=E.get(e.id);
    if(!raw)return refusal('raw EDGE mapping absent');
    if(!raw.values.curve)return refusal('FIN-only curve');
    const f=N.get(raw.values.fin),o=N.get(f?.values.other);
    if(f?.name!=='FIN'||o?.name!=='FIN'||f.values.sense!=='+'||o.values.sense!=='-'||
       o.values.other!==f.index||[f,o].some(z=>z.values.edge&&z.values.edge!==raw.index))
        return refusal('unverified raw FIN binding');
    if(!f.values.vertex||!o.values.vertex)return refusal('no native vertex pair');
    const vals=[o,f].map(z=>{const V=N.get(z.values.vertex),P=N.get(V?.values.point);return {V,P};});
    if(vals.some(({V,P})=>V?.name!=='VERTEX'||P?.name!=='POINT'))return refusal('unverified raw vertex binding');
    if(!e.v?.every((id,i)=>id!==null&&words(M.vertices.get(id).p).join()===words(vals[i].P.values.pvec).join()))
        return refusal('frozen reader and source vertex word mismatch');
    if(f.values.vertex===o.values.vertex)return refusal('one repeated native vertex');
    let rc=N.get(raw.values.curve);const top=rc, rawWrap=[];
    while(rc?.name==='TRIMMED_CURVE'&&rawWrap.length<=wrap.length){
        rawWrap.push(rc);rc=N.get(rc.values.basis_curve);
    }
    if(rc?.name!=='INTERSECTION'||rawWrap.length!==wrap.length||rc.values.node_id!==c.node||
       rawWrap.some((x,i)=>x.values.node_id!==wrap[i].node))
        return refusal('unverified raw CURVE binding');
    const vs=rc.values,rawSense=sense(top.values.sense)*(rawWrap.length?sense(N.get(top.values.basis_curve).values.sense):1);
    if((rawSense>0)!==e.sameSense)return refusal('raw EDGE sense differs from frozen reader');
    if(vs.surface.length!==2)return refusal('raw support pointer count');
    const supports=vs.surface.map((p,i)=>{
        const n=N.get(p),s=n?.values,k=c.surfaces[i];
        if(!s||n.name.toLowerCase()!==k.type||s.node_id!==k.node||sense(s.sense)!==k.sense)return null;
        if(n.name==='CYLINDER')return {type:n.name,sense:s.sense,p:words(s.pvec),a:words(s.axis),x:words(s.x_axis),r:f64(s.radius)};
        if(n.name==='TORUS')return {type:n.name,sense:s.sense,p:words(s.centre),a:words(s.axis),x:words(s.x_axis),R:f64(s.major_radius),r:f64(s.minor_radius)};
        return null;
    });
    if(supports.some(x=>!x))return refusal('unverified ordered raw support binding');
    const limit=(p,ref)=>{
        if(!p)return ref?false:null;
        const l=N.get(p);
        if(l?.name!=='LIMIT'||l.values.type!==ref?.type)return false;
        if(words(l.values.hvec[0]).join()!==words(ref.p).join())return false;
        return [l.values.type,l.values.hvec.map(words)];
    };
    const start=limit(vs.start,c.start),end=limit(vs.end,c.end);
    if(start===false||end===false)return refusal('unverified LIMIT binding');
    const chartN=N.get(vs.chart);
    if(chartN?.name!=='CHART')return refusal('unverified CHART pointer');
    const vertices=vals.map(({V,P})=>[words(P.values.pvec),V.values.tolerance==null?null:f64(V.values.tolerance)]);
    const stored={supports,curveSense:vs.sense,edgeSense:rawSense>0,start,end,vertices,
        edgeTolerance:raw.values.tolerance==null?null:f64(raw.values.tolerance)};
    const chart=chartN.values.hvec.map(words);
    const trace={...key,rawEdge:raw.values.node_id,limitTypes:[start?.[0]??null,end?.[0]??null],
        senses:[...(supports.map(s=>s.sense)),vs.sense,rawSense],chartPoints:chart.length,
        wordDigest:hash(Buffer.from(JSON.stringify(stored)))};
    fs.writeSync(3,JSON.stringify({...key,stored,chart})+'\n');return trace;
}

for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;
    proof.delete(h);const M=graph(raw,q),parsed=M.sourceParsed,N=new Map(parsed.nodes.map(n=>[n.index,n]));
    const E=new Map(), hidden=new Set(parsed.hidden??[]);
    let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
    for(const type of [14,16,18]){
        const owner=n=>type===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
        const seen=new Set();
        for(const n of parsed.nodes.filter(n=>n.type===type).sort((a,b)=>hidden.has(owner(a))-hidden.has(owner(b))||a.index-b.index)){
            const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
            if(type===16&&!hidden.has(owner(n))){assert(!E.has(id));E.set(id,n);}
        }
    }
    for(const e of M.edges.values()){
        let c=e.curve;while(c.type==='trimmed')c=c.basis;
        if(c.type==='intersection'&&c.surfaces.map(s=>s.type).sort().join('/')==='cylinder/torus')
            stats.push(examine(e,M,N,E,q,h,group));
    }
}
assert.equal(proof.size,0);
assert.equal(stats.length,303);
assert.equal(stats.filter(x=>x.old).length,226);
console.log(JSON.stringify(stats.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
