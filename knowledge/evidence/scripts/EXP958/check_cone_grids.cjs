'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [dir,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native')),
 G=require(p.join(reader,'src/geom/eval')),D=require(p.join(reader,'src/display')),{saved}=require(p.join(reader,'src/container/history'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},out=[],C={};
const add=k=>C[k]=(C[k]??0)+1;
const TAU=2*Math.PI;
function ring(e){
 const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
 if(c.type!=='circle'||e.v?.length&&e.v[0]!==e.v[1])return null;
 return c;
}
function test(f,sf,C){
 const raw=sf.vertices, VF=[];
 let max=0;
 for(let q=0;q<raw.length;q+=3){
  const d=G.sub(raw.slice(q,q+3),f.p),h=G.dot(d,f.a),rho=G.norm(G.sub(d,G.mul(f.a,h)));
  const w=Math.abs(f.r+h*Math.tan(f.angle)),err=Math.abs(rho-w);
  if(!Number.isFinite(err)||err>1e-6)return null;
  max=Math.max(max,err);
  VF.push({d,h,rho});
 }
 const Y=G.cross(f.a,f.x),rings=[],norm=x=>(x%TAU+TAU)%TAU,angle=d=>norm(Math.atan2(G.dot(d,Y),G.dot(d,f.x)));
 const hc=C.map(c=>G.dot(G.sub(c.c,f.p),f.a)),apex=-f.r/Math.tan(f.angle);
 const layer=VF.map(v=>{
  const i=hc.findIndex((h,k)=>Math.abs(v.h-h)<1e-7&&Math.abs(v.rho-C[k].r)<1e-6);
  if(i>=0)return i;
  if(C.length===1&&Math.abs(v.h-apex)<1e-7&&v.rho<1e-7)return 1;
  return -1;
 });
 if(layer.some(x=>x<0)||new Set(layer).size!==2)return null;
 for(const [i,c] of C.entries()){
  const V=VF.filter((v,j)=>layer[j]===i),angles=[];
  for(const {d} of V){
   const u=angle(d);
   if(!angles.some(v=>Math.min(Math.abs(v-u),TAU-Math.abs(v-u))<1e-5))angles.push(u);
  }
  angles.sort((a,b)=>a-b);
  if(angles.length<8)return null;
  const step=TAU/angles.length;
  const error=Math.max(...angles.map((a,i)=>Math.abs((angles[(i+1)%angles.length]+(i===angles.length-1?TAU:0))-a-step)));
  if(error>1e-4)return null;
  const origin=angle(c.x);
  const phase=Math.max(...angles.map(a=>Math.abs(a-origin-Math.round((a-origin)/step)*step)));
  rings.push({radius:c.r,sectors:angles.length,maxAngleError:error,circleBasisPhaseError:phase,phase:angles[0]});
 }
 const n=rings[0].sectors,step=TAU/n,hasTwo=C.length===2;
 if(rings.some(v=>v.sectors!==n))return null;
 const p0=rings[0].phase,mod=(a,b)=>(a%b+b)%b,
  angular=VF.map((v,i)=>!hasTwo&&layer[i]===1?null:mod(Math.round((angle(v.d)-p0)/step),n));
 const jointPhase=Math.max(...VF.flatMap((v,i)=>{
  if(angular[i]===null)return [];
  const w=angle(v.d)-p0;
  return [Math.abs(w-Math.round(w/step)*step)];
 }));
 const t=sf.triangleIndices;
 if(t.length/3!==n*(hasTwo?2:1)||jointPhase>1e-4)return null;
 const B=Array.from({length:n},()=>[]);
 for(let j=0;j<t.length;j+=3){
  const sy=Array.from(t.slice(j,j+3),k=>[layer[k],angular[k]]);
  if(new Set(sy.map(s=>s[0])).size!==2)return null;
  const ix=[...new Set(sy.map(s=>s[1]).filter(a=>a!==null))];
  if(ix.length!==2)return null;
  const k=mod(ix[0]+1,n)===ix[1]?ix[0]:mod(ix[1]+1,n)===ix[0]?ix[1]:null;
  if(k===null)return null;
  B[k].push(sy.filter(s=>s[1]!==null).map(([w,i])=>w*2+mod(i-k,n)).sort((a,b)=>a-b));
 }
 const rising=new Set(['0,1,3','0,2,3']),falling=new Set(['0,1,2','1,2,3']),diag=[];
 for(const q of B){
  if(q.length!==(hasTwo?2:1)||new Set(q.map(v=>v.join(','))).size!==q.length)return null;
  if(!hasTwo){if(q[0].join(',')!=='0,1')return null;continue;}
  if(q.every(v=>rising.has(v.join(','))))diag.push(1);
  else if(q.every(v=>falling.has(v.join(','))))diag.push(-1);
  else return null;
 }
 return {rings:rings.map(({phase,...rest})=>rest),maxSupportError:max,triangles:t.length/3,jointPhase,
         rising:diag.filter(x=>x===1).length,falling:diag.filter(x=>x===-1).length};
}
for(const leaf of fs.readdirSync(dir).filter(s=>/\.sldprt$/i.test(s)).sort()){
 const b=fs.readFileSync(p.join(dir,leaf)),id=createHash('sha256').update(b).digest('hex');
 let all,primary,Cfg,M;
 try{
  all=P.streams(b,codec);
  const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  primary=P.extractPrimary(b,native,codec);
  if(primary.candidates.length!==1&&primary.chosenBy!=='Header2'){add('ambiguous');continue;}
  Cfg=P.assemble(native,primary.name,codec,{});if(Cfg.parsed.error){add('nativeInvalid');continue;}
  M=build(Cfg.parsed);
 }catch{add('nativeFailed');continue;}
 add('native');
 const cone=M.faces.filter(x=>x.surface.type==='cone');
 if(!cone.length)continue;
 add('partsWithCones');
 const eligible=[];
 for(const f of cone){
  add('nativeConeFaces');
  const edges=[...new Set(f.loops.flatMap(l=>l.coedges.map(q=>q.edge)))].map(k=>M.edges.get(k)),R=edges.map(ring);
  if(R.length>0&&R.length<=2&&R.every(x=>x&&Math.abs(Math.abs(G.dot(x.n,f.surface.a))-1)<1e-12)){
   const a=f.surface.a, names=f.loops.flatMap(l=>l.coedges);
   const feature={
    faceSense:f.sameSense,surfaceSense:f.surface.sense,
    angleSign:Math.sign(f.surface.angle),
    ringAxes:R.map(c=>Math.sign(G.dot(c.n,a))),
    ringEdgeSense:edges.map(e=>e.sameSense),ringConsense:edges.map(e=>names.find(c=>c.edge===e.id)?.sense??null),
    heightOrder:R.length===2?Math.sign(G.dot(G.sub(R[1].c,R[0].c),a)):null,
    increasingRadius:R.length===2?Math.sign(R[1].r-R[0].r):null,
   };
   eligible.push({face:f.id,surface:f.surface,edges:R,feature});
  }
 }
 if(!eligible.length)continue;
 add('partsWithFullCones');
 const S=D.parseSLDPRT(b,z.inflateRawSync,z.inflateSync);
 if(!S.faces?.length){add('partsWithoutDisplay');continue;}
 const v=saved(Object.keys(all),x=>all[x]);
 for(const x of eligible){
  add('fullConeFaces');
  const A=S.faces.map(f=>test(x.surface,f,x.edges)).filter(Boolean);
  if(A.length===1)add('uniqueUniformRing');
  if(A.length>1)add('ambiguousDisplayRing');
  if(A.length)out.push({file:id,code:v.version??v.history.at(-1)?.version??null,face:x.face,boundaryRings:x.edges.length,
     feature:x.feature,halfAngle:x.surface.angle,partFaces:M.faces.length,displayMatches:A});
 }
}
console.log(JSON.stringify({counts:C,cases:out},null,2));
