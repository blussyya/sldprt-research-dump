function inspect(b,g){
  const nBy=new Map(g.nodes.map(n=>[n.index,n]));
  const S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
  const span=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
  const ids=g.spans.filter(s=>s.label==='node_index');
  assert(!g.header.littleEndian&&ids.length===g.nodes.length);
  const I=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
  function ptr(p){
    if(p<0||p+2>b.length)return null;
    const a=b.readInt16BE(p);
    if(a>0)return [a-1,2];
    if(!a||p+4>b.length)return null;
    const c=b.readInt16BE(p+2);
    return c>0?[c*32767-a-1,4]:null;
  }
  function valid(n,d=0){
    const a=I.get(n.index),p=ptr(a.start+d),s=n.start+d;
    return s>=0&&s+2<=b.length&&b.readInt16BE(s)===n.type&&p?.[0]===n.index&&p[1]===a.end-a.start;
  }
  function signed(n){
    const c=span(n,'sense'),field=g.edits.find(x=>x.type===n.type)?.fields.find(x=>x.name==='sense');
    assert(valid(n)&&field?.kind==='c'&&field.count===1&&field.transmit!==false);
    assert(c?.kind==='c'&&c.end===c.start+1&&c.start>=n.start&&c.end<=n.end);
    const oct=b[c.start];
    assert((oct===43||oct===45)&&String.fromCharCode(oct)===n.values.sense&&c.value===n.values.sense);
    return [c.start,oct];
  }
  const rows=[],orders=[],counts={};
  const bump=(k)=>{counts[k]=(counts[k]??0)+1;};
  for(const n of g.nodes.filter(n=>n.type===31)){
    assert(n.name==='CIRCLE'); bump('circles');
    const [a,x]=signed(n);
    rows.push([n.index,a,x,I.get(n.index).end-I.get(n.index).start]);
    for(const d of [-4,-2,2,4]){
      bump('controlTrials');
      if(b[a+d]!==x)continue;
      bump('shiftedSign');
      if(valid(n,d))bump('shiftedCompound');
    }
  }
  for(const n of g.nodes.filter(n=>n.name==='TRIMMED_CURVE')){
    const s=span(n,'basis_curve'),p=ptr(s.start),a=nBy.get(n.values.basis_curve);
    if(a?.type!==31)continue;
    assert(s.kind==='p'&&p?.[0]===a.index&&p[1]===s.end-s.start&&s.value===a.index);
    const [off,x]=signed(a),[trimOff,y]=signed(n);
    const z=['parm_1','parm_2'].map(k=>{
      const w=span(n,k);assert(w?.kind==='f'&&w.end===w.start+8&&w.start>=n.start&&w.end<=n.end);
      const v=b.readDoubleBE(w.start);assert(Object.is(v,w.value)&&Object.is(v,n.values[k])&&Number.isFinite(v));
      return [w.start,v];
    });
    const sign=Math.sign(z[1][1]-z[0][1]);assert(sign!==0);
    orders.push([n.index,a.index,trimOff,off,y,x,z.map(x=>x[0]),sign]);
  }
  rows.sort((a,b)=>a[1]-b[1]);
  return {spans:0,take:0,verifiedBytes:0,verifiedSpans:0,geometryOverlayBytes:0,counts,associations:rows,orders};
}
