from pathlib import Path
import sys
s = Path(sys.argv[1]).read_text()
head = """const verified=JSON.parse(fs.readFileSync(process.env.E1723));
const wanted=new Map(verified.flatMap(f=>f.rows.flatMap(r=>r.sameFileSelectedMatches.map(m=>[f.h+':'+m.selectedEdge,{m,configuration:f.selectedConfig,key:r.key}]))));
assert.equal(wanted.size,35);
const measure=[];
"""
hook = """     const target=wanted.get(h+':'+e.index);
     if(target){
       const {m,configuration,key}=target;
       assert.equal(configuration,q.sel.selected);
       assert.deepEqual(m,{kind,originDigest,rawCurve:n.index,selectedCurve:ni,selectedEdge:e.index,selectedBody:body.index,member:member.member,digest:p});
       assert.equal(member.member,1);
       const original=new Map(g.nodes.map(y=>[y.index,y]));
       const fields=new Map(g.spans.filter(s=>s.node!=null).map(s=>[s.node+':'+s.label,s]));
       function field(node,k){
         if(!node)return null;
         const s=fields.get(node.index+':'+node.name+'.'+k);
         if(!s)return null;
         const raw=bytes.subarray(s.start,s.end);
         function flatten(x){return Array.isArray(x)?x.flatMap(flatten):[x];}
         const v=flatten(node.values[k]);
         assert(v.length*8===raw.length&&v.every((w,i)=>Object.is(w===null?-3.14158e13:w,raw.readDoubleBE(i*8))));
         return raw.toString('hex');
       }
       const read=(node,ks)=>Object.fromEntries(ks.map(k=>[k,field(node,k)]));
       const support=n.values.surface.map(i=>original.get(i));
       assert(support.filter(x=>x.name==='CONE').length===1);
       const [cone]=support.filter(x=>x.name==='CONE'),[peer]=support.filter(x=>x!==cone);
       const vertices=[a,b].map(f=>original.get(f.values.vertex?f.values.vertex-offset:0));
       const points=vertices.map(v=>v?original.get(v.values.point):null);
       assert(points.every(p=>!p||p.name==='POINT'));
       const rawBody=original.get(body.index-offset),rawEdge=original.get(e.index-offset);
       assert(rawBody?.name==='BODY'&&rawEdge?.name==='EDGE');
       measure.push({key,member:member.member,edge:e.index,body:body.index,frame:originDigest,
         cone:read(cone,['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']),
         peer:{name:peer.name,...read(peer,peer.name==='PLANE'?['pvec','normal','x_axis']:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'])},
         limit:[n.values.start,n.values.end].map(i=>field(original.get(i),'hvec')),
         vertices:points.map(x=>field(x,'pvec')),
         slots:{bodyResolution:field(rawBody,'res_linear'),bodySize:field(rawBody,'res_size'),
           edgeTolerance:field(rawEdge,'tolerance'),faceTolerance:faces.map(x=>field(original.get(x.index-offset),'tolerance')),
           vertexTolerance:vertices.map(x=>field(x,'tolerance'))}});
       wanted.delete(h+':'+e.index);
     }
"""
at="     candidates.push({kind,originDigest"
assert s.count(at)==1
print(head+s.replace(at,hook+at).split("console.log(JSON.stringify(report.sort")[0] +
      "assert(!wanted.size); console.log(JSON.stringify(measure));")
