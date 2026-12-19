'use strict';

// Compare the source cylinder and predicted rings after testing the earlier finite stock.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scope,poses,spans,diameters]=process.argv.slice(2).map(v=>p.resolve(v));
const P=require(p.join(reader,'src/parasolid/partition'));
const XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native'));
const G=require(p.join(reader,'src/geom/eval'));
const {interval}=require(p.join(reader,'src/brep/compare'));
const TAU=2*Math.PI;
const {delta}=require('../EXP659/delta_with_forks.cjs');
const E=1e-9,H=1e-12,W=new Map(),V=new Map(),K=new Map(),summary={},rows=[];
const compared=new Map(),sizes=new Map();
const localCharts=process.argv.includes("--local-chart-witnesses");
for(const row of JSON.parse(fs.readFileSync(diameters)).rows){
  const [h,i,code,owner,at,kind,role,child,name,p,value,observed,agrees,face]=row;
  if(!agrees||role.startsWith('nearCountersink'))continue;
  const k=[h,i,at,face,role].join(':');
  if(!sizes.has(k))sizes.set(k,new Set());
  sizes.get(k).add(value/2);
}
function compareRings(face,M,point,normal,levels,radius){
  if(face?.surface?.type!=='cylinder')return {status:'notCylinder'};
  const s=face.surface;
  const support=Math.max(norm(G.cross(diff(s.p,point),normal)),Math.abs(s.r-radius));
  if(support>E||norm(G.cross(s.a,normal))>H)return {status:'differentSupport'};
  if(face.loops.length!==2)return {status:'nativeLoopCount:'+face.loops.length};
  const loops=face.loops.map(lp=>closedCircularLoop(lp,M));
  if(loops.some(q=>q===null))return {status:'loopNotCompleteCircle'};
  const firstEnd=sum(diff(loops[0].centre,point),normal);
  loops.sort((a,b)=>sum(diff(a.centre,point),normal)-sum(diff(b.centre,point),normal));
  // These frame values stay in the caller's local workspace unless explicitly shared.
  const chart=localCharts?{offset:s.p,axis:s.a,x:s.x,radius:s.r,sense:face.sameSense,loops,
    firstRail:Math.abs(firstEnd-levels[0])<=E?0:1}:null;
  const match=[],controls=[];
  for(const [k,ring]of loops.entries()){
    if(norm(G.cross(ring.normal,normal))>H)return {status:'differentRingNormal'};
    const expected=point.map((q,j)=>q+levels[k]*normal[j]);
    match.push(Math.max(dist(ring.centre,expected),Math.abs(ring.radius-radius)));
    controls.push(Math.max(dist(ring.centre,expected),Math.abs(ring.radius-radius-1e-6)));
  }
  return {status:Math.max(...match)<=E?'bothBoundaryRings':'differentRingGeometry',
          ...(chart?{chart}:{}),ringResidualMetres:Math.max(...match),shiftedRadiusResidualMetres:Math.max(...controls)};
}
const key=(h,i,a)=>[h,i,a].join(':');
const sum=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0);
const diff=(a,b)=>a.map((v,j)=>v-b[j]);
const norm=x=>Math.hypot(...x);
const dist=(a,b)=>norm(diff(a,b));
const gap=(a,b)=>Math.max(...diff(a,b).map(Math.abs));
function bump(k,n=1){summary[k]=(summary[k]??0)+n;}

for(const q of JSON.parse(fs.readFileSync(poses)).rows){
  const s=q.samples.find(x=>x[0]===q.word);
  if(!s || Math.abs(norm(q.normal)-1)>H) continue;
  const k=key(q.file,q.stream,q.nameAt);
  if(!V.has(k))V.set(k,new Map());
  V.get(k).set([...s[3],...q.normal].join(':'),[s[3],q.normal]);
}
for(const row of JSON.parse(fs.readFileSync(spans)).rows){
  const [h,i,c,owner,at,face,role,nominal,e0,variants,st]=row;
  const k=key(h,i,at);
  if(!K.has(k))K.set(k,[]);
  K.get(k).push({h,i,c,owner,at,face,role,nominal,e0,variants,st});
}
for(const q of JSON.parse(fs.readFileSync(scope)).report){
  if(!W.has(q.h))W.set(q.h,new Map());
  const f=W.get(q.h);
  if(!f.has(q.i))f.set(q.i,[]);
  f.get(q.i).push(q);
}

