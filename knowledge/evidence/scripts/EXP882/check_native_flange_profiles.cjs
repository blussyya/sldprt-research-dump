'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const C=require('../EXP880/checked-native.json');
const inputs=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_flange_profile.py'),root,maps],
                                    {env:{...process.env,NATIVE:'1'}}));
const targets=new Map(inputs.map(q=>[q.file,q]));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {add,sub,dot,mul,dist}=G,T=1e-9;
const all=[];

function measure(q,r,J,K){
 const Q=q.pose,axes=[0,1,2].map(i=>[Q[i],Q[i+3],Q[i+6]]),v=Q.slice(9);
 const local=a=>add(axes.map(w=>dot(w,a)),v);
 const wrong=a=>add([0,3,6].map(i=>dot(Q.slice(i,i+3),a)),v);
 const base=J.edges.get(r.oldEdge),endpoints=base.v.map(h=>J.vertices.get(h).p);
 const xy=q.baseline.map(u=>[...u,0]);
 const orderedError=(P,Q)=>Math.min(Math.max(dist(P[0],Q[0]),dist(P[1],Q[1])),
                       Math.max(dist(P[0],Q[1]),dist(P[1],Q[0])));
 const oldMatch=orderedError(endpoints.map(local),xy),oldWrong=orderedError(endpoints.map(wrong),xy);
 assert(oldMatch<T&&oldWrong>1e-6);
 assert(orderedError(endpoints.map(P=>add(local(P),[1e-6,0,0])),xy)>T);
 const fp=f=>[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(x=>K.edges.get(x.edge).v??[])))]
             .map(i=>local(K.vertices.get(i).p));
 const normal=axes[1],innerCap=J.faces.find(f=>f.id===r.thicknessFaces[1]);
 assert(innerCap?.surface.type==='plane');
 const stockBottom=local(innerCap.surface.p)[1],thickness=-stockBottom;
 assert(Math.abs(r.thickness-thickness)<T);
 const heightError=Math.abs(q.d7-thickness-q.height);
 assert(heightError<T);
 const tips=K.faces.filter(f=>f.body===r.later.body&&f.surface.type==='plane'&&
            dist(mul(f.surface.n,f.sameSense?1:-1),normal)<1e-12&&
            Math.abs(local(f.surface.p)[1]-q.height)<T);
 assert.equal(tips.length,1);
 const [tip]=tips,V=fp(tip);
 assert.equal(V.length,4);
 const extent=(A,k)=>[Math.min(...A.map(p=>p[k])),Math.max(...A.map(p=>p[k]))];
 const xerr=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
 const width=xerr(extent(V,0),q.new);
 const tipHeightError=Math.max(...V.map(u=>Math.abs(u[1]-q.height)));
 const extentW=extent(V,2),tipThicknessError=Math.abs(extentW[1]-extentW[0]-thickness);
 assert(Math.max(width,tipHeightError,tipThicknessError)<T);
 const bend=[];
 for(const c of r.clips){
  const f=K.faces.find(f=>f.id===c.face);
  const e=fp(f);
  const x=xerr(extent(e,0),q.new),withoutTrim=xerr(extent(e,0),q.base);
  assert(x<T);
  if(q.dimensions.length)assert(withoutTrim>1e-6);
  else assert(withoutTrim<T);
  bend.push({face:f.id,trimVertices:e.length,profileExtentError:x,noInsetControl:withoutTrim});
 }
 const uncorrectedHeight=Math.abs(local(tip.surface.p)[1]-q.d7);
 assert(uncorrectedHeight>1e-6);
 const {frame,pose,baseline,base:stock,new:widths,...fields}=q;
 return {...fields,stockWidth:stock[1]-stock[0],profileWidth:widths[1]-widths[0],earlier:r.earlier,later:r.later,earlierLine:r.oldEdge,
         sourceLineError:oldMatch,oppositeMatrixError:oldWrong,thickness,tipFace:tip.id,
         tipHeightError,tipWidthError:width,tipThicknessError,heightError,uncorrectedHeight,bend};
}

for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(raw).digest('hex'),q=targets.get(h);
 if(!q)continue;
 targets.delete(h);
 const r=C.find(x=>x.file===h),S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 assert(S[0].kind==='partition'&&S[1].kind==='deltas');
 const bytes=Buffer.from(S[0].body),parsed=XT.parse(bytes,true),states=new Map();
 assert(!parsed.error);
 const d=delta(Buffer.from(S[1].body),{bytes,parsed},XT,(g,live)=>{
  if(g.id===r.earlier.state||g.id===r.later.state)states.set(g.id,{g,M:build({...parsed,nodes:[...live.values()]})});
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
 const prior=states.get(r.earlier.state),after=states.get(r.later.state);
 assert(after.g.to===prior.g.id);
 all.push(measure(q,r,prior.M,after.M));
}
assert.equal(targets.size,0);
console.log(JSON.stringify(all.sort((a,b)=>a.file.localeCompare(b.file)),null,2));
