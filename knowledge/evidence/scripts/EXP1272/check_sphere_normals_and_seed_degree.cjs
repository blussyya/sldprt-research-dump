'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,legacyPath,modernPath,file,u,v]=process.argv.slice(2);
const legacy=require(path.resolve(legacyPath,'native_sphere_core.cjs'));
const modern=require(path.resolve(modernPath,'modern_sphere_core.cjs'));
const D=require(path.resolve(reader,'src/display'));
const {G,sphere}=legacy.loadReader(reader),U=Number(u),V=Number(v),tau=2*Math.PI;
const raw=fs.readFileSync(file),{S,schema}=sphere(raw),Y=G.cross(S.a,S.x);
const W=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync).faces;
assert.equal(W.length,1);
const [F]=W,du=tau/U,dv=Math.PI/V,mod=(v,n)=>(v%n+n)%n;
const observed=[];
const nativeSchedules={legacy,modern};
const hash=parts=>createHash('sha256').update(parts).digest('hex');

for(let i=0;i<F.vertexCount;i++){
 const p=Array.from(F.vertices.slice(i*3,i*3+3)),q=G.sub(p,S.c);
 const x=G.dot(q,S.x),y=G.dot(q,Y),z=G.dot(q,S.a);
 const b=Math.round((Math.atan2(z,Math.hypot(x,y))+Math.PI/2)/dv);
 const a=b===0||b===V?-1:mod(Math.round(Math.atan2(y,x)/du),U);
 observed.push([a,b]);
}
const runs=[];let end=0;
for(const width of F.stripLengths){runs.push(observed.slice(end,end+width)); end+=width;}
assert.equal(end,F.vertexCount);
const xy=([a,b])=>a+':'+b, eq=(a,b)=>a.every((q,i)=>q===b[i]);
const edged=(p,q)=>[xy(p),xy(q)].sort().join('|');
const bitwise=(a,b)=>a.every((q,i)=>Object.is(q,b[i]));
const TRI=[],edges=new Map();
for(const R of runs) {
 const g=[];
 for(let i=0;i+2<R.length;i++){
  const a=TRI.length+g.length;
  const tri=R.slice(i,i+3), e=tri.map((p,j)=>edged(p,tri[(j+1)%3]));
  for(const k of e) {if(!edges.has(k))edges.set(k,[]);edges.get(k).push(a);}
  g.push(e);
 }
 TRI.push(...g);
}
assert([...edges.values()].every(q=>q.length===2));
const consumed=new Set();
const dMin=[],dGiven=[],deltas=[],byEnd={};
const degree=q=>q.reduce((n,e)=>n+Number(edges.get(e).some(i=>consumed.has(i))),0);
for(let r=runs.length-1,p=TRI.length;r>=0;r--){
 const n=runs[r].length-2;
 p-=n;
 let low=4,high=0;
 for(let i=0;i<TRI.length;i++) if(!consumed.has(i)){
  const z=degree(TRI[i]); low=Math.min(z,low); high=Math.max(z,high);
 }
 const d=degree(TRI[p]);
 dMin.push(3-high); dGiven.push(3-d);deltas.push(high-d);
 for(let i=0;i<n;i++)consumed.add(p+i);
}
for(const d of deltas)byEnd[d]=(byEnd[d]??0)+1;

function rotations(n,a,h){
 let c=Math.cos(a),s=Math.sin(a);
 const x=Math.cos(h),y=Math.sin(h);
 return Array.from({length:n},()=>{const pair=[c,s];[c,s]=[c*x-s*y,s*x+c*y];return pair;});
}
const az=rotations(U+1,0,du),fwd=rotations(V+1,-Math.PI/2,dv),
      back=rotations(V+1,Math.PI/2,-dv).reverse(),pol=rotations(V+1,Math.PI,-S.sense*dv);
