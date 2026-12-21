function inspect(xt,g,scope){
  const N=new Map(g.nodes.map(n=>[n.index,n]));
  const S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
  const indexes=g.spans.filter(s=>s.label==='node_index');
  const J=new Map(g.nodes.map((n,i)=>[n.index,indexes[i]]));
  const seen=new Set(), rosters=new Map(), nominal={}, rows=[], earlier=new Set();
  assert(!g.header.littleEndian&&indexes.length===g.nodes.length);
  const bump=k=>{nominal[k]=(nominal[k]??0)+1;};
  const span=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
  function pointer(at){
    if(at<0||at+2>xt.length)return null;
    const x=xt.readInt16BE(at);
    if(!x)return null;
    if(x>0)return [x-1,2];
    if(at+4>xt.length)return null;
    const hi=xt.readInt16BE(at+2);
    return hi>0?[hi*32767-x-1,4]:null;
  }
  function typed(n){
    if(seen.has(n.index))return;
    const s=J.get(n.index),p=pointer(s.start);
    assert(p?.[0]===n.index&&p[1]===s.end-s.start&&xt.readInt16BE(n.start)===n.type);
    if(n.length!==null)assert(xt.readInt32BE(s.start-4)===n.length);
    seen.add(n.index);
  }
  function read(n,k){
    const s=span(n,k);if(!s)return null;
    assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
    const p=pointer(s.start);
    assert(p&&p[0]===n.values[k]&&p[1]===s.end-s.start&&p[0]===s.value);
    return [p[0],s.start,s.end];
  }
  function roster(b){
    if(!b||b.name!=='BODY')return null;
    if(rosters.has(b.index))return rosters.get(b.index);
    typed(b);
    const visited=new Set(),head=read(b,'region');
    if(!head)return null;
    let h=head[0],previous=0;
    while(h){
      const r=N.get(h);
      if(r?.name!=='REGION'||visited.has(h)||read(r,'body')?.[0]!==b.index||read(r,'previous')?.[0]!==previous){
        rosters.set(b.index,null);return null;
      }
      typed(r);
      const next=read(r,'next');
      if(!next){rosters.set(b.index,null);return null;}
      previous=h;visited.add(h);h=next[0];
    }
    rosters.set(b.index,visited);return visited;
  }
  for(const n of g.nodes){
    if(n.name==='ATTRIBUTE'&&n.values.owner)earlier.add(n.values.owner);
  }
  for(const n of g.nodes){
    if(n.name!=='REGION')continue;
    typed(n);
    const body=N.get(read(n,'body')?.[0]),region=roster(body),shell=read(n,'shell'),fields=[];
    const confirmed=Boolean(region?.has(n.index));
    bump(confirmed?'reciprocal BODY roster':'BODY roster unproved');
    if(earlier.has(n.index))bump('incoming ATTRIBUTE.owner');
    for(const k of ['attributes_groups','frame']){
      const q=read(n,k);
      if(!q){bump(k+' absent');continue;}
      const [v,a,z]=q;
      const storage=v===0?'literal null':N.get(v)?.name??'unresolved';
      if(!v)assert(z-a===2&&xt.readUInt16BE(a)===1);
      const shifts=[-4,-2,2,4].filter(d=>a+d>=n.start&&z+d<=n.end&&pointer(a+d)?.[0]===v);
      bump(k+' '+storage);
      fields.push([k,a,z,storage,shifts]);
    }
    rows.push([n.index,body?.name==='BODY'?body.index:null,confirmed,n.values.type,shell?.[0]??null,earlier.has(n.index),fields]);
  }
  return rows.length?{regions:rows,...(scope?{}:{counts:nominal})}:null;
}
