'use strict';
module.exports=(G,edgePath)=>{
 const {dist,add,mul,curvePoint,curveProject,TAU}=G;
const pointKey=p=>p.map(x=>x||0).join(',');
function boundary(f){
 const edges=new Map(), points=new Map();
 for(let j=0;j<f.vertexCount;j++){
  const v=Array.from(f.vertices.slice(3*j,3*j+3));points.set(pointKey(v),v);
 }
 for(let j=0;j<f.triangleIndices.length;j+=3){
  const ids=Array.from(f.triangleIndices.slice(j,j+3),i=>pointKey(Array.from(f.vertices.slice(3*i,3*i+3))));
  if(new Set(ids).size!==3)continue;
  for(let k=0;k<3;k++){
   const pair=[ids[k],ids[(k+1)%3]].sort();const h=pair.join('/');
   if(!edges.has(h))edges.set(h,{pair,n:0}); edges.get(h).n++;
  }
 }
 const out=[...edges.values()].filter(q=>q.n===1).map(q=>q.pair);
 return {edges:out.length,points:[...new Set(out.flat())].map(s=>points.get(s))};
}
function distance(c,t0,t1,p){
 let pr=curveProject(c,p).t;
 const L=Math.min(t0,t1),R=Math.max(t0,t1);
 if(c.type==='circle'||c.type==='ellipse'){
  while(pr<L)pr+=TAU;while(pr>R&&pr-TAU>=L)pr-=TAU;
 }
 pr=Math.min(R,Math.max(L,pr));
 return dist(p,curvePoint(c,pr));
}

function inspect(f,m,b){
 let supported=true;
 const E=[],ends=[];
 for(const L of f.loops){
  for(const co of L.coedges){
   const e=m.edges.get(co.edge);
   if(!['line','circle','ellipse'].includes(e?.curve?.type==='trimmed'?e.curve.basis?.type:e?.curve?.type)){supported=false;continue;}
   const o=edgePath(e,m.vertices);
   if(!['line','circle','ellipse'].includes(o.c.type)){supported=false;continue;}
   E.push(o);
   if(e.v)for(const v of e.v)ends.push(m.vertices.get(v).p);
  }
 }
 if(!supported||!E.length||!b.points.length)return null;
 const toCurves=points=>Math.max(...points.map(p=>Math.min(...E.map(x=>distance(x.c,x.t0,x.t1,p)))));
 const residual=toCurves(b.points);
 const endpoints=ends.length?Math.max(...ends.map(p=>Math.min(...b.points.map(v=>dist(v,p))))):null;
 const shifted=f.surface.type==='plane'?toCurves(b.points.map(p=>add(p,mul(f.surface.x,1e-6)))):null;
 return {face:f.id,loops:f.loops.map(l=>l.coedges.length),boundaryVertices:b.points.length,
         boundaryToTrimMetres:residual,trimEndpointsToBoundaryMetres:endpoints,shiftedBoundaryMetres:shifted};
}


 return {boundary,inspect};
};
