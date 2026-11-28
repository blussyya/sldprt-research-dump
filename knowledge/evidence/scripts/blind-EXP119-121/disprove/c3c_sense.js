// Claims 3 and 5, cross-checks needing no fit.
// (A) The reader's fin sense on SP_CURVE fins of exactly evaluated surfaces: does the 2D curve run from
//     the edge's first vertex to its second when pc.sameSense? (control for the sense convention that the
//     section rows of c3a rely on)
// (B) For blend fins, the same by face-loop continuity in 2D: consecutive fins of one blend face meet at a
//     vertex, so the end of one 2D curve must be the start of the next. Which reading of the senses makes
//     the loop close in (u, v): the reader's, or the reverse?
// usage: node c3c_sense.js [file]
const {load,FACE}=require('./lib');const {M,G}=load(process.argv[2]||FACE,'conv-31a5f28');
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
let ok=0,bad=0,amb=0;const badList=[];
for(const e of M.edges.values()){if(!e.v||e.v[0]===e.v[1])continue;const P=e.v.map(v=>M.vertices.get(v).p);
  for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type!=='spcurve'||blendish(k.surface))continue;
    let a,b;try{a=G.curveProject(k,P[0]);b=G.curveProject(k,P[1]);}catch(x){continue;}
    if(a.d>1e-5||b.d>1e-5||Math.abs(a.t-b.t)<1e-12){amb++;continue;}
    if((b.t>a.t)===pc.sameSense)ok++;else{bad++;if(badList.length<10)badList.push(e.id+'/'+pc.face+'('+k.surface.type+')');}}}
console.log('(A) exact SP_CURVE fins: sense agrees',ok,'disagrees',bad,'unclear',amb,bad?'e.g. '+badList.join(' '):'');
// (B) blend faces: per face, the 2D point of each fin at its edge's ends is unknown (2D curves run past
// their vertices), so use only section fins (v from 0 to 1) and contact fins (v constant 0 or 1):
// walking the loop, a section fin must start at the v of the contact fin before it.
const rows=[];
for(const f of M.faces){if(f.surface.type!=='blend')continue;
  for(const l of f.loops){const co=l.coedges,n=co.length;
    const info=co.map(c=>{const e=M.edges.get(c.edge),pc=(e.pcurves||[]).find(p=>p.face===f.id);if(!pc)return null;let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type!=='spcurve')return null;
      const [a,z]=G.curveRange(k.c2),A=G.curvePoint(k.c2,a),Z=G.curvePoint(k.c2,z);let vs=[];for(let i=0;i<=32;i++)vs.push(G.curvePoint(k.c2,a+(z-a)*i/32)[1]);
      const vmin=Math.min(...vs),vmax=Math.max(...vs);
      const kind=vmax-vmin<1e-3&&Math.min(vmin,1-vmax)<1e-2?'contact':(vmin<0.01&&vmax>0.99&&Math.abs(Math.abs(A[1]-Z[1])-1)<0.02?'section':'other');
      // fin direction in the loop = coedge sense (along the edge or not) x fin curve along the edge
      return {e:e.id,kind,vC:(vmin+vmax)/2,vStart:A[1],vEnd:Z[1],alongLoop:c.sense===pc.sameSense};});
    for(let i=0;i<n;i++){const s=info[i],p=info[(i+n-1)%n],q=info[(i+1)%n];if(!s||s.kind!=='section')continue;
      // the section's loop-start v under the reader's senses
      const startV=s.alongLoop?s.vStart:s.vEnd,endV=s.alongLoop?s.vEnd:s.vStart;
      for(const [nb,where,want] of [[p,'prev',startV],[q,'next',endV]]){if(!nb||nb.kind!=='contact')continue;
        const agree=Math.abs(nb.vC-want)<0.02;rows.push({f:f.id,b:f.surface.node,sec:s.e,nb:nb.e,where,agree});}}}}
const by={};for(const r of rows){const k='blend '+r.b+' face '+r.f;(by[k]=by[k]||[]).push((r.agree?'agree':'REVERSED')+'('+r.sec+'~'+r.nb+')');}
console.log('(B) section fin next to a contact fin on the same blend face: does the reader\'s sense put the shared vertex at the contact\'s v?');
for(const [k,l] of Object.entries(by))console.log('  ',k,l.join(' '));
const nA=rows.filter(r=>r.agree).length;console.log('   agree',nA,'reversed',rows.length-nA);
