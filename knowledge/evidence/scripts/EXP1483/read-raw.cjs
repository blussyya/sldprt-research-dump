function bits(x){
    if(Array.isArray(x))return x.map(bits);
    if(x==null)return null;
    const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');
}
const table=[];
for(const [group,root] of [['original',ORI],['net',NET]]) {
 for(const name of fs.readdirSync(root,{recursive:true}).sort()) {
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
    if(!q||q.group!==group)continue;proof.delete(h);
    const M=graph(raw,q),parsed=M.sourceParsed,N=new Map(parsed.nodes.map(n=>[n.index,n]));
    const records=new Map();
    for(const n of parsed.nodes)if(n.name==='INTERSECTION'){
        const id=n.values.node_id;
        if(!records.has(id))records.set(id,[]);
        records.get(id).push(n);
    }
    const edges=parsed.nodes.filter(n=>n.name==='EDGE');
    for(const e of M.edges.values()){
        let c=e.curve;while(c.type==='trimmed')c=c.basis;
        if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='bspline/plane')continue;
        const r={h,code:q.code,group,edge:e.id,curve:c.node,types:[c.start?.type,c.end?.type],wrapped:e.curve.type==='trimmed'};
        const sameVector=(a,b)=>a?.length===b?.length&&a?.every((x,i)=>Object.is(x,b[i]));
        const choices=(records.get(c.node)||[]).filter(n=>{
            const v=n.values,l=N.get(v.start)?.values?.hvec?.[0],z=N.get(v.end)?.values?.hvec?.[0];
            return ((!l&&!c.start?.p)||sameVector(l,c.start?.p))
                &&((!z&&!c.end?.p)||sameVector(z,c.end?.p))
                &&v.surface.every((p,i)=>N.get(p).values.node_id===c.surfaces[i].node);
        });
        if(choices.length!==1){table.push({...r,refused:'no unique native support record'});continue;}
        const v=choices[0].values;
        const supports=v.surface.map(i=>{
            const s=N.get(i),u=s.values;
            assert(u.sense==='+'||u.sense==='-');
            if(s.name==='PLANE')return {type:s.name,sense:u.sense,p:bits(u.pvec),n:bits(u.normal),x:bits(u.x_axis)};
            assert.equal(s.name,'B_SURFACE');
            const p=N.get(u.nurbs).values, raw=N.get(p.bspline_vertices).values.vertices;
            const knot=(m,k)=>[N.get(m).values.mult,bits(N.get(k).values.knots)];
            return {type:s.name,sense:u.sense,controls:bits(raw),dim:p.vertex_dim,rational:!!p.rational,
                    degrees:[p.u_degree,p.v_degree],grid:[p.n_u_vertices,p.n_v_vertices],
                    countKnots:[knot(p.u_knot_mult,p.u_knots),knot(p.v_knot_mult,p.v_knots)],
                    closed:!!(p.u_closed||p.v_closed||p.u_periodic||p.v_periodic)};
        });
        const owners=edges.filter(n=>{
            if(n.values.node_id!==e.id&&n.values.node_id!==e.displayId)return false;
            let c=N.get(n.values.curve);
            while(c?.name==='TRIMMED_CURVE')c=N.get(c.values.basis_curve);
            return c?.index===choices[0].index;
        });
        const res=owners.length===1?N.get(owners[0].values.owner)?.values?.res_linear:null;
        const vertices=e.v?.map(i=>{const v=M.vertices.get(i);return v?[bits(v.p),bits(v.tolerance)]:null;})??null;
        const lim=i=>{const n=N.get(i);return n?[n.values.type,bits(n.values.hvec?.[0])]:null;};
        table.push({...r,supports,vertices,ownerUnique:owners.length===1,bodyResLinear:bits(res),edgeTolerance:bits(e.tolerance),edgeSense:e.sameSense,start:lim(v.start),end:lim(v.end)});
    }
 }
}
assert.equal(proof.size,0);
for(const r of table.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)) console.log(JSON.stringify(r));
