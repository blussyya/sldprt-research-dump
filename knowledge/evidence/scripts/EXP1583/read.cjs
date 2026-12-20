{
const candidates=[], checked={};
for(const [group,root] of [['original',ORI],['net',NET]]){
    const r={admitted:0,twoFaces:[],threeFaces:[]};
    checked[group]=r;
    for(const name of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
        const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
        if(!q||q.group!==group)continue;
        proof.delete(h);r.admitted++;
        if(![2,3].includes(q.native.faces))continue;
        const M=graph(raw,q);
        assert(M.faces.length===q.native.faces);
        const t=M.faces.map(f=>f.surface.type).sort();
        const row={h,config:q.sel.selected,code:q.code,types:t};
        (q.native.faces===2?r.twoFaces:r.threeFaces).push(row);
        if(['cylinder,sphere,sphere','plane,sphere'].includes(t.join(',')))candidates.push(row);
    }
    for(const k of ['twoFaces','threeFaces'])r[k].sort((a,b)=>a.h.localeCompare(b.h));
}
assert(proof.size===0);
assert(checked.original.admitted===215&&checked.net.admitted===999);
assert(checked.original.twoFaces.length===3&&checked.original.threeFaces.length===3);
assert(checked.net.twoFaces.length===0&&checked.net.threeFaces.length===9);
assert(candidates.length===0);
console.log(JSON.stringify({checked,candidates}));
}
