function membership(g,raw,N,owner){
    const selected=[];
    for(const a of g.nodes){
        if(a.type!==81||a.values.owner!==owner)continue;
        const d=N.get(a.values.definition),n=N.get(d?.values.identifier);
        if(n?.values.string!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
        if(d?.type!==80||n.type!==79){selected.push(null);continue;}
        const vs=a.values.fields.map(i=>N.get(i)).filter(x=>x?.type===82);
        if(vs.length!==1||vs[0].values.values.length!==1){selected.push(null);continue;}
        const v=vs[0],f=g.spans.find(x=>x.node===v.index&&x.label==='INT_VALUES.values');
        assert.ok(f&&f.end-f.start===4&&v.start<=f.start&&f.end<=v.end);
        const q=g.header.littleEndian?raw.readInt32LE(f.start):raw.readInt32BE(f.start);
        assert.equal(q,v.values.values[0]);selected.push(q);
    }
    return selected.length===0?'unmarked':selected.length===1&&selected[0]!==null?String(selected[0]):'ambiguous';
}
