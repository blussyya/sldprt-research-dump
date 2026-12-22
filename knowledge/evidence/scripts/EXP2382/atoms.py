from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text()
a='const N=new Map(nodes.map(n=>[n.index,n])),out=new Map();'
assert s.count(a)==1
s=s.replace(a,a+'''
 const atoms=new Map();
 for(const n of nodes){
  if(n.type!==81||N.get(n.values.owner)?.type!==12)continue;
  const d=N.get(n.values.definition),id=N.get(d?.values.identifier);
  if(d?.type!==80||id?.type!==79||id.values.string!=='ATOM_ID_2001')continue;
  const v=n.values.fields.map(k=>N.get(k)).filter(x=>x?.type===82);
  if(v.length!==1||v[0].values.values.length!==1)continue;
  const key=n.values.owner,value=v[0].values.values[0];
  atoms.set(key,atoms.has(key)?null:value);
 }
 out.atoms=atoms;''')
p.write_text(s)
