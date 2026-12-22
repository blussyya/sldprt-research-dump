function rawBodyWords(g,bytes,owner){
    const N=new Map(g.nodes.map(n=>[n.index,n]));
    const labels=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_IN_LIGHTWEIGHT_PERM'];
    const vals=labels.map(()=>[]);
    for(const a of g.nodes){
        if(a.type!==81||a.values.owner!==owner||N.get(owner)?.type!==12)continue;
        const d=N.get(a.values.definition),n=N.get(d?.values.identifier),j=labels.indexOf(n?.values.string);
        if(d?.type!==80||n?.type!==79||j<0)continue;
        const vs=a.values.fields.map(i=>N.get(i)).filter(x=>x?.type===82);
        if(vs.length!==1||vs[0].values.values.length!==1)continue;
        const v=vs[0],f=g.spans.find(x=>x.node===v.index&&x.label==='INT_VALUES.values');
        assert.ok(f&&f.end-f.start===4&&v.start<=f.start&&f.end<=v.end);
        const q=g.header.littleEndian?bytes.readInt32LE(f.start):bytes.readInt32BE(f.start);
        assert.equal(q,v.values.values[0]);vals[j].push(q);
    }
    return vals.map(v=>v.length===1?v[0]:null);
}
