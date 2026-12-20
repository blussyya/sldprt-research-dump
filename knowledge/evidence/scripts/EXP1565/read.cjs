const H='c292e7e289e8c8b2f886c79c1e71da02ec1b996ea380d9ed94e8e57173fd052f';
let total=0;
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORI,name));if(hash(raw)!==H)continue;
 if(total++)continue;
 const q=proof.get(H);assert(q&&q.sel.selected===0);
 const M=graph(raw,q),A=M.sourceParsed.nodes,N=new Map(A.map(n=>[n.index,n]));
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
        verts:vs.map(v=>v?.values.node_id??null),points:points.map(p=>p?.values.pvec??null),finCurve:N.get(f.values.curve)?.name??null};
      if(c){
        const v=c.values,b=c.name==='TRIMMED_CURVE'?N.get(v.basis_curve):c;
        w.kind=b.name;w.raw=[c.index,b.index];w.curve=b.values.node_id;w.flags=[v.sense,b.values.sense];
        if(c!==b){w.trim=[v.parm_1,v.parm_2];w.trimPoints=[v.point_1,v.point_2];}
        if(b.name==='LINE')w.line={p:b.values.pvec,d:b.values.direction};
        if(b.name==='CIRCLE')w.circle={p:b.values.centre,n:b.values.normal,x:b.values.x_axis,r:b.values.radius};
        if(b.name==='INTERSECTION'){
           w.supports=b.values.surface.map(k=>N.get(k)?.name??null);
           assert(b.values.surface[0]===S.index&&N.get(b.values.surface[1])?.name==='B_SURFACE');
           const support=N.get(b.values.surface[1]),d=N.get(support.values.nurbs).values;
           const words=x=>Array.isArray(x)?x.map(words):(()=>{const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');})();
           const uv=(m,k)=>[N.get(m).values.mult,words(N.get(k).values.knots)];
           const pp=S.values;
           const lim=x=>{const v=N.get(x).values;return [v.type,words(v.hvec[0])];};
           assert(points.every(p=>p?.name==='POINT'));
           w.packet={edge:ed.values.node_id,curve:b.values.node_id,
             supports:[{type:'PLANE',sense:pp.sense,p:words(pp.pvec),n:words(pp.normal),x:words(pp.x_axis)},
             {type:'B_SURFACE',sense:support.values.sense,controls:words(N.get(d.bspline_vertices).values.vertices),dim:d.vertex_dim,rational:d.rational,
              degrees:[d.u_degree,d.v_degree],grid:[d.n_u_vertices,d.n_v_vertices],countKnots:[uv(d.u_knot_mult,d.u_knots),uv(d.v_knot_mult,d.v_knots)],
              closed:d.u_periodic||d.v_periodic||d.u_closed||d.v_closed,}],
             vertices:points.map(p=>[words(p.values.pvec),null]),start:lim(b.values.start),end:lim(b.values.end),
             edgeSense:b.values.sense==='+',finSense:f.values.sense,loop:l.index,fin:f.index,opposedFin:o.index,
             sourceSpline:support.values.node_id,chart:words(N.get(b.values.chart).values.hvec)};
        }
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
