 const xyz=(n,k,N0)=>{
  if(!n)return null;
  rawNode(n);
  const s=span(n,k);
  if(!s||s.start<n.start||s.end>n.end||s.end-s.start!==8*N0)return null;
  return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];
 };
 const get=(n,k,type)=>{
  const a=N.get(pointer(n,k)?.value);return a?.name===type?a:null;
 };
 const results=[];
 for(const I of g.nodes.filter(n=>n.name==='INTERSECTION')){
  const supports=span(I,'surface');
  if(supports?.kind!=='p'||supports.start<I.start||supports.end>I.end||I.values.surface?.length!==2)continue;
  let at=supports.start;
  const [P,C]=I.values.surface.map(v=>{
   const q=ptr(at);
   assert(q&&q[0]===v);
   at+=q[1];
   return N.get(v);
  });
  assert(at===supports.end);
  if(P?.name!=='PLANE'||C?.name!=='CONE')continue;
  const chart=get(I,'chart','CHART'),L=get(I,'start','LIMIT'),R=get(I,'end','LIMIT');
  if(!chart||!L||!R||!owned(chart,I,'chart'))continue;
  function type(q){
   const s=span(q,'type');
   assert(s.end-s.start===1&&s.start>=q.start&&s.end<=q.end);
   const t=String.fromCharCode(xt[s.start]);assert.equal(t,q.values.type);return t;
  }
  if(type(L)!=='L'||type(R)!=='L')continue;
  const n=scalar(chart,'chart_count','d');
  assert(n>=2&&n===chart.length);
  const D=span(chart,'hvec'),r=xyz(R,'hvec',3),l=xyz(L,'hvec',3);
  assert(D.start>=chart.start&&D.end<=chart.end&&D.end-D.start===24*n&&r&&l);
  const row=j=>xt.subarray(D.start+24*j,D.start+24*(j+1)).toString('hex');
  if(row(n-1)===r[2])continue;
  assert(row(0)===l[2]&&Array.from({length:n},(_,j)=>row(j)).every(x=>x!==r[2]));
  results.push({curve:I.index,chart:chart.index,originOwner:pointer(I,'owner')?.value,
                support:[P.index,C.index],count:n,terminalOffset:D.end-24,limit:r[0],
                rows:[row(n-1),r[2],row(n-2),row(0)],
                plane:[xyz(P,'pvec',3),xyz(P,'normal',3)],
                cone:[xyz(C,'pvec',3),xyz(C,'axis',3),xyz(C,'radius',1),xyz(C,'sin_half_angle',1),xyz(C,'cos_half_angle',1)],
                chartStored:[xyz(chart,'base_parameter',1),xyz(chart,'base_scale',1)]});
 }
 return {results};
}
