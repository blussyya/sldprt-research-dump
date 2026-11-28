// look at blend 15483: its two faces, their edges, vertices, spine params; supports and spine surfaces in depth
const {load,FACE}=require('./lib');
const {M,G,Fit}=load(FACE);
const sd=(s,dep=0)=>{if(!s)return 'null';let o=s.type+(s.node||'');
  if(s.type==='offset')o+='(d='+s.d+' of '+sd(s.basis,dep+1)+')';
  if(s.type==='bspline')o+='['+s.ctrl.length+'x'+s.ctrl[0].length+' ku '+s.ku[s.du].toFixed(4)+'..'+s.ku[s.ctrl.length].toFixed(4)+' kv '+s.kv[s.dv].toFixed(4)+'..'+s.kv[s.ctrl[0].length].toFixed(4)+']';
  if(s.type==='blend'&&dep<3){let sp=s.spine;if(sp.type==='trimmed')sp=sp.basis;o+='{'+s.blendType+' r='+s.range+' sup '+s.surfaces.map(q=>sd(q,dep+1)).join(' & ')+' spine '+sp.type+(sp.node||'')+(sp.type==='intersection'?'('+sp.surfaces.map(q=>sd(q,dep+1)).join(' x ')+')':'')+'}';}
  return o;};
const B=M.faces.find(f=>f.id===13093).surface;
console.log('blend15483:',sd(B));
const sp=Fit.spineOf(B,1e-8);console.log('spine fit error',sp.error,'ctrl',sp.curve.ctrl.length,'range',G.curveRange(sp.curve));
// spine arc length
const S=sp.curve,[a,z]=G.curveRange(S);let L=0,prev=G.curvePoint(S,a);const NN=20000;const cum=[0];for(let i=1;i<=NN;i++){const q=G.curvePoint(S,a+(z-a)*i/NN);L+=G.dist(q,prev);prev=q;cum.push(L);}
console.log('spine length m',L);
const arc=t=>{const x=(t-a)/(z-a)*NN,i=Math.floor(x);if(i>=NN)return L;return cum[i]+(cum[i+1]-cum[i])*(x-i);};
const r=Math.abs(B.range[0]);
for(const fid of [13093,13171]){const f=M.faces.find(x=>x.id===fid);console.log('face',fid,'sameSense',f.sameSense,'loops',f.loops.length);
  for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge);let c=e.curve;if(c.type==='trimmed')c=c.basis;
    const vs=(e.v||[]).map(id=>{const p=M.vertices.get(id).p,pr=G.curveProject(S,p);return id+'@t='+pr.t.toFixed(4)+'(s='+arc(pr.t).toFixed(5)+',pipe '+Math.abs(pr.d-r).toExponential(1)+')';});
    let info='';if(c.type==='spcurve'){const [p,q]=G.curveRange(c.c2),A=G.curvePoint(c.c2,p),Z=G.curvePoint(c.c2,q);info='2D '+A[0].toFixed(5)+','+A[1].toFixed(4)+' -> '+Z[0].toFixed(5)+','+Z[1].toFixed(4)+' surf '+c.surface.type+c.surface.node;}
    else if(c.type==='intersection')info='inter '+c.surfaces.map(q=>q.type+q.node).join(' x ')+' chart '+c.chart.length;
    else info=c.type;
    console.log('  edge',e.id,'sense',co.sense,'same',e.sameSense,info,'v',vs.join(' '),'fins',(e.pcurves||[]).map(pc=>pc.face+(pc.sameSense?'+':'-')).join(','));}}
// spine chart
let c=B.spine;if(c.type==='trimmed')c=c.basis;console.log('spine chart points',c.chart.length,'start',c.start&&c.start.type,'end',c.end&&c.end.type);
let cl=0;for(let i=1;i<c.chart.length;i++)cl+=G.dist(c.chart[i],c.chart[i-1]);console.log('chart polyline length',cl);