function nativeFaces(model,body){
  const nodes=new Map(model.nodes.map(v=>[v.index,v]));
  return new Set(model.nodes.filter(x=>x.type===14&&nodes.get(x.values.shell||x.values.front_shell)?.values.body===body)
                  .map(v=>v.values.node_id??v.index));
}
const curveBase=c=>c?.type==='trimmed'?curveBase(c.basis):c;
function faceLines(face, M){
  const loops=[];
  for(const lp of face.loops){
    const degree=new Map(),segments=[];
    for(const q of lp.coedges){
      const e=M.edges.get(q.edge);
      if(!e || curveBase(e.curve)?.type!=='line' || e.v?.length!==2 || e.v[0]===e.v[1])return null;
      const [U,V]=e.v, a=M.vertices.get(U)?.p,b=M.vertices.get(V)?.p;
      if(!a || !b || dist(a,b)<=H)return null;
      degree.set(U,(degree.get(U)??0)+1);degree.set(V,(degree.get(V)??0)+1);
      segments.push([a,b,U,V,q.edge]);
    }
    if(segments.length<3 || [...degree.values()].some(n=>n!==2))return null;
    loops.push(segments);
  }
  return loops.length?loops:null;
}
function closedCircularLoop(lp,M){
  const all=lp.coedges.map(q=>{const e=M.edges.get(q.edge);return e?interval(e,M.vertices):null;});
  if(!all.length||all.some(q=>q?.c?.type!=='circle'))return null;
  const first=all[0].c, spans=[];
  const cross=G.cross(first.n,[1,0,0]),u=G.unit(norm(cross)>.1?cross:G.cross(first.n,[0,1,0]));
  const v=G.cross(first.n,u);
  for(const q of all){
    const c=q.c, turn=q.t1-q.t0;
    if(Math.abs(c.r-first.r)>E||dist(c.c,first.c)>E||norm(G.cross(c.n,first.n))>H||
       !Number.isFinite(turn)||turn<=H||turn>TAU+E)return null;
    const x=diff(G.curvePoint(c,sum(c.n,first.n)>0?q.t0:q.t1),first.c);
    const start=(Math.atan2(sum(x,v),sum(x,u))+TAU)%TAU;
    if(turn>=TAU-E)spans.push([0,TAU]);
    else if(start+turn<=TAU)spans.push([start,start+turn]);
    else spans.push([start,TAU],[0,start+turn-TAU]);
  }
  let end=0;
  for(const [a,b]of spans.sort((x,y)=>x[0]-y[0])){
    if(Math.abs(a-end)>E)return null;
    end=b;
  }
  return Math.abs(end-TAU)<=E?{centre:first.c,radius:first.r,normal:first.n,x:first.x}:null;
}
function loops(face,M){
  const out=[];
  for(const item of face.loops){
    const line=faceLines({...face,loops:[item]},M);
    if(line){out.push({segments:line[0]});continue;}
    const circle=closedCircularLoop(item,M);
    if(!circle)return null;
    out.push(circle);
  }
  return out.length?out:null;
}
function areaContains(L,p,n){
  const drop=[0,1,2].reduce((j,k)=>Math.abs(n[j])>=Math.abs(n[k])?j:k);
  const [u,v]=[0,1,2].filter(j=>j!==drop);
  let within=false;
  for(const item of L){
    if(!item.segments){
      const x=diff(p,item.centre),d=sum(x,item.normal);
      const radial=norm(x.map((v,j)=>v-d*item.normal[j]));
      if(Math.abs(d)>E||Math.abs(radial-item.radius)<=E)return null;
      if(radial<item.radius)within=!within;
      continue;
    }
    for(const [a,b]of item.segments){
    const da=[a[u]-p[u],a[v]-p[v]],db=[b[u]-p[u],b[v]-p[v]];
    const edge=diff(db,da),size=norm(edge);
    if(size<=H)return null;
    const pos=-sum(da,edge)/size;
    const rayDist=Math.abs(da[0]*db[1]-da[1]*db[0])/size;
    if(rayDist<=E && pos>=-E && pos<=size+E)return null;
    if((da[1]>0)!==(db[1]>0) && da[0]-da[1]*(db[0]-da[0])/(db[1]-da[1])>0)within=!within;
    }
  }
  return within;
}
function stock(model,M,body,point,normal){
  const I=nativeFaces(model,body),levels=[];
  const F=M.faces.filter(q=>I.has(q.id));
  const analytic={circleLoops:0,parallelSides:0,excludedOtherCylinders:0};
  if(!F.length)return {reason:'noStockFaces'};
  for(const f of F){
    if(f.surface?.type==='cylinder'){
      const cy=f.surface, e=G.cross(normal,cy.a), r=G.cross(diff(point,cy.p),cy.a);
      const d=sum(e,e), g=sum(r,r)-cy.r*cy.r;
      if(d<=H*H){
        if(Math.abs(norm(r)-cy.r)>E){analytic.parallelSides++;continue;}
        return {reason:'rayTouchesParallelCylinder'};
      }
      const l=sum(e,r), disc=l*l-d*g;
      const error=Math.max(E*E*d,32*Number.EPSILON*(Math.abs(l*l)+Math.abs(d*g)));
      if(disc < -error){analytic.excludedOtherCylinders++;continue;}
      return {reason:'possibleCylinderIntersection'};
    }
    if(f.surface?.type!=='plane')return {reason:'unsupportedStockSurface'};
    const n=f.surface.n,q=f.surface.p;
    const d=sum(normal,n),s=sum(diff(q,point),n);
    if(Math.abs(d)<=H){
      if(Math.abs(s)<=E)return {reason:'coplanarRay'};
      continue;
    }
    const t=s/d;
    if(!Number.isFinite(t))return {reason:'nonfiniteRay'};
    const pts=loops(f,M);
    if(!pts)return {reason:'openOrCurvedBoundary'};
    analytic.circleLoops+=pts.filter(q=>!q.segments).length;
    const query=point.map((v,j)=>v+t*normal[j]),within=areaContains(pts,query,n);
    if(within===null)return {reason:'boundaryRay'};
    if(within)levels.push([t,f.id]);
  }
  levels.sort((a,b)=>a[0]-b[0]);
  if(levels.length%2 || levels.some((a,j)=>j&&Math.abs(a[0]-levels[j-1][0])<=E))return {reason:'ambiguousParity'};
  return {levels,analytic};
}
function unchangedPlaneWitness(later,L,earlier,M,body){
  const I=nativeFaces(later,body),J=nativeFaces(earlier,body);
  const others=new Map(L.faces.filter(q=>I.has(q.id)).map(q=>[q.id,q]));
  const same=[];
  for(const f of M.faces){
    if(!J.has(f.id)||f.surface?.type!=='plane')continue;
    const b=others.get(f.id);
    if(b?.surface?.type!=='plane'||gap(f.surface.n,b.surface.n)>H||gap(f.surface.p,b.surface.p)>E)continue;
    const a0=faceLines(f,M),b0=faceLines(b,L);
    if(!a0||!b0||a0.length!==b0.length)continue;
    const order=r=>r.flat().sort((a,b)=>a[4]-b[4]);
    const left=order(a0),right=order(b0);
    if(left.length!==right.length)continue;
    if(left.every((v,j)=>v[4]===right[j][4]&&v[2]===right[j][2]&&v[3]===right[j][3]&&
                 gap(v[0],right[j][0])<=E&&gap(v[1],right[j][1])<=E))same.push(f.id);
  }
  return same.sort((a,b)=>a-b);
}
function intersection(levels,nominal,dz){
  const ranges=[];
  for(let i=0;i<levels.length;i+=2){
    const a=Math.max(nominal[0],levels[i][0]+dz),b=Math.min(nominal[1],levels[i+1][0]+dz);
    if(b-a>E)ranges.push([a,b]);
  }
  return ranges.length===1?ranges[0]:null;
}

