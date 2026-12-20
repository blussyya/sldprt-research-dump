function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const incoming=new Map(), S=g.edits.find(n=>n.name==='CHART'), rows=[],C={};
 for(const n of g.nodes)for(const p of n.pointers){
    if(!incoming.has(p.target))incoming.set(p.target,[]);
    incoming.get(p.target).push([n.name,n.index,p.field]);
 }
 const fields=[['base_parameter',1],['base_scale',1],['chordal_error',1],['angular_error',1],['parameter_error',2]];
 const span=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
 const body=g.nodes.filter(n=>n.name==='BODY');
 for(const c of g.nodes.filter(n=>n.name==='CHART')){
    bump(C,'charts');
    const q=incoming.get(c.index), owner=q?.length===1&&q[0][0]==='INTERSECTION'&&q[0][2]==='chart'?by.get(q[0][1]):null;
    const ownerData=by.get(owner?.values.intersection_data);
    if(!owner||ownerData?.name!=='INTERSECTION_DATA'||!S||owner.values.surface?.length!==2||
       owner.values.surface.some(k=>!by.get(k))){bump(C,'noSourceRoles');continue;}
    const chartCount=span(c,'chart_count'),data=span(ownerData,'values'),type=ownerData.values.uv_type;
    const xyz=span(c,'hvec');
    if(chartCount?.kind!=='d'||chartCount.end-chartCount.start!==4||
       !Number.isInteger(c.length)||c.length<1||xt.readInt32BE(chartCount.start)!==c.length||
       c.values.hvec?.length!==c.length||c.values.chart_count!==c.length||
       xyz?.kind!=='h'||xyz.end-xyz.start!==24*c.length||
       !c.values.hvec?.every(v=>v.length===3)||![3,4].includes(type)||
       data?.kind!=='f'||data.end-data.start!==ownerData.length*8||
       ![type===3?2*c.length:4*c.length,type===3?2*c.length:4*(c.length+1)].includes(ownerData.length)){
       bump(C,'arrayShapeRefused');continue;
    }
    const inspected=[];
    for(const [k,m] of fields){
       const rawDecl=S.fields.find(d=>d.name===k),w=span(c,k);
       if(rawDecl?.kind!=='f'||rawDecl.count!==m||w?.kind!=='f'||w.start<c.start||w.end>xyz.start||w.end-w.start!==8*m)break;
       const vals=m===1?[c.values[k]]:c.values[k];
       assert(vals.length===m);
       const semantics=[];
       for(const [j,v] of vals.entries()){
          const a=w.start+j*8, got=xt.readDoubleBE(a);
          assert(Object.is(v,got)||v===null&&got===-3.14158e13);
          const literal=v===null?'null':!Number.isFinite(got)?'nonfinite':got===0?'zero':got<0?'negative':'positive';
          const sameBody=body.flatMap(b=>{
             const bits=span(b,'res_linear');
             return bits?.end-bits?.start===8&&xt.subarray(bits.start,bits.end).equals(xt.subarray(a,a+8))?[b.index]:[];
          }).length;
          const matches=[-4,-2,2,4].filter(t=>a+t>=c.start&&a+t+8<=xyz.start);
          semantics.push({literal,bodyLinearMatches:sameBody,shiftTrials:matches.length,
             shiftedSameWords:matches.filter(t=>xt.subarray(a+t,a+t+8).equals(xt.subarray(a,a+8))).length});
       }
       inspected.push([k,w.start,w.end,semantics]);
    }
    if(inspected.length!==fields.length){bump(C,'fieldLayoutRefused');continue;}
    const [A,B,Cc,D,E]=inspected;
    assert(A[2]===B[1]&&B[2]===chartCount.start&&chartCount.end===Cc[1]&&Cc[2]===D[1]&&D[2]===E[1]&&E[2]===xyz.start);
    rows.push({chart:c.index,curve:owner.index,n:c.length,array:ownerData.index,
       surfaces:owner.values.surface.map(i=>by.get(i).name),countOffset:chartCount.start,inspected});
 }
 return rows.length||C.charts?{rows,counts:C}:null;
}
