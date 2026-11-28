// Side check for c3a/c3c: which raw senses tell the direction of a fin's 2D curve relative to its edge?
// Measured on fins on exactly evaluated surfaces (vertex projections onto the fin's SP_CURVE).
// A fin curve is an SP_CURVE or a TRIMMED_CURVE of one (parm_1 -> parm_2 at point_1 -> point_2).
// usage: node c3d_finsense.js [file]
const fs=require('fs');const {FACE}=require('./lib');const R=require('path').resolve(__dirname,'conv-31a5f28');
const S=require(R+'/src'),Nat=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const file=process.argv[2]||FACE;const parsed=S.readBrep(fs.readFileSync(file)).parsed;const M=Nat.build(parsed);
const node=new Map(parsed.nodes.map(n=>[n.index,n]));const sg=c=>c==='-'?-1:1;
const tally={};const add=(k,ok)=>{tally[k]=tally[k]||[0,0];tally[k][ok?0:1]++;};
let n=0,trimmed=0,p1first=0,p1second=0;
for(const e of parsed.nodes.filter(x=>x.type===16)){const id=e.values.node_id,E=M.edges.get(id);if(!E||!E.v||E.v[0]===E.v[1])continue;
  const P=E.v.map(v=>M.vertices.get(v).p),f=node.get(e.values.fin),o=node.get(f.values.other);
  for(const fin of [f,o]){if(!fin.values.curve||!fin.values.loop)continue;const cn=node.get(fin.values.curve);
    let sp=cn,tr=null;if(cn.name==='TRIMMED_CURVE'){tr=cn;sp=node.get(cn.values.basis_curve);}if(sp.name!=='SP_CURVE')continue;
    const faceN=node.get(node.get(fin.values.loop).values.face);
    const pc=E.pcurves.find(p=>p.face===faceN.values.node_id);if(!pc)continue;let k=pc.curve;if(k.type==='trimmed')k=k.basis;
    const bl=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&bl(s.basis));if(bl(k.surface))continue;
    let a,b;try{a=G.curveProject(k,P[0]);b=G.curveProject(k,P[1]);}catch(x){continue;}if(a.d>1e-5||b.d>1e-5||Math.abs(a.t-b.t)<1e-12)continue;
    const along=b.t>a.t;n++;
    const c=sg(cn.values.sense),fn=sg(fin.values.sense),bs=tr?sg(sp.values.sense):1,po=tr?Math.sign(tr.values.parm_2-tr.values.parm_1):1;
    if(tr){trimmed++;const d1=G.dist(tr.values.point_1,P[0]),d2=G.dist(tr.values.point_1,P[1]);if(d1<d2)p1first++;else p1second++;}
    add('reader: curve*fin',(c*fn>0)===along);add('curve*fin*basis sense',(c*fn*bs>0)===along);add('fin*basis sense',(fn*bs>0)===along);
    add('parm order (trimmed only) * fin',tr?((po*fn>0)===along):true);add('curve*fin*parm order',(c*fn*po>0)===along);
    add('trimmed fins: reader rule',tr?(c*fn>0)===along:true);add('plain SP_CURVE fins: reader rule',!tr?(c*fn>0)===along:true);}}
console.log(file.split('/').pop(),'exact SP_CURVE fins measured',n,'of them trimmed',trimmed,'| trimmed point_1 at the edge first vertex',p1first,'second',p1second);
for(const [k,[y,no]] of Object.entries(tally))console.log('  ',k.padEnd(34),'right',y,'wrong',no);
