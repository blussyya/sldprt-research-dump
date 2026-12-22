import sys
s=sys.stdin.read()
a=s.index(' for(const n of nodes)',s.index('function names'))
s=s[:a]+''' const attrs=new Map();
 for(const n of nodes){
  if(n.type!==81||N.get(n.values.owner)?.type!==12)continue;
  const def=N.get(n.values.definition), id=N.get(def?.values.identifier);
  if(def?.type!==80||id?.type!==79||!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(id.values.string))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  const k=n.values.owner+':'+id.values.string;
  (attrs.get(k)??attrs.set(k,new Set()).get(k)).add(v[0]);
 }
 function one(i,k){
  const a=attrs.get(i+':'+k);
  return a?.size===1?a.values().next().value:null;
 }
'''+s[a:]
s=s.replace('o.index,body]',"o.index,body,one(body,'ATOM_ID_2001'),o.values.node_id??null,one(body,'LAST_BODY_MODIFYING_FEATURE_ID')]")
print(s)
