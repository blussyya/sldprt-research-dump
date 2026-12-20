// Exact whole prismatic solids from two translated line profiles and all side facets.
const setEq=(a,b)=>a.size===b.size&&[...a].every(x=>b.has(x));
const plus=(a,b)=>a.map((x,i)=>x+b[i]);
const key=p=>p.join(',');
const pair=(a,b)=>a<b?a+':'+b:b+':'+a;
const signvec=(a,s)=>a.map(x=>x*BigInt(s));
function rawChain(N,start,type,next,prev,guard){
 const out=new Set();
 for(let i=start,last=0;i;){
   const R=N.get(i);
   if(R?.name!==type||R.values[prev]!==last||out.has(i)||!guard(R))return null;
   out.add(i);last=i;i=R.values[next];
 }
 return out;
}
function prism(M,P,N,F,E,V){
 const bad=(status,extra={})=>({status,...extra});
 const B=M.bodies,hidden=new Set(P.hidden??[]);
 const raw=P.nodes.filter(n=>n.name==='BODY'&&!hidden.has(n.index));
 if(B.length!==1||B[0].type!=='solid'||raw.length!==1||raw[0].values.body_type!==1||raw[0].values.highest_node_id!==B[0].id)
   return bad('not one selected solid BODY');
 const body=raw[0].index;
 const rr=B[0].regions,s=rr.filter(r=>r.type==='solid'),v=rr.filter(r=>r.type==='void');
 if(rr.length!==2||s.length!==1||v.length!==1||s[0].shells.length!==1||v[0].shells.length!==1)return bad('not one solid and exterior shell pair');
 const sh=s[0].shells[0],vo=v[0].shells[0];
 if(sh.reversed.length||vo.faces.length||!setEq(new Set(vo.reversed),new Set(sh.faces))||
    sh.faces.length!==M.faces.length||new Set(sh.faces).size!==M.faces.length||!M.faces.every(f=>f.body===body&&sh.faces.includes(f.id)))
   return bad('not complete raw solid and exterior face membership');
 const rawBody=raw[0];
 const rChain=rawChain(N,rawBody.values.region,'REGION','next','previous',x=>x.values.body===body);
 if(rChain?.size!==2)return bad('raw BODY region chain incomplete');
 const sRaw=N.get(sh.index),vRaw=N.get(vo.index);
 if(sRaw?.name!=='SHELL'||vRaw?.name!=='SHELL'||!rChain.has(sRaw.values.region)||!rChain.has(vRaw.values.region)||
    N.get(sRaw.values.region)?.values.type!=='S'||N.get(vRaw.values.region)?.values.type!=='V'||
    rawBody.values.shell!==sRaw.index)
   return bad('raw solid and void shell pointers');
 const owns=x=>x.values.shell===sh.index&&x.values.front_shell===vo.index;
 const rawSolid=rawChain(N,sRaw.values.face,'FACE','next','previous',owns);
 const rawVoid=rawChain(N,vRaw.values.front_face,'FACE','next_front','previous_front',owns);
 const fa=new Set(M.faces.map(f=>F.get(f.id)?.index));
 if(!rawSolid||!rawVoid||!setEq(fa,rawSolid)||!setEq(fa,rawVoid))
   return bad('raw solid and exterior FACE chain disagreement');
 const allE=rawChain(N,rawBody.values.edge,'EDGE','next','previous',x=>x.values.owner===body);
 if(!allE||!setEq(allE,new Set([...M.edges.keys()].map(id=>E.get(id)?.index))))
   return bad('raw BODY EDGE chain disagreement');
 if(!M.faces.every(f=>f.surface.type==='plane')||
    ![...M.edges.values()].every(e=>!e.tolerant&&!e.pcurves.length&&e.curve.type==='line'&&e.v?.length===2&&E.get(e.id)?.values.owner===body))
   return bad('outside direct plane and line family');
 const pts=new Map(),inv=new Map(),uses=new Map(),fs=[];
 for(const [id,p]of M.vertices){
   const R=V.get(id);
   if(R?.name!=='VERTEX'||R.values.owner!==body||!eq(N.get(R.values.point)?.values.pvec??[],p.p))return bad('raw vertex binding refusal');
   const q=vec(p.p),k=key(q);
   if(inv.has(k))return bad('duplicate native point');
   inv.set(k,id);pts.set(id,q);
 }
 for(const f of M.faces){
   const r=check(f,M,N,F,E,V);
   if(r.extended?.status!=='strict simple-loop containment'||!r.loops.every(x=>x.shape==='line polygon'))
     return bad('exact finite plane loop refused',{face:f.id});
   const fr=F.get(f.id),sf=N.get(fr.values.surface),A=signvec(vec(sf.values.normal),r.direction),O=vec(sf.values.pvec);
   const sides=[],vs=new Set();
   for(const l of f.loops)for(const c of l.coedges){
     const e=M.edges.get(c.edge),uv=c.sense?e.v:e.v.slice().reverse();
     assert(uv.every(j=>pts.has(j)));
     vs.add(uv[0]);vs.add(uv[1]);
     sides.push({id:e.id,uv,sense:c.sense});
     if(!uses.has(e.id))uses.set(e.id,[]);
     uses.get(e.id).push([f.id,c.sense]);
   }
   fs.push({f,r,A,O,vs,sides});
 }
 if(uses.size!==M.edges.size||[...uses.values()].some(x=>x.length!==2||x[0][0]===x[1][0]||x[0][1]===x[1][1]))
   return bad('edge incidence not entire reciprocal shell');
 let capPairs=0,translationTests=0,sideTests=0;
 const cert=[];
 for(let i=0;i<fs.length;i++)for(let j=i+1;j<fs.length;j++){
   const L=fs[i],U=fs[j];
   if(L.vs.size!==U.vs.size||L.r.loops.length!==U.r.loops.length||
      cross(L.A,U.A).some(Boolean)||dot(L.A,U.A)>=0n)continue;
   if([...pts].some(([id,p])=>L.vs.has(id)===U.vs.has(id)))continue;
   capPairs++;
   const ll=[...L.vs],uu=[...U.vs];
   const a=pts.get(ll[0]);
   for(const k of uu){
     const d=subtract(pts.get(k),a);
     translationTests++;
     if(dot(L.A,d)>=0n||dot(U.A,d)<=0n)continue;
     const mapped=new Map(ll.map(id=>[id,inv.get(key(plus(pts.get(id),d)))]));
     if(![...mapped.values()].every(v=>U.vs.has(v)))continue;
     for(let j=0;j<3;j++){
       const alt=d.slice();alt[j]+=1n;
       assert(!ll.every(id=>U.vs.has(inv.get(key(plus(pts.get(id),alt))))));
     }
     const upper=new Map(U.sides.map(e=>[pair(...e.uv),e]));
     if(upper.size!==U.sides.length||upper.size!==L.sides.length)continue;
     const links=[];
     let good=true;
     for(const l of L.sides){
       const [a,b]=l.uv,[c,d0]=[mapped.get(a),mapped.get(b)];
       const u=upper.get(pair(c,d0));
       if(!u||u.uv[0]!==d0||u.uv[1]!==c){good=false;break;}
       const sideIds=uses.get(l.id).filter(x=>x[0]!==L.f.id).map(x=>x[0]);
       const wall=fs.find(x=>x.f.id===sideIds[0]);
       sideTests++;
       if(sideIds.length!==1||!wall||wall===L||wall===U||wall.r.loops.length!==1||wall.sides.length!==4||
          !(dot(wall.A,cross(d,subtract(pts.get(b),pts.get(a))))>0n)){
         good=false;break;
       }
       const ed=new Set(wall.sides.map(x=>pair(...x.uv)));
       if(!setEq(ed,new Set([pair(a,b),pair(c,d0),pair(a,c),pair(b,d0)]))||
          !wall.sides.some(x=>x.id===u.id)||
          !uses.get(u.id).some(x=>x[0]===wall.f.id)){
         good=false;break;
       }
       links.push([l.id,u.id,wall.f.id]);
     }
     if(!good||new Set(links.map(x=>x[2])).size!==fs.length-2||links.length!==fs.length-2)continue;
     const holes=L.r.loops.length-1;
     if(pts.size-uses.size+fs.length!==2-2*holes)continue;
     cert.push({caps:[L.f.id,U.f.id],holes,faces:fs.length,vertices:pts.size,edges:uses.size,
                pairedEdges:links,digest:hash(Buffer.from(JSON.stringify(links)))});
   }
 }
 return cert.length?{status:'exact whole linear prism',capPairs,translationTests,sideTests,certificates:cert}:
                    bad('no full exact cap translation',{capPairs,translationTests,sideTests});
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.bodies!==1)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 result.push({h,group,code:q.code,config:q.sel.selected,...prism(M,P,N,F,E,V)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h))));