let mix=0;
const scalarAz=Array.from({length:U+1},(_,i)=>{const y=i===U?tau:mix;mix+=du;return [Math.cos(y),Math.sin(y)];});
const lat={
 direct:j=>Math.sin(-Math.PI/2+j*dv),
 forward:j=>fwd[j][1],
 backward:j=>back[j][1],
 polar:j=>pol[j][0],
};
const polePolicy={
 legacy:(low,j)=>j===V?low+1:low,
 reverse:(low,j)=>j===V?low:low+1,
 low:low=>low,
 high:low=>low+1,
 zero:()=>0,
};
const poleAz={
 wrapped:i=>az[mod(i,U)],
 unwrapped:i=>az[i],
 scalar:i=>scalarAz[i],
};
function candidate(run,k,L,C,T,clean) {
 const [i,j]=run[k], cv=Math.cos(-Math.PI/2+j*dv);
 let a=az[Math.max(i,0)];
 if(i<0){
  const [k0,k1]=(k===0?run.slice(1,3):k===run.length-1?run.slice(-3,-1):
                        [run[k-1],run[k+1]]).map(q=>q[0]);
  assert(k0>=0&&k1>=0);
  const l=mod(k1-k0,U)===1?k0:k1;
  assert.equal(mod(l+1,U),l===k0?k1:k0);
  a=T(C(l,j));
 }
 const [ct,st]=a;
 const n=S.a.map((x,k)=>Math.fround((S.x[k]*ct+Y[k]*st)*cv+x*L(j)));
 return clean?n.map(x=>x===0?0:x):n;
}
function compare(R) {
 const report=[];
 assert(R.reduce((n,r)=>n+r.length,0)===F.vertexCount);
 for(const [L,fn] of Object.entries(lat)) for(const [C,policy] of Object.entries(polePolicy))
  for(const [T,angle] of Object.entries(poleAz)) for(const clean of [true,false]){
   let index=0,exact=0,poles=0,interior=0,zeroOnly=0,abs=0;
   const misses=[];
   for(const run of R)for(let k=0;k<run.length;k++,index++){
    const want=Array.from(F.normals.slice(index*3,index*3+3));
    const got=candidate(run,k,fn,policy,angle,clean);
    if(bitwise(got,want)){
     exact++;
     if(run[k][0]<0)poles++;
     else interior++;
    }else {
     if(eq(got,want))zeroOnly++;
     if(misses.length<12)misses.push({slot:index,chart:run[k],axes:got.map((v,i)=>!Object.is(v,want[i]))});
    }
    abs=Math.max(abs,...got.map((v,i)=>Math.abs(v-want[i])));
   }
   report.push({latitude:L,poleAddress:C,poleTrig:T,normalizeZeros:clean,exact,poles,interior,zeroOnly,abs,misses});
  }
 return report.sort((a,b)=>b.exact-a.exact||a.abs-b.abs);
}
const frozen={};
for(const [label,core] of Object.entries(nativeSchedules)) {
 let p;
 try{p=core.predict(raw,U,V,core.loadReader(reader));}
 catch(e){if(e.code!=='ERR_ASSERTION')throw e;frozen[label]={rejected:true};continue;}
 {
  const r=p.model.runs;
  const equal=p.indices.length===F.triangleIndices.length&&p.indices.every((v,i)=>v===F.triangleIndices[i]);
  const same=r.flat().length===observed.length&&r.flat().every((q,i)=>eq(q,observed[i]));
  frozen[label]={indexExact:equal,addressesExact:same};
  if(equal&&same)frozen[label].normalCandidates=compare(r);
 }
}
const bytes=Buffer.alloc(F.normals.length*4);
F.normals.forEach((q,i)=>bytes.writeFloatLE(q,i*4));
console.log(JSON.stringify({sha:hash(raw),schema,grid:[U,V],strips:runs.length,savedNormalSHA256:hash(bytes),
 normals:F.normals.length/3,poles:observed.filter(q=>q[0]<0).length,
 reverseDegree:{firstTwelveDegrees:dGiven.slice(0,12),firstTwelveMinima:dMin.slice(0,12),aboveMinimum:byEnd},
 measuredNormalCandidates:compare(runs),frozen},null,2));
