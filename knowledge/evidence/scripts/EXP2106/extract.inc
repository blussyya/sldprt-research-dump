const wanted=new Map(JSON.parse(fs.readFileSync(process.env.WANTED)).wanted.map(([h,i,j,d,r])=>[key(h,i,j),{d,r}]));
function inspect(xt,g,t,proof){
 const w=wanted.get(key(proof.h,proof.stream,proof.frame));assert(w?.d===proof.expandedDigest);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(q=>[q.node+':'+q.label,q])),
       T=g.spans.filter(q=>q.label==='node_index'),I=new Map(g.nodes.map((n,j)=>[n.index,T[j]]));
 assert(T.length===g.nodes.length);
 function dec(s,a){
   const k=xt.readInt16BE(a);
   if(k>0)return [k-1,a+2];
   const j=xt.readInt16BE(a+2);assert(k<0&&j>0&&a+4<=s.end);return [j*32767-k-1,a+4];
 }
 function raw(n,k,kind){
   const q=S.get(n.index+':'+n.name+'.'+k),i=I.get(n.index);
   assert(q?.kind===kind&&q.start>=n.start&&q.end<=n.end&&xt.readInt16BE(n.start)===n.type,n.name+'.'+k+':'+q?.kind+' vs '+kind);
   assert.deepEqual(dec(i,i.start),[n.index,i.end]);return q;
 }
 function pointers(n,k){
   const s=raw(n,k,'p'),out=[];
   for(let j=s.start;j<s.end;){const [v,t]=dec(s,j);out.push(v);j=t;}
   assert.deepEqual(out,[n.values[k]].flat());return out;
 }
 function floats(n,k,len,kind){
  const s=raw(n,k,kind),v=[n.values[k]].flat(Infinity);
  assert(v.length===len&&s.end-s.start===8*len);
  for(let i=0;i<len;i++)assert(Object.is(v[i],xt.readDoubleBE(s.start+8*i)));
  return xt.subarray(s.start,s.end).toString('hex');
 }
 const list=[];
 for(const idx of new Set(w.r.map(a=>a[4]))){
   const a=w.r.filter(x=>x[4]===idx),[,,,,,comp,chart,rows]=a[0],e=N.get(idx),C=N.get(chart),q=N.get(comp);
   assert(e.type===38&&C.type===40&&q.type===204&&a.every(r=>r[5]===comp&&r[6]===chart&&r[7]===rows));
   assert(pointers(e,'intersection_data')[0]===q.index&&pointers(e,'chart')[0]===C.index);
   const [pl,co]=pointers(e,'surface').map(i=>N.get(i));assert(pl?.name==='PLANE'&&co?.name==='CONE');
   const v=raw(q,'values','f'),u=raw(q,'uv_type','u'),cc=raw(C,'chart_count','d');
   assert(u.end-u.start===1&&xt[u.start]===4&&q.values.uv_type===4&&cc.end-cc.start===4&&xt.readInt32BE(cc.start)===rows&&rows===C.values.chart_count);
   assert(rows>0&&v.end-v.start===rows*32&&a.every(([x,y])=>v.start<=x&&y<=v.end));
   const chosen=new Set(a.flatMap(([x,y])=>Array.from({length:(y-x)/8},(_,i)=>Math.floor((x+8*i-v.start)/32))));
   const limits=['start','end'].map(k=>{
    const j=pointers(e,k)[0],l=N.get(j);
    return l?.name==='LIMIT'?{index:j,side:k,type:l.values.type,xyz:floats(l,'hvec',3,'h')}:null;
   });
   list.push({curve:idx,companion:comp,chart,bytes:a.reduce((s,[x,y])=>s+y-x,0),hasCoarse:[...chosen].sort((a,b)=>a-b),
      xyz:floats(C,'hvec',3*rows,'h'),limits,
      plane:{index:pl.index,O:floats(pl,'pvec',3,'v'),N:floats(pl,'normal',3,'v')},
      cone:{index:co.index,O:floats(co,'pvec',3,'v'),A:floats(co,'axis',3,'v'),R:floats(co,'radius',1,'f'),
        sin:floats(co,'sin_half_angle',1,'f'),cos:floats(co,'cos_half_angle',1,'f')}});
 }
 return {list};
}
