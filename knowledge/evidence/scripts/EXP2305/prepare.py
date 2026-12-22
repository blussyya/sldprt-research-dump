from pathlib import Path
import sys,subprocess
S,D=map(Path,sys.argv[1:3])
src=subprocess.check_output([sys.executable,'-B',str(D/'prepare.py'),str(S)],text=True)
marker=" const all=g.nodes.filter(n=>n.name==='B_CURVE');"
assert src.count(marker)==1
src=src[:src.index(marker)] + """
 const all=g.nodes.filter(n=>n.name==='B_CURVE');
 const summaries=[],exceptions=[];
 for(const b of all){
  emit('curve observations');
  const p=pointer(b,'nurbs'),n=N.get(p?.value);
  if(n?.name!=='NURBS_CURVE'||!owned(n,b,'nurbs')){emit('unproved descriptor');continue;}
  const v=scalar(n,'n_vertices','d'),d=scalar(n,'vertex_dim','n'),r=scalar(n,'rational','l');
  const V=array(n,'bspline_vertices','BSPLINE_VERTICES','vertices','f');
  if(!V||!owned(V.t,n,'bspline_vertices')||v<1||d<1||r===null||V.v.length!==v*d){
    emit('unproved vertex layout');continue;
  }
  const op=pointer(b,'owner'),o=N.get(op?.value);
  const direct=o?.name??(op?.value===0?'literal null':op?'unresolved':'no checked slot');
  const incoming=(refs.get(b.index)??[]).map(([i,k])=>{
    const x=N.get(i),p=pointer(x,k);assert(p&&p.value===b.index);return [i,x.name,k,p.start,p.end];
  });
  const pass=incoming.filter(q=>q[1]==='SP_CURVE'&&q[2]==='b_curve');
  const uses=pass.map(q=>{
    const sp=N.get(q[0]),support=N.get(pointer(sp,'surface')?.value);
    return [q[0],support?.name??'unresolved',support?.index??null];
  });
  const allFinite=V.v.every(x=>typeof x==='number'&&Number.isFinite(x));
  let plus=0,minus=0,zero=0,missing=0;
  if(r)for(let j=d-1;j<V.v.length;j+=d){
    const a=V.v[j];if(typeof a!=='number'||!Number.isFinite(a))missing++;
    else if(a>0)plus++;
    else if(a<0)minus++;
    else zero++;
  }
  const owners=incoming.map(q=>q[1]+'.'+q[2]).sort();
  const role=uses.length?'SP_CURVE parameter link':direct;
  const k=JSON.stringify([role,d,r,allFinite,minus>0,zero>0,missing>0]);
  emit(k);
  summaries.push([b.index,n.index,V.t.index,v,d,r,role,direct,owners,plus,minus,zero,missing,allFinite]);
  if((uses.length&&d-Number(r)!==2)||!allFinite||minus||zero||missing){
    exceptions.push([b.index,n.index,V.t.index,role,uses,plus,minus,zero,missing,allFinite]);
  }
 }
 return {counts,summaries,exceptions};
}
""" + src[src.index('\nconst out=[];'):]
print(src,end='')
