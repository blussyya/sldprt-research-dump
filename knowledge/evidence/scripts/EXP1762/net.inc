const nativeSaved=JSON.parse(fs.readFileSync(process.env.EXP1743));
assert(nativeSaved.h===q.h&&nativeSaved.cfg===q.cfg&&nativeSaved.expandedDigest===sha(raw));
const netSpans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
function rawSP(n,f){
 const s=netSpans.get(n.index+':'+n.name+'.'+f);assert(s&&s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
 const a=raw.readInt16BE(s.start), w=a>0?2:4;
 assert(a&&w===s.end-s.start);
 const i=a>0?a-1:raw.readInt16BE(s.start+2)*32767-a-1;
 assert(i===s.value&&i===n.values[f]&&(i!==0||a===1&&w===2));
 return {at:s.start,width:w,target:i,type:by.get(i)?.name??'literalNull'};
}
const report=[];
for(const r of nativeSaved.records)for(const loop of r.loops)for(const row of loop.rows){
 const F=by.get(row.fid),Tgt=by.get(F.values.curve),SP=by.get(Tgt?.values.basis_curve);
 assert(F.name==='FIN'&&Tgt?.name==='TRIMMED_CURVE'&&SP?.name==='SP_CURVE');
 const surface=rawSP(SP,'surface'),curve=rawSP(SP,'b_curve'),original=rawSP(SP,'original');
 assert(surface.target===r.sid&&surface.type==='B_SURFACE'&&curve.type==='B_CURVE'&&original.target===0);
 assert(rawSP(by.get(curve.target),'nurbs').type==='NURBS_CURVE'&&rawSP(by.get(curve.target),'data').type==='CURVE_DATA');
 report.push({fin:F.index,edge:row.eid,trim:Tgt.index,sp:SP.index,surface,curve,original});
}
assert(report.length===4&&new Set(report.map(x=>x.sp)).size===4);
console.log(JSON.stringify({h:q.h,c:q.c,cfg:q.cfg,streamDigest:q.streamDigest,expandedDigest:q.expandedDigest,records:report}));
