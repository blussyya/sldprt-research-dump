function collect(nodes){
   const N=new Map(nodes.map(n=>[n.index,n])),M=new Map();
   for(const a of nodes){
      if(a.type!==81)continue;
      const d=N.get(a.values.definition),name=N.get(d?.values.identifier),k=name?.values.string;
      if(d?.type!==80||name?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(k))continue;
      const f=N.get(a.values.owner),v=N.get(a.values.fields?.[2]),w=v?.values.values;
      if(f?.type!==(k==='FACE_ID_2001'?14:16)||v?.type!==82||!Array.isArray(w)||w.length<5)continue;
      const body=f.type===14?whichBody(f,N):f.values.owner;
      if(N.get(body)?.type!==12)continue;
      const key=w[1]+':'+(w[2]>>>0),L=M.get(key)??[];
      L.push([a.index,v.index,f.index,f.values.node_id??null,body]);M.set(key,L);
   }
   return M;
}
