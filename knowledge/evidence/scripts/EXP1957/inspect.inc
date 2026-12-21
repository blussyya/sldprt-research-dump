function inspect(xt,g,scope){
  const roles=new Map([
    ['LIST',['finger_index','notransmit']],
    ['POINTER_LIS_BLOCK',['index_map_offset']]
  ]);
  const nodes=new Map(g.nodes.map(n=>[n.index,n])), seen=new Set(), out=[], adjacency=[];
  const S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
  const nodeSpans=g.spans.filter(s=>s.label==='node_index');
  assert(g.header.littleEndian===false&&nodeSpans.length===g.nodes.length);
  const P=new Map(g.nodes.map((n,i)=>[n.index,nodeSpans[i]]));
  function field(n,f){return S.get(n.index+':'+n.name+'.'+f);}
  function rawPtr(a){
    if(a<0||a+2>xt.length)return null;
    const d=xt.readInt16BE(a);
    if(!d)return null;
    if(d>0)return [d-1,2];
    if(a+4>xt.length)return null;
    const hi=xt.readInt16BE(a+2);
    return hi>0?[hi*32767-d-1,4]:null;
  }
  function typed(n){
    if(seen.has(n.index))return;
    const k=P.get(n.index),x=rawPtr(k.start);
    assert(x&&x[0]===n.index&&x[1]===k.end-k.start&&xt.readInt16BE(n.start)===n.type);
    if(n.length!==null)assert(xt.readInt32BE(k.start-4)===n.length);
    seen.add(n.index);
  }
  function pointer(n,k){
    const s=field(n,k);if(!s)return null;
    assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
    const x=rawPtr(s.start);
    assert(x&&x[0]===n.values[k]&&x[1]===s.end-s.start&&s.value===x[0]);
    return x[0];
  }
  function read(at,k){return k==='l'?xt[at]:xt.readInt32BE(at);}
  for(const n of g.nodes){
    const todo=roles.get(n.name);
    if(!todo)continue;
    typed(n);
    for(const key of todo){
      const s=field(n,key);
      if(!s)continue;
      const kind=key==='notransmit'?'l':'d',len=kind==='l'?1:4;
      assert(s.kind===kind&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===len);
      const value=read(s.start,kind);
      assert(kind==='l'?(value===0||value===1)&&Boolean(value)===s.value:value===s.value);
      assert(n.values[key]===s.value);
      const shifts=[-4,-2,2,4].filter(d=>s.start+d>=n.start&&s.end+d<=n.end).filter(d=>read(s.start+d,kind)===value);
      out.push([n.name+'.'+key,s.start,s.end,kind,value,n.index,shifts]);
    }
    if(n.name==='LIST'){
      const head=pointer(n,'list_block'),finger=pointer(n,'finger_block');
      const owner=nodes.get(pointer(n,'owner'))?.name??'null or unresolved';
      const {finger_index,length:listLength,list_length}=n.values;
      const blocks=new Set();let curr=head,entries=0,done=true,why=null;
      while(curr){
        const b=nodes.get(curr);
        if(b?.name!=='POINTER_LIS_BLOCK'||blocks.has(curr)){done=false;why=b?.name??'missing';break;}
        typed(b);blocks.add(curr);
        const num=b.values.n_entries,a=b.values.entries;
        if(!Number.isInteger(num)||num<0||!Array.isArray(a)||a.length<num||a.slice(num).some(Boolean)){
          done=false;why='entry extent';break;
        }
        entries+=num;curr=pointer(b,'next_block');
      }
      adjacency.push([n.index,owner,n.values.list_type,list_length??null,listLength??null,blocks.size,entries,done,why,finger===0?'literal null':blocks.has(finger)?'in chain':finger===null?'absent':'outside chain',finger_index??null]);
    }
  }
  return out.length?{roles:out,lists:adjacency,...(scope?{}:{counts:{listRoleRows:out.length,listRecords:adjacency.length}})}:null;
}
