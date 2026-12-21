const coarse=new Map();
if(process.env.INTERSECTION_RESIDUAL){
 const raw=fs.readFileSync(process.env.INTERSECTION_RESIDUAL);
 assert.equal(sha(raw),process.env.INTERSECTION_RESIDUAL_SHA);
 for(const l of raw.toString().trimEnd().split('\n')){
  const [h,i,j,rs]=JSON.parse(l),key=h+':'+i+':'+j;
  assert(!coarse.has(key));
  coarse.set(key,rs.filter(r=>r[2]==='INTERSECTION_DATA.values'&&r[3]==='f'));
 }
 assert.equal(coarse.size,289);
}
function inspect(xt,g,scope){
 const C={},rows=[],values=[],uses=new Map(),chartUse=new Map(),S=new Map(),N=new Map(g.nodes.map(n=>[n.index,n]));
 const loc=g.spans.filter(s=>s.label==='node_index');
 const id=new Map(g.nodes.map((n,i)=>[n.index,loc[i]]));
 assert(!g.header.littleEndian&&loc.length===g.nodes.length);
 const bump=(k,n=1)=>{C[k]=(C[k]??0)+n;};
 const mark=Buffer.alloc(8);mark.writeDoubleBE(-3.14158e13);
 function p(at){
  if(at<0||at+2>xt.length)return null;
  const a=xt.readInt16BE(at);
  if(a>0)return [a-1,2];
  if(!a||at+4>xt.length)return null;
  const b=xt.readInt16BE(at+2);
  return b>0?[b*32767-a-1,4]:null;
 }
 function node(n){
  const k=id.get(n.index),q=p(k.start);
  assert(q&&q[0]===n.index&&q[1]===k.end-k.start&&xt.readInt16BE(n.start)===n.type);
  if(n.length!==null)assert(xt.readInt32BE(k.start-4)===n.length);
 }
 function ptr(n,k){
  const q=S.get(n.index+':'+n.name+'.'+k);
  if(!q)return null;
  const raw=p(q.start);
  assert(q.kind==='p'&&q.start>=n.start&&q.end<=n.end&&raw?.[0]===q.value&&raw[1]===q.end-q.start);
  assert(n.values[k]===q.value);return raw[0];
 }
 for(const z of g.spans)S.set(z.node+':'+z.label,z);
 for(const n of g.nodes){
  if(n.name!=='INTERSECTION')continue;
  const chart=ptr(n,'chart');
  if(chart)chartUse.set(chart,(chartUse.get(chart)??0)+1);
  const k=ptr(n,'intersection_data');if(!k)continue;
  if(!uses.has(k))uses.set(k,[]);
  uses.get(k).push(n);
 }
 for(const n of g.nodes){
  if(n.name!=='INTERSECTION_DATA')continue;
  node(n);
  const q=S.get(n.index+':INTERSECTION_DATA.values'),v=n.values.values;
  if(!q)continue;
  assert(q.kind==='f'&&q.start>=n.start&&q.end<=n.end&&Array.isArray(v)&&v.length*8===q.end-q.start);
  values.push([q.start,q.end,n,v,uses.get(n.index)??[]]);
 }
 values.sort((a,b)=>a[0]-b[0]);
 assert(values.every((v,i)=>!i||values[i-1][1]<=v[0]));
 let ranges;
 if(scope){
  const key=scope.h+':'+scope.stream+':'+scope.frame;
  ranges=coarse.get(key);assert(ranges);coarse.delete(key);
 }else{
  ranges=values.map(v=>v.slice(0,2));
 }
 let j=0;
 for(const [a,z] of ranges){
  while(j<values.length&&values[j][1]<=a)j++;
  const [s,t,n,v,owners]=values[j];
  assert(s<=a&&z<=t&&(a-s)%8===0&&(z-a)%8===0&&z>a);
  for(let at=a;at<z;at+=8){
   const raw=xt.readDoubleBE(at),value=v[(at-s)/8];
   const encodedNull=xt.subarray(at,at+8).equals(mark);
   assert(encodedNull?value===null:Object.is(raw,value));
   bump('checked values');
   if(!encodedNull){
    bump(raw===0?'literal zero':Number.isFinite(raw)?'finite other':'nonfinite other');
    continue;
   }
   bump('encoded null');
   const own=owners.length===1?owners[0]:null;
   if(own)node(own);
   const chart=own?N.get(ptr(own,'chart')):null;
   const ownersProved=Boolean(own&&chart?.name==='CHART'&&chartUse.get(chart.index)===1);
   if(ownersProved)node(chart);
   bump(ownersProved?'null with unique chart owner':'null with unproved chart owner');
   const shifted=[-4,-2,2,4].filter(d=>at+d>=s&&at+d+8<=t&&xt.subarray(at+d,at+d+8).equals(mark));
   rows.push([at,at+8,n.index,own?.index??null,chart?.index??null,ownersProved,shifted]);
  }
 }
 return ranges.length?{counts:C,rows}:null;
}
