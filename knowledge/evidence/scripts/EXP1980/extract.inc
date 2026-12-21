function inspect(xt,g,t,proof){
 const b=blends(xt,g,t,proof),rows=b.extras??[];
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const s=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const typed=(n,f)=>s.get(n.index+':'+n.name+'.'+f);
 const word=(n,f)=>{
    const q=typed(n,f);
    return q&&q.end>=q.start?xt.subarray(q.start,q.end).toString('hex'):null;
 };
 function shape(n){
   if(!n)return null;
   const f={CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
      CYLINDER:['pvec','axis','x_axis','radius'],PLANE:['pvec','normal','x_axis'],
      CIRCLE:['centre','normal','x_axis','radius'],OFFSET_SURF:['offset','scale']};
   return {id:n.index,kind:n.name,sense:n.values.sense??null,words:Object.fromEntries((f[n.name]??[]).map(k=>[k,word(n,k)])),
           child:n.name==='OFFSET_SURF'?n.values.surface:null};
 }
 const selected=[];
 for(const x of rows.filter(q=>q[2]==='BLENDED_EDGE.range'&&q[5])){
    if(!rows.some(q=>q[3]===x[3]&&q[4]==='localBlend.rollingBallTypeCode'))continue;
    const n=N.get(x[3]),spine=N.get(x[5].spine);
    if(!spine)continue;
    assert.deepEqual(n.values.surface,x[5].supports.map(p=>p[0]));
    assert.equal(n.values.spine,spine.index);
    const range=typed(n,'range'), values=[];assert(range?.kind==='f'&&range.start===x[0]&&range.end===x[1]&&range.end-range.start===16);
    for(let i=0;i<2;i++){const v=xt.readDoubleBE(range.start+8*i);assert(Object.is(v,n.values.range[i]));values.push(v);}
    const allChildren=new Set([...(spine.values.surface??[]),...n.values.surface]);
    for(const id of [...allChildren]){
      const p=N.get(id);if(p?.name==='OFFSET_SURF')allChildren.add(p.values.surface);
    }
    const limits=['start','end'].map(k=>N.get(spine.values[k])).map(v=>v?{id:v.index,kind:v.name,field:word(v,'hvec')}:null);
    const chart=N.get(spine.values.chart);
    const chartScope=chart?.name==='CHART'?{id:chart.index,n:chart.values.chart_count,words:word(chart,'hvec')}:null;
    selected.push({blend:n.index,rangeAt:[range.start,range.end],rangeWords:word(n,'range'),
       supports:n.values.surface,spine:shape(spine),spineSupports:spine.values.surface??null,
       children:[...allChildren].map(id=>shape(N.get(id))),limits,chart:chartScope});
 }
 return {selected};
}
