{
const src=JSON.parse(fs.readFileSync(process.env.SPIN)), accepted=src.filter(x=>x.status==='strict unchanged FIN carrier mismatch');
const choice=new Set(accepted.map(x=>x.h));
assert(accepted.length===17&&choice.size===1);
const input=accepted[0];
const h0=input.h;
const out=[];
const codec={inflateRaw:require('node:zlib').inflateRawSync,inflate:require('node:zlib').inflateSync};
for(const file of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,file)),h=hash(raw),q=proof.get(h);
 if(!q||h!==h0)continue;proof.delete(h);
 assert(q.code===17000&&q.sel.selected===0);
 const M=graph(raw,q),P0=M.sourceParsed,N=new Map(P0.nodes.map(n=>[n.index,n]));
 const archive=L.archive(raw);
 const partition=archive.exact('Config-0-Partition')??archive.exact('Partition');
 assert(partition);
 const sections=P.sections(archive.read(partition),0,codec).out;
 const xs=sections.find(x=>x.kind==='partition');assert(xs);
 const material=[xs.body];
 const loc=archive.names.find(n=>/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n));
 if(loc){
    const l=archive.read(loc),marker=Buffer.from(P.GUID);
    for(let j=l.indexOf(marker);j>=4;j=l.indexOf(marker,j+1)){
       const end=j+l.readUInt32LE(j-4);if(end>l.length)continue;
       const c=P.sections(l.subarray(0,end),j-4,codec);
       if(!c.error&&c.out.length===1&&['partition','plain'].includes(c.out[0].kind))material.push(c.out[0].body);
    }
 }
 const I=new Map(), spans=new Map();
 let delta=0,section=0;
 for(const bytes of material){
    const body=Buffer.from(bytes),rawXT=X.parse(body,true);if(rawXT.error)continue;
    assert(rawXT.terminated&&rawXT.total===rawXT.consumed);
    for(const n of rawXT.nodes)I.set(n.index+delta,n);
    for(const s of rawXT.spans.filter(x=>/^(EDGE|FACE|VERTEX)\.tolerance$|^BODY\.res_(linear|size)$|^SP_CURVE\.tolerance_to_original$/.test(x.label)))
      spans.set((s.node+delta)+':'+s.label,{s,body,le:rawXT.header.littleEndian,section});
    delta+=rawXT.nodes.reduce((m,n)=>Math.max(m,n.index),0);section++;
 }
 function rawWord(n,key){
    if(n===undefined)return {state:'no record'};
    if(!Object.hasOwn(n.values,key))return {state:'no field'};
    const a=I.get(n.index),{s,body,le,section}=spans.get(n.index+':'+n.name+'.'+key);
    assert(a?.name===n.name&&a.values.node_id===(n.values.section_node_id??n.values.node_id));
    assert(n.values.merge_section==null||n.values.merge_section===section);
    assert(s?.end-s?.start===8&&s.value===n.values[key]);
    const b=body.subarray(s.start,s.end);
    const f=le?b.readDoubleLE():b.readDoubleBE();
    assert(s.value===null?f===-3.14158e13:Object.is(f,s.value));
    const shiftMatches=[-4,-2,2,4].filter(t=>s.start+t>=0&&s.end+t<=body.length&&
        body.subarray(s.start+t,s.end+t).equals(b));
    return {shiftMatches,state:s.value===null?'null sentinel':!Number.isFinite(f)?'nonfinite':f===0?'zero':f>0?'positive':'negative',
            section,byteOrder:le?'le':'be',offset:s.start,word:b.toString('hex')};
 }
 for(const p of accepted){
    assert(p.config===q.sel.selected&&p.code===q.code&&p.h===h);
    const e=N.get(p.rawEdge), f=N.get(p.face), g=N.get(p.otherFace), a=N.get(p.rawFin),b=N.get(p.otherFin),body0=N.get(e.values.owner);
    const A=N.get(f.values.surface),B=N.get(g.values.surface);
    const own=x=>N.get(x.values.shell)?.values.body||N.get(x.values.front_shell)?.values.body;
    assert(e?.name==='EDGE'&&f?.name==='FACE'&&g?.name==='FACE'&&A?.name==='SPUN_SURF'&&B?.name==='PLANE'&&body0?.name==='BODY'&&
       own(f)===body0.index&&own(g)===body0.index&&body0.index===p.rawBody&&a.name==='FIN'&&b.name==='FIN'&&
       a.values.other===b.index&&b.values.other===a.index&&a.values.sense!==b.values.sense&&
       e.values.fin===(a.values.sense==='+'?a.index:b.index)&&a.values.edge===e.index&&b.values.edge===e.index&&
       N.get(a.values.loop)?.values.face===f.index&&N.get(b.values.loop)?.values.face===g.index&&
       a.values.vertex===0&&b.values.vertex===0&&!e.values.curve);
    const fins=[a,b].map((x,i)=>{
       const t=N.get(x.values.curve),s=N.get(t?.values.basis_curve);
       assert(t.name==='TRIMMED_CURVE'&&s?.name==='SP_CURVE'&&s.values.surface===[A.index,B.index][i]);
       return {index:x.index,sense:x.values.sense,trimSense:t.values.sense,spSense:s.values.sense,sp:s.index,vertexPointer:x.values.vertex,
            toleranceToOriginal:rawWord(s,'tolerance_to_original')};
    });
    out.push({h,config:q.sel.selected,code:q.code,rawEdge:e.index,rawBody:body0.index,rawFacesInSpunPlaneOrder:[f.index,g.index],
      finOrder:fins,positiveFinIsSpun:a.values.sense==='+',edgeTolerance:rawWord(e,'tolerance'),
      faceToleranceInSpunPlaneOrder:[rawWord(f,'tolerance'),rawWord(g,'tolerance')],
      vertexTolerance:[rawWord(undefined,'tolerance'),rawWord(undefined,'tolerance')],bodyResLinear:rawWord(body0,'res_linear'),
      bodyResSize:rawWord(body0,'res_size'), flags:{bodyType:body0.values.body_type,bodyState:body0.values.state,nominalGeometryState:body0.values.nom_geom_state,
         faceSense:[f.values.sense,g.values.sense],surfaceSense:[A.values.sense,B.values.sense],hasPrimaryEdgeCurve:false,
         spinProfilePoleStartPresent:A.values.start_param!==null,spinProfilePoleEndPresent:A.values.end_param!==null},
      seamProofFace:p.face});
 }
}
assert(out.length===17);
console.log(JSON.stringify(out.sort((a,b)=>a.rawEdge-b.rawEdge)));
}
