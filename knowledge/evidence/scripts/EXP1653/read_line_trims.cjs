const W=[];
function loop(N,f){
 const L=N.get(f.values.loop),seen=new Set();if(L?.name!=='LOOP')return null;
 let i=L.values.fin;
 for(;i&&!seen.has(i);){
  const q=N.get(i),n=N.get(q?.values.forward),p=N.get(q?.values.backward);
  if(q?.name!=='FIN'||q.values.loop!==L.index||n?.values.backward!==i||p?.values.forward!==i)return null;
  seen.add(i);i=q.values.forward;
 }
 return i===L.values.fin&&seen.has(f.index)?L:null;
}
for(const [group,home] of [['original',ORI],['net',NET]])for(const fn of fs.readdirSync(home,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(fn)||fn.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(home,fn)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const g=graph(raw,q),X=g.sourceParsed.nodes,N=new Map(X.map(n=>[n.index,n])),hidden=new Set(g.sourceParsed.hidden??[]);
 const rows=[];
 for(const e of X){
  if(e.name!=='EDGE'||hidden.has(e.values.owner))continue;
  const t=N.get(e.values.curve),c=N.get(t?.values.basis_curve);
  if(t?.name!=='TRIMMED_CURVE'||c?.name!=='LINE')continue;
  const a=N.get(e.values.fin),b=N.get(a?.values.other),B=N.get(e.values.owner);
  const r={edge:e.index,edgeId:e.values.node_id,trim:t.index,line:c.index,body:B?.index,auxiliary:!!(a?.values.curve||b?.values.curve),
           ownership:{trimOwner:t.values.owner??null,trimGeometricOwner:t.values.geometric_owner??null,
                      lineOwner:c.values.owner??null,lineGeometricOwner:c.values.geometric_owner??null,
                      trimOwnedByEdge:t.values.owner===e.index||t.values.geometric_owner===e.index,
                      directBasisBacklink:c.values.owner===t.index||c.values.geometric_owner===t.index}};
  function fail(reason){rows.push({...r,reason});}
  if(a?.name!=='FIN'||b?.name!=='FIN'||a.values.sense!=='+'||b.values.sense!=='-'||a.values.other!==b.index||b.values.other!==a.index
     ||a.values.edge!==e.index||b.values.edge!==e.index||B?.name!=='BODY'){fail('reciprocity');continue;}
  const FS=[a,b].map(fin=>{
    const L=loop(N,fin),f=N.get(L?.values.face),s=N.get(f?.values.surface),local=[N.get(f?.values.shell),N.get(f?.values.front_shell)];
    if(!L||f?.name!=='FACE'||!s||!local.some(a0=>a0?.values.body===B.index))return null;
    const z=s.values;
    return {fin:fin.index,face:f.index,loop:L.index,support:s.index,kind:s.name,
            params:s.name==='PLANE'?{p:z.pvec,n:z.normal}:s.name==='CYLINDER'?{p:z.pvec,n:z.axis,r:z.radius}:null};
  });
  if(FS.some(x=>!x)||FS[0].face===FS[1].face){fail('loop or owning face');continue;}
  const vertices=[b,a].map(f=>{
    const v=N.get(f.values.vertex),p=N.get(v?.values.point);
    return v?.name==='VERTEX'&&p?.name==='POINT'&&v.values.owner===B.index?{id:v.index,p:p.values.pvec}:null;
  });
  rows.push({...r,FS,vertices,trimData:{sense:t.values.sense,p1:t.values.point_1,p2:t.values.point_2,
      u1:t.values.parm_1,u2:t.values.parm_2},lineData:{sense:c.values.sense,p:c.values.pvec,d:c.values.direction}});
 }
 W.push({h,group,code:q.code,config:q.sel.selected,rows});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(W.sort((a,b)=>a.h.localeCompare(b.h))));
