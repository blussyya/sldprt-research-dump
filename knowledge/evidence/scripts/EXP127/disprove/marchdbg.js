// Debug: how far each chart point is from a marched polyline.
const fs=require('fs');const [R,part,fid,mj]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {dist}=require('./nurbs');const f=N.faces.find(x=>x.id===+fid),b=f.surface;let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const M=JSON.parse(fs.readFileSync(mj)).stations;
const segd=(q,A,B)=>{const ab=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],aq=[q[0]-A[0],q[1]-A[1],q[2]-A[2]];const L=ab[0]**2+ab[1]**2+ab[2]**2;let t=L?(aq[0]*ab[0]+aq[1]*ab[1]+aq[2]*ab[2])/L:0;t=Math.max(0,Math.min(1,t));return dist(q,[A[0]+ab[0]*t,A[1]+ab[1]*t,A[2]+ab[2]*t]);};
const near=q=>{let bd=Infinity,bk=0;for(let k=0;k+1<M.length;k++){const d=segd(q,M[k].c,M[k+1].c);if(d<bd){bd=d;bk=k;}}return [bd,bk];};
sp.chart.forEach((q,i)=>{const [d,k]=near(q);console.log('chart',i,'dist to polyline',d.toExponential(3),'at station',k,'s',M[k].s.toExponential(4),'ang',M[k].ang.toExponential(3));});
for(const L of [sp.start,sp.end])if(L)L.hvec.forEach((q,i)=>{const [d,k]=near(q);console.log(L.type,i,'dist',d.toExponential(3),'station',k,'s',M[k].s.toExponential(4));});
for(const v of f.loops.flatMap(l=>l.coedges.flatMap(co=>N.edges.get(co.edge).v))){const p=N.vertices.get(v).p;let bd=Infinity,bk=0;M.forEach((m,k)=>{for(const P of m.P){const d=dist(P,p);if(d<bd){bd=d;bk=k;}}});console.log('vertex',v,'nearest contact point',bd.toExponential(3),'station',bk,'s',M[bk].s.toExponential(4),'ang',M[bk].ang.toExponential(3));}
