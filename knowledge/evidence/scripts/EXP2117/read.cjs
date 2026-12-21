const codec={inflate:require("node:zlib").inflateSync,inflateRaw:require("node:zlib").inflateRawSync};
const result=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),q=proof.get(h);
 if(!q)continue;proof.delete(h);
 const A=L.archive(raw),meta=k=>{const f=A.exact(k);return f?A.read(f).toString('base64'):null;};
 const config=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:meta('CMgr'),header:meta('CMgrHdr2')}})}))[h]);
 assert.deepEqual(config,q.sel);assert(A.code===q.code);
 const names=A.names.filter(n=>{const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);return m&&Number(m[1]??0)===config.selected;});
 assert(names.length===1);
 const stream=A.read(names[0]),p=P.sections(stream,0,codec);assert(!p.error&&p.out[0].kind==='partition');
 const bytes=Buffer.from(p.out[0].body),g=X.parse(bytes,true);assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
 const N=new Map(g.nodes.map(n=>[n.index,n])),sp=new Map(g.spans.map(s=>[s.node+':'+s.label,s])),j0=g.spans.filter(s=>s.label==='node_index');
 assert(j0.length===g.nodes.length);const I=new Map(g.nodes.map((n,i)=>[n.index,j0[i]]));
 function dec(s,a){const n=bytes.readInt16BE(a);if(n>0)return [n-1,a+2];
   const j=bytes.readInt16BE(a+2);assert(n<0&&j>0&&a+4<=s.end);return [j*32767-n-1,a+4];}
 function rawField(n,k,t){const s=sp.get(n.index+':'+n.name+'.'+k),i=I.get(n.index);
  assert(s?.kind===t&&s.start>=n.start&&s.end<=n.end&&bytes.readInt16BE(n.start)===n.type,n.name+'.'+k+':'+s?.kind);
  assert.deepEqual(dec(i,i.start),[n.index,i.end]);return s;}
 function ptrs(n,k){const f=rawField(n,k,'p'),v=[];let i=f.start;
   for(;i<f.end;){const [x,j]=dec(f,i);v.push(x);i=j;}
   assert.deepEqual(v,[n.values[k]].flat());return v;}
 const ptr=(n,k)=>ptrs(n,k)[0],get=(n,k)=>N.get(ptr(n,k));
 function floats(n,k,d,t){const s=rawField(n,k,t),v=[n.values[k]].flat(Infinity);
   assert(s.end-s.start===8*d&&v.length===d&&v.every((v,i)=>Object.is(v,bytes.readDoubleBE(s.start+i*8))));
   return bytes.subarray(s.start,s.end).toString('hex');}
 const header=g.nodes.filter(n=>n.name==='WORLD'),body=L.bodies(g),m=new Set(body.filter(n=>n.member===1).map(n=>n.ptr));
 assert(header.length===1);
 const faces=g.nodes.filter(n=>n.name==='FACE');
 const matches=[];
 for(const curve of g.nodes.filter(n=>n.name==='INTERSECTION')){
   const a=ptrs(curve,'surface').map(i=>N.get(i));
   if(!a.some(n=>n?.name==='PLANE')||!a.some(n=>n?.name==='SWEPT_SURF'))continue;
   const [plane]=a.filter(n=>n.name==='PLANE'),[sweep]=a.filter(n=>n.name==='SWEPT_SURF'),profile=get(sweep,'section');
   const direct=g.nodes.filter(n=>n.name==='EDGE'&&ptr(n,'curve')===curve.index);
   assert(!direct.length);
   const tw=g.nodes.filter(n=>n.name==='TRIMMED_CURVE'&&ptr(n,'basis_curve')===curve.index);
   assert(tw.length===1);
   const [wrap]=tw,attached=g.nodes.filter(n=>n.name==='EDGE'&&ptr(n,'curve')===wrap.index);
   assert(attached.length<=1);
   const backwards={wrapper:[ptr(wrap,'owner'),get(wrap,'owner')?.name??null],
        basis:[ptr(curve,'owner'),get(curve,'owner')?.name??null],
        finReferences:g.nodes.filter(n=>n.name==='FIN'&&ptr(n,'curve')===wrap.index).map(n=>[n.index,ptr(n,'edge')])};
   const wrapped=g.nodes.filter(n=>n.name==='TRIMMED_CURVE'&&ptr(n,'basis_curve')===curve.index).map(n=>[n.index,ptr(n,'owner')]);
   const entry={curve:curve.index,stored:curve.values.node_id,backwards,plane:plane.index,sweep:sweep.index,
      profile:profile?.name??null,profileId:profile?.index??null,attached:attached.map(n=>n.index),wrapped,
      evidence:{chart:ptr(curve,'chart'),companion:sp.has(curve.index+':INTERSECTION.intersection_data')?ptr(curve,'intersection_data'):null,limits:['start','end'].map(k=>get(curve,k)?.values.type??null)}};
   const p0=attached[0]?get(attached[0],'fin'):null,p1=p0&&get(p0,'other');
   if(p1){
     const E=attached[0],B=get(E,'owner');
     assert(attached.length===1&&ptr(p1,'other')===p0.index&&ptr(p0,'edge')===E.index&&ptr(p1,'edge')===E.index);
     const param=['parm_1','parm_2'].map(k=>rawField(wrap,k,'f'));
     entry.wrap={index:wrap.index,type:wrap.name,
        savedParameterSpans:param.map(q=>[q.start,q.end]),
        savedParameterDigest:hash(Buffer.concat(param.map(q=>bytes.subarray(q.start,q.end)))),
        rawPoints:['point_1','point_2'].map(k=>floats(wrap,k,3,'v')),
        rawParameters:['parm_1','parm_2'].map(k=>floats(wrap,k,1,'f')),
        sense:wrap.values.sense,basisSense:curve.values.sense};
     entry.body=B.index;entry.knownMember=m.has(B.index);
     entry.fins=[p1,p0].map(f=>{
       const l=get(f,'loop'),F=l&&get(l,'face'),support=F&&get(F,'surface'),v=get(f,'vertex'),z=v&&get(v,'point');
       if(F){
         assert(F.name==='FACE'&&l?.name==='LOOP'&&[get(F,'shell'),get(F,'front_shell')].every(q=>
          q?.name==='SHELL'&&(ptr(q,'body')===B.index||ptr(get(q,'region'),'body')===B.index)));
         let j=get(l,'fin');const seen=new Set();
         while(j&&!seen.has(j.index)){seen.add(j.index);const t=get(j,'forward');assert(ptr(j,'loop')===l.index&&ptr(t,'backward')===j.index&&
            ptr(j,'vertex')===ptr(get(t,'other'),'vertex'));j=t;}
         assert(seen.has(f.index)&&j.index===ptr(l,'fin'));
       }
       if(z)assert(z.name==='POINT'&&v.name==='VERTEX'&&ptr(z,'owner')===v.index&&ptr(v,'owner')===B.index);
       return {fin:f.index,face:F?.index??null,loop:l?.index??null,surface:support?.index??null,
           aux:get(f,'curve')?.name??null,vertex:v?.index??null,point:z?.index??null,xyz:z?floats(z,'pvec',3,'v'):null};
     });
   }
   if(profile?.name==='LINE')entry.rawProfile={C:floats(profile,'pvec',3,'v'),D:floats(profile,'direction',3,'v')};
   if(profile?.name==='B_CURVE'){
     const b=get(profile,'nurbs'),c=get(b,'bspline_vertices'),k=get(b,'knots'),m=get(b,'knot_mult');
     entry.rawProfile={degree:b.values.degree,dim:b.values.vertex_dim,count:b.values.n_vertices,kCount:b.values.n_knots,
       periodic:b.values.periodic,closed:b.values.closed,rational:b.values.rational,
       controls:floats(c,'vertices',c.values.vertices.length,'f'),knots:floats(k,'knots',k.values.knots.length,'f'),mult:m.values.mult};
   }
   entry.rawLimits=['start','end'].map(k=>{const L0=get(curve,k);return L0?.name==='LIMIT'?{
        type:L0.values.type,id:L0.index,xyz:floats(L0,'hvec',3,'h')}:null;});
   if(profile?.name==='CIRCLE')entry.rawProfile={C:floats(profile,'centre',3,'v'),n:floats(profile,'normal',3,'v'),
       X:floats(profile,'x_axis',3,'v'),r:floats(profile,'radius',1,'f')};
   entry.rawSupport={p:floats(plane,'pvec',3,'v'),n:floats(plane,'normal',3,'v'),axis:floats(sweep,'sweep',3,'v')};
   matches.push(entry);
 }
 result.push({h,code:A.code,config:config.selected,primaryBodies:body.length,primaryFaces:faces.length,
    stream:hash(stream),expanded:hash(bytes),priorCount:q.priorCount,matches});
}
assert(proof.size===0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h))));
