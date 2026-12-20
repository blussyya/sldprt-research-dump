const H='c292e7e289e8c8b2f886c79c1e71da02ec1b996ea380d9ed94e8e57173fd052f';
const w64=x=>{assert(Number.isFinite(x));const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');};
let WRAW=null;
const alias=(n,k)=>{const v=WRAW.get(n.index+':'+n.name+'.'+k);assert(v);return v;};
const describe=(n,k)=>!n||!Object.hasOwn(n.values,k)?{state:'omitted'}:
  n.values[k]===null?{state:'null',xt:alias(n,k)}:
  !Number.isFinite(n.values[k])?{state:'nonfinite'}:{state:n.values[k]===0?'zero':n.values[k]>0?'positive':'negative',le:w64(n.values[k]),xt:alias(n,k)};
let total=0;
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORI,name));if(hash(raw)!==H)continue;
 if(total++)continue;
 const q=proof.get(H);assert(q&&q.sel.selected===0);
 const M=graph(raw,q),A=M.sourceParsed.nodes,N=new Map(A.map(n=>[n.index,n]));
 const archive=L.archive(raw),name0=archive.names.find(x=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(x));assert(name0);
 const codec={inflateRaw:require('node:zlib').inflateRawSync,inflate:require('node:zlib').inflateSync};
 const chain=P.sections(archive.read(name0),0,codec).out;
 const sec=chain.find(q=>q.kind==='partition');assert(sec);
 const loc0=archive.names.find(n=>/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n));
 const local=loc0?archive.read(loc0):null;
 const material=[sec.body];
 if(local){
    const marker=Buffer.from(P.GUID);
    for(let p=local.indexOf(marker);p>=4;p=local.indexOf(marker,p+1)){
      const z=p+local.readUInt32LE(p-4);if(z>local.length)continue;
      const c=P.sections(local.subarray(0,z),p-4,codec);
      if(!c.error&&c.out.length===1&&['partition','plain'].includes(c.out[0].kind))material.push(c.out[0].body);
    }
 }
 let offset=0,number=0;
 WRAW=new Map();
 for(const bytes of material){
    const src=Buffer.from(bytes),parsed=X.parse(src,true);if(parsed.error)continue;
    assert(parsed.terminated&&parsed.total===parsed.consumed);
    const direct=new Map(parsed.nodes.map(u=>[u.index,u]));
    for(const s of parsed.spans.filter(z=>/^(?:VERTEX|EDGE|FACE)\.tolerance$|^BODY\.res_linear$/.test(z.label))){
      const n=direct.get(s.node),m=N.get(s.node+offset);assert(n.name===m.name&&(m.values.section_node_id??m.values.node_id)===n.values.node_id);
      if(m.values.merge_section!==undefined)assert(m.values.merge_section===number);
      const key=s.label.split('.').at(-1);assert(n.values[key]===s.value&&m.values[key]===s.value&&s.end-s.start===8);
      const payload=src.subarray(s.start,s.end);
      const d=parsed.header.littleEndian?payload.readDoubleLE():payload.readDoubleBE();
      assert(s.value===null?d===-3.14158e13:d===s.value);
      WRAW.set(s.node+offset+':'+s.label,{word:payload.toString('hex'),section:number,at:s.start,byteOrder:parsed.header.littleEndian?'le':'be'});
    }
    offset+=parsed.nodes.reduce((m,n)=>Math.max(m,n.index),0);number++;
 }
 assert(WRAW.size>0);
 const a=A.filter(a=>a.name==='FACE'&&a.values.node_id===3548);assert.equal(a.length,1);
 const owner=a[0],S=N.get(owner.values.surface);
 assert(S.name==='PLANE'&&S.values.node_id===4127);
 let x=owner.values.loop;const loops=[],seen=new Set(),E=new Set();
 while(x){
   const l=N.get(x);assert(!seen.has(x)&&l.name==='LOOP'&&l.values.face===owner.index);seen.add(x);
   let y=l.values.fin,start=null,last=null;const rows=[];
   do{
      const f=N.get(y),o=N.get(f?.values.other),ed=N.get(f?.values.edge),c=N.get(ed?.values.curve);
      const z=N.get(N.get(o?.values.loop)?.values.face),shell=N.get(owner.values.shell||owner.values.front_shell),bd=N.get(shell?.values.body);
      assert(!E.has(ed.index)&&f.name==='FIN'&&f.values.loop===x&&o.name==='FIN'&&o.values.other===f.index&&ed.index===o.values.edge&&f.values.sense!==o.values.sense);
      assert(N.get(f.values.forward).values.backward===y&&N.get(f.values.backward).values.forward===y);
      assert(ed.values.owner===bd.index&&z.name==='FACE'&&[z.values.shell,z.values.front_shell].some(k=>N.get(k)?.values.body===bd.index));
      assert(N.get(ed.values.fin).values.sense==='+'&&ed.values.fin===(f.values.sense==='+'?f.index:o.index));
      E.add(ed.index);
      const ids=[o.values.vertex||0,f.values.vertex||0],vs=ids.map(v=>N.get(v)),points=vs.map(v=>N.get(v?.values.point));
      if(rows.length)assert(ids[0]===last);else start=ids[0];last=ids[1];
      const w={edge:ed.values.node_id,fin:f.index,other:o.index,sense:f.values.sense,peer:z.values.node_id,owner:ed.values.owner,type:c?.name??'FIN-only',kind:c?.name??null,
        verts:vs.map(v=>v?.values.node_id??null),points:points.map(p=>p?.values.pvec??null),finCurve:N.get(f.values.curve)?.name??null,
            tolerance:{vertex:vs.map(v=>describe(v,'tolerance')),edge:describe(ed,'tolerance'),
                      face:describe(owner,'tolerance'),oppositeFace:describe(z,'tolerance'),body:describe(bd,'res_linear')}};
      if(c){
        const v=c.values,b=c.name==='TRIMMED_CURVE'?N.get(v.basis_curve):c;
        w.kind=b.name;w.raw=[c.index,b.index];w.curve=b.values.node_id;w.flags=[v.sense,b.values.sense];
        if(c!==b){w.trim=[v.parm_1,v.parm_2];w.trimPoints=[v.point_1,v.point_2];}
        if(b.name==='LINE')w.line={p:b.values.pvec,d:b.values.direction};
        if(b.name==='CIRCLE')w.circle={p:b.values.centre,n:b.values.normal,x:b.values.x_axis,r:b.values.radius};
        if(b.name==='INTERSECTION')w.supports=b.values.surface.map(k=>N.get(k)?.name??null);
        if(b.name==='B_CURVE'){
            const u=N.get(b.values.nurbs).values;
            w.c={periodic:u.periodic,closed:u.closed,degree:u.degree,dim:u.vertex_dim,nc:u.n_vertices,rat:u.rational,
                xyz:N.get(u.bspline_vertices).values.vertices,knots:N.get(u.knots).values.knots,mult:N.get(u.knot_mult).values.mult};
        }
      }
      rows.push(w);
      y=f.values.forward;
   }while(y!==l.values.fin)
   assert(last===start);loops.push({loop:l.index,rows});
   x=l.values.next;
 }
 console.log(JSON.stringify({h:H,config:q.sel.selected,face:owner.values.node_id,body:N.get(N.get(owner.values.shell||owner.values.front_shell).values.body).index,
      surface:S.values.node_id,senses:[owner.values.sense,S.values.sense],plane:{p:S.values.pvec,n:S.values.normal,x:S.values.x_axis},loops}));
}
assert(total);
