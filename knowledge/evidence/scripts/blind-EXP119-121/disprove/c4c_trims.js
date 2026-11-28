// Claim 4, no fitting: Parasolid's own (u, v) at both ends of each blend fin of the named edges, from the
// fin's TRIMMED_CURVE (parm_1, parm_2 on the SP_CURVE), and the fins' surfaces.
// usage: node c4c_trims.js edgeId,... [file]
const fs=require('fs');const {FACE}=require('./lib');const R=require('path').resolve(__dirname,'conv-31a5f28');
const S=require(R+'/src'),Nat=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const ids=(process.argv[2]||'1192,1206,1232,11862,1171,11067,11272').split(',').map(Number);
const parsed=S.readBrep(fs.readFileSync(process.argv[3]||FACE)).parsed,M=Nat.build(parsed),node=new Map(parsed.nodes.map(n=>[n.index,n]));
for(const e of parsed.nodes.filter(n=>n.type===16&&ids.includes(n.values.node_id))){const E=M.edges.get(e.values.node_id);
  const f=node.get(e.values.fin),o=node.get(f.values.other);const out=[];
  for(const fin of [f,o]){const cn=node.get(fin.values.curve);if(!cn)continue;const sp=cn.name==='TRIMMED_CURVE'?node.get(cn.values.basis_curve):cn;
    const face=node.get(node.get(fin.values.loop).values.face).values.node_id,sn=node.get(sp.values.surface);
    const pc=E.pcurves.find(p=>p.face===face);let k=pc.curve;if(k.type==='trimmed')k=k.basis;
    let txt='face '+face+' '+cn.name+'('+sp.name+' on '+(sn?sn.name+' '+sn.values.node_id:'?')+')';
    if(cn.name==='TRIMMED_CURVE'&&k.type==='spcurve'){const a=G.curvePoint(k.c2,cn.values.parm_1),b=G.curvePoint(k.c2,cn.values.parm_2);
      txt+=' (u,v) '+a[0].toFixed(6)+','+a[1].toFixed(5)+' -> '+b[0].toFixed(6)+','+b[1].toFixed(5)+' du '+(b[0]-a[0]).toExponential(2);}
    out.push(txt);}
  console.log('edge',E.id,'tol',E.tolerance,'| '+out.join(' | '));}