for(const filename of fs.readdirSync(root,{recursive:true}).sort()){
  if(!filename.toLowerCase().endsWith('.sldprt'))continue;
  const raw=fs.readFileSync(p.join(root,filename)),full=createHash('sha256').update(raw).digest('hex'),h=full.slice(0,8);
  const jobs=W.get(h);
  if(!jobs)continue;
  W.delete(h);
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,full+'.json.gz')))),S=P.streams(raw);
  for(const [i,work]of jobs){
    const rec=map.streams.find(s=>s.id===i),part=rec.name.replace(/-ResolvedFeatures$/, '-Partition');
    const b=S[part]??S[part.split('/').at(-1)]??(rec.name.endsWith('Config-0-ResolvedFeatures')?(S.Partition??S['Contents/Partition']):null);
    if(!b)continue;
    const sections=P.sections(b,0).out;
    for(const [j,v]of sections.entries()){
      const scoped=work.filter(q=>q.partition===j),after=sections[j+1];
      if(v.kind!=='partition'||!scoped.length||after?.kind!=='deltas')continue;
      const bytes=Buffer.from(v.body),parsed=XT.parse(bytes,true);
      if(parsed.error)continue;
      const wanted=new Set(scoped.flatMap(q=>[q.later,q.earlier]));
      const models=new Map(wanted.has(null)?[[null,parsed]]:[]);
      const r=delta(Buffer.from(after.body),{bytes,parsed},XT,(s,values)=>{
        if(s.header[4]===0&&wanted.has(s.id)) models.set(s.id,{...parsed,nodes:[...values.values()]});
      });
      if(r.error||Object.keys(r.mismatch??{}).length)continue;
      const built=new Map();
      function load(id){
        if(!built.has(id)){
          const native=models.get(id);
          if(!native)throw Error('checked main-path state missing');
          built.set(id,build(native));
        }
        return built.get(id);
      }
      for(const q of scoped){
        bump(q.previousAllPlanar?'planarInputs':'nonplanarInputs');
        const poses=V.get(key(h,i,q.at));
        const claims=(K.get(key(h,i,q.at))??[]).filter(v=>v.face===q.face&&v.role===q.role)
          .flatMap(v=>v.st.filter(st=>st[1]===q.body&&st[2].some(k=>k[0]===j&&k[1]===q.later)).map(st=>({v,obs:st[0]})));
        if(poses?.size!==1||!claims.length){bump('noUniquePoseOrNativeSpan');continue;}
        const prior=load(q.earlier),later=load(q.later),A=models.get(q.earlier),B=models.get(q.later);
        const identity=unchangedPlaneWitness(B,later,A,prior,q.body);
        if(!q.sameGuid&&!identity.length){bump('noUnchangedSupport');continue;}
        const [[point,normal]]=[...poses.values()];
        const start=stock(A,prior,q.body,point,normal);
        if(start.reason){bump(start.reason);continue;}
        for(const {v,obs}of claims){
          const computed=intersection(start.levels,v.nominal,0);
          if(!computed){bump('noUniqueClippedInterval');continue;}
          const error=gap(computed,obs),before=gap(v.nominal,obs);
          const box=v.variants[0][0],axial=v.variants[2][0];
          const beforeBox=box?gap(box,obs):null,beforeAxial=axial?gap(axial,obs):null;
          const shift=intersection(start.levels,v.nominal,1e-6);
          const id=[h,i,q.at,q.face,q.role,q.body,j,q.later,q.earlier].join(':');
          const duplicate=compared.get(id);
          if(duplicate){
            if(gap(duplicate.computed,computed)>E||gap(duplicate.observed,obs)>E||
               gap(duplicate.nominal,v.nominal)>E)throw Error('duplicate native span disagrees');
            bump('duplicateComparisons');
            continue;
          }
          compared.set(id,{computed,observed:obs,nominal:v.nominal});
          bump('compared');bump('exact',+(error<=E));
          bump(q.previousAllPlanar?'planarCompared':'nonplanarCompared');
          bump(q.previousAllPlanar?'planarExact':'nonplanarExact',+(error<=E));bump('nominalExact',+(before<=E));
          bump('wholeBoxExact',+(beforeBox!==null&&beforeBox<=E));
          bump('axialBoxExact',+(beforeAxial!==null&&beforeAxial<=E));
          bump('onlyPreBoreStock',+(error<=E&&before>E&&(beforeAxial===null||beforeAxial>E)));
          bump('newOverNominal',+(error<=E&&before>E));
          bump('shiftedAlsoMatchesNew',+(error<=E&&before>E&&shift!==null&&gap(shift,obs)<=E));
          const radii=sizes.get([h,i,q.at,q.face,q.role].join(':'));
          const rings=radii?.size===1?compareRings(later.faces.find(f=>f.id===q.face),later,point,normal,computed,[...radii][0]):
            {status:'noUniqueSourceRadius'};
          bump('rings:'+rings.status);
          bump('shiftedRadiusAlsoMatchesRings',+(rings.status==='bothBoundaryRings'&&rings.shiftedRadiusResidualMetres<=E));
          rows.push({...q,identityWitnesses:identity,stockCaps:start.levels,analytic:start.analytic,computed,observed:obs,error,before,beforeBox,beforeAxial,rings});
        }
      }
    }
  }
}
if(W.size)throw Error('missing source file');
summary.files = new Set(rows.map(q=>q.h)).size;
summary.versions = [...new Set(rows.map(q=>q.c))].sort((a,b)=>a-b);
summary.maxResidualMetres = Math.max(0,...rows.map(q=>q.error));
console.log(JSON.stringify({summary,rows},null,1));
