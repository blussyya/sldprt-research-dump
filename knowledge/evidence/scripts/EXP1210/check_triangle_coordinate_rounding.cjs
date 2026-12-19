'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,proof,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native');
const {add,cross,curvePoint,curveProject,dot,mul,norm,sub,unit}=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},seen=new Set(),counts={},rows=[];
const rawRows=JSON.parse(fs.readFileSync(proof,'utf8')).files.filter(f=>f.rows.length||f.toleranceRows?.length);
const W=new Map(rawRows.map(f=>[f.h,f]));
const eps=[1e-20,1e-18,1e-17,1e-16,1e-15,1e-14,1e-13,1e-12];
const base=e=>e?.type==='trimmed'?base(e.basis):e;
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const f32=x=>Math.fround(x);
const exact=(a,b)=>Object.is(f32(a),b);
function choose(q,c,side){
  if(c.type==='trimmed'){
    const {p0,p1}=c;
    if(p0?.length===3&&p1?.length===3){
      const y=side?p1:p0;
      if(norm(sub(q,y))<=2e-8)return y;
    }
  }
  return q;
}
function variants(p,side,v,plane,e0,e1){
  const n=plane.n,x=plane.x,y=unit(cross(n,x)),M={raw:p};
  const o=plane.p,del=sub(p,o),centre=mul(add(add(v[0],v[1]),v[2]),1/3);
  M['normal projection']=sub(p,mul(n,dot(del,n)));
  for(const [k,a] of [['plane origin',o],['first vertex',v[0]],['centroid',centre]]){
    const q=sub(p,a),u=mul(x,dot(q,x)),w=mul(y,dot(q,y));
    M[k+' 1']=add(add(u,w),a);
    M[k+' 2']=add(add(a,u),w);
    M[k+' 3']=add(add(a,w),u);
  }
  for(const [name,e]of [['next FIN',e0],['prior FIN',e1]]){
    const i=e.v[0]===side?0:1,c=base(e.curve);
    M[name+' line']=curvePoint(c,curveProject(c,p).t);
    M[name+' explicit trim']=choose(p,e.curve,e.sameSense?i:1-i);
    const other=e.v[0]===side?e.v[1]:e.v[0], a=v[v.findIndex(q=>q.vertex===other)];
    M[name+' other end']=a?add(a,mul(c.d,dot(sub(p,a),c.d))):p;
  }
  for(const E of eps){
    M['zero at '+E]=p.map(q=>Math.abs(q)<E?0:q);
    M['signed zero at '+E]=p.map(q=>Math.abs(q)<E?(q<0||Object.is(q,-0)?-0:0):q);
  }
  return M;
}
function signClass(a,b){
  if(a===0&&b===0)return 'zero sign only';
  if(a===0)return 'native zero, saved nonzero';
  if(b===0)return 'native nonzero, saved zero';
  return 'both nonzero';
}
function check(raw,f0){
  const all=P.streams(raw,codec),src=Object.fromEntries(
    Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const pick=P.extractPrimary(raw,src,codec),M=build(P.assemble(src,pick.name,codec,{}).parsed);
  const mesh=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces;
  const faces=new Map(M.faces.map(f=>[f.id,f]));
  const matches={},rows0=[];
  for(const q of [...f0.rows,...(f0.toleranceRows??[])]){
    const [j,native,body,order]=q;
    const face=faces.get(native);
    if(!face||face.body!==body)throw Error('native face missing');
    const R=face.loops[0].coedges.map(c=>[M.edges.get(c.edge),c.sense]);
    const ids=R.map(([e,s])=>s?e.v[0]:e.v[1]);
    const v=ids.map(i=>Object.assign([...M.vertices.get(i).p],{vertex:i}));
    const V=order.map(k=>variants(v[k],ids[k],v,face.surface,R[k][0],R[(k+2)%3][0]));
    const obs=Array.from(mesh[j].triangleIndices).map(i=>Array.from(mesh[j].vertices.subarray(i*3,i*3+3)));
    const broken=V.flatMap((p,i)=>p.raw.flatMap((n,k)=>exact(n,obs[i][k])?[]:[[i,k,signClass(f32(n),obs[i][k])]]));
    const good=Object.keys(V[0]).filter(k=>V.every((p,i)=>p[k].every((n,a)=>exact(n,obs[i][a]))));
    for(const k of good)bump((broken.length?'corrected ':'preserved ')+k);
    const possible=broken.map(([i,a,t])=>[i,a,t,Object.keys(V[i]).filter(k=>exact(V[i][k][a],obs[i][a]))]);
    for(const [, ,t] of broken)bump(t);
    bump('faces');bump(broken.length?'originally different':'originally exact');
    if(broken.length)rows0.push({display:j,native,body,good,possible});
    for(const k of good)matches[k]=(matches[k]??0)+1;
  }
  return {file:f0.h,code:f0.code,writer:f0.writer,matches,nonexact:rows0};
}
for(const root of roots)for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!W.has(h)||seen.has(h))continue;seen.add(h);
  rows.push(check(raw,W.get(h)));
}
if(seen.size!==W.size)throw Error('fixture missing');
rows.sort((a,b)=>a.file.localeCompare(b.file));
console.log(JSON.stringify({counts,rows},null,1));
