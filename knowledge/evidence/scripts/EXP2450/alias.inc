 const bad=[],counts={};
 const keys=['pvec','axis','x_axis','radius','sense'];
 const ownedBody=F=>{
    const result=[];
    for(const k of ['shell','front_shell']){
       const H=N.get(ptr(F,k)),G=N.get(ptr(H,'region')),B=N.get(ptr(G,'body'));
       assert(H?.type===13&&G?.type===19&&B?.type===12);
       assert([0,B.index].includes(ptr(H,'body')));
       result.push(B.index);
    }
    assert(result[0]===result[1]);
    return result[0];
 };
 function geometry(n){
    const w=spans(n).filter(f=>f.kind!=='p'&&(f.label.startsWith('CYLINDER.')||f.label.endsWith('.sense')));
    assert.deepEqual(w.map(f=>f.label.slice('CYLINDER.'.length)).filter(k=>k!=='node_id').sort(),[...keys].sort());
    return keys.map(k=>{
       const f=suffix(n,k);
       assert(f&&f.start>=n.start&&f.end<=n.end&&f.end>f.start);
       return [k,f.start,f.end,bytes.subarray(f.start,f.end).toString('hex')];
    });
 }
 for(const e of g.nodes){
    if(e.type!==16||ptr(e,'curve')!==0)continue;
    add(counts,'edges');
    const f=N.get(ptr(e,'fin')),o=N.get(ptr(f,'other'));
    assert(f?.type===17&&o?.type===17&&ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index);
    for(const x of [f,o]){
       const t=N.get(ptr(x,'curve')),b=N.get(ptr(t,'basis_curve'));
       const l=N.get(ptr(x,'loop')),F=N.get(ptr(l,'face'));
       assert(t?.type===133&&b?.type===137&&l?.type===15&&F?.type===14&&ptr(t,'owner')===x.index);
       const ref=ptr(F,'surface'),other=ptr(b,'surface');
       if(ref===other){add(counts,'same address');continue;}
       const host=N.get(other),attached=N.get(ref);
       assert(host?.type===51&&attached?.type===51);
       const body=ownedBody(F);
       assert(ptr(e,'owner')===body&&ptr(attached,'owner')===F.index&&ptr(host,'owner')===body);
       const chart=geometry(host),chart2=geometry(attached);
       assert.deepEqual(chart.map(v=>v.at(-1)),chart2.map(v=>v.at(-1)));
       const p=ptr(b,'original');
       assert(p!==null&&(p===0||N.has(p)));
       bad.push({edge:e.index,fin:x.index,face:F.index,body,trim:t.index,basis:b.index,
           attached:ref,stored:other,originalCurve:p,rawChartDigest:sha(Buffer.from(chart.map(v=>v.at(-1)).join(''),'hex')),
           checkedFieldOffsets:chart.map((v,i)=>[v[0],v[1],v[2],chart2[i][1],chart2[i][2]])});
    }
 }
 out.push({h,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),counts,bad});
