const cones=new Map(JSON.parse(fs.readFileSync(process.env.CONES)).map(x=>[x.h,x]));
const rows=[], controls=[];
for(const [group,root] of [['original',ORI],['net',NET]]) {
    for(const name of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
        const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
        if(!q||q.group!==group)continue;
        proof.delete(h);
        if(!cones.has(h)&&![3,4].includes(q.native.faces))continue;
        const M=graph(raw,q),p=cones.get(h);
        const count=Object.fromEntries(['plane','cone','cylinder'].map(t=>[t,M.faces.filter(f=>f.surface.type===t).length]));
        const w=count.cone+count.cylinder;
        const naive=count.cone>=1&&count.plane===2&&[1,2].includes(w)&&w+2===M.faces.length;
        if(naive) controls.push({h,group,config:q.sel.selected,code:q.code,count});
        if(!p)continue;
        assert(p.group===group&&p.code===q.code&&p.config===q.sel.selected);
        const N=new Map(M.sourceParsed.nodes.map(n=>[n.index,n]));
        for(const f of p.rows.filter(f=>f.status==='strict exact conical band')){
            const face=M.faces.find(x=>x.id===f.face);
            assert(face?.body===f.body&&face.surface.type==='cone'&&f.rings.length===2);
            const B=N.get(f.body);
            assert(B?.name==='BODY');
            const own=M.faces.filter(x=>x.body===B.index);
            const countTypes=L=>Object.fromEntries([...new Set(L.map(x=>x.surface.type))].sort().map(t=>[t,L.filter(x=>x.surface.type===t).length]));
            const peers=f.rings.map(r=>{
                const candidates=M.sourceParsed.nodes.filter(x=>x.name==='FACE'&&x.values.node_id===r.peerFace&&
                     (N.get(x.values.shell)?.values.body||N.get(x.values.front_shell)?.values.body)===B.index);
                assert(candidates.length===1);
                const s=N.get(candidates[0].values.surface);
                assert(s);
                return {face:r.peerFace,type:s.name,edge:r.ring};
            });
            rows.push({h,group,code:q.code,config:q.sel.selected,face:f.face,body:f.body,bodyType:B.values.body_type,
                selectedFaceCount:M.faces.length,ownFaceCount:own.length,
                selectedBodyCount:M.bodies.length,types:countTypes(own),peers,naive});
        }
    }
}
assert(proof.size===0);
assert(rows.length===40);
assert(controls.length===0&&rows.every(r=>r.selectedFaceCount>=5&&!r.naive));
console.log(JSON.stringify({rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face),controls}));
