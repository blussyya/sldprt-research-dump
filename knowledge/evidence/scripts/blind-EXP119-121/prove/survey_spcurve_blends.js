// List the blends that carry SP_CURVEs (edge curves or fins), with point counts, nesting, faces.
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/';
const S=require(P+'conv-31a5f28/src'),N=require(P+'conv-31a5f28/src/brep/native'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync('/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt')).parsed);
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const spOf=b=>b.spine.type==='trimmed'?b.spine.basis:b.spine,nestedOf=b=>b.surfaces.some(blendish)||(spOf(b).surfaces||[]).some(blendish);
const by=new Map(),seen=new Set();
for(const e of M.edges.values())for(const c of [e.curve,...(e.pcurves||[]).map(p=>p.curve)]){if(!c||seen.has(c))continue;seen.add(c);const k=c.type==='trimmed'?c.basis:c;
  if(k.type==='spcurve'&&k.surface.type==='blend'){const b=k.surface;if(!by.has(b))by.set(b,[]);by.get(b).push(e.id);}}
const rows=[...by].map(([b,es])=>({node:b.node,nested:nestedOf(b),curves:es.length,faces:M.faces.filter(f=>f.surface===b).map(f=>f.id),edges:es}));
console.log(rows.filter(r=>r.nested).map(r=>JSON.stringify(r)).join('\n'));
console.log('non-nested',rows.filter(r=>!r.nested).length,'with >1 curve:',rows.filter(r=>!r.nested&&r.curves>1).map(r=>r.node+':'+r.curves).join(' '));
