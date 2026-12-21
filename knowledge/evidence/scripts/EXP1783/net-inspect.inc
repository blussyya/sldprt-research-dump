function testBlend(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),sp=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const hit=g.nodes.filter(n=>n.type===56);
 if(!hit.length)return null;
 const find=(n,k)=>sp.get(n.index+':'+n.name+'.'+k);
 function raw(a){
  if(a<0||a+2>xt.length)return null;
  const lo=xt.readInt16BE(a);if(lo===0)return null;
  if(lo>0)return [lo-1,2];
  if(a+4>xt.length)return null;
  const hi=xt.readInt16BE(a+2);return hi>0?[hi*32767-lo-1,4]:null;
 }
 function p(n,k,m=1){
  const s=find(n,k);assert(n&&s?.kind==='p'&&n.start<=s.start&&s.end<=n.end);
  let a=s.start;const rr=[];
  for(let i=0;i<m;i++){const [v,w]=raw(a);rr.push([a,a+w,v]);a+=w;}
  assert(a===s.end);
  assert.deepEqual(rr.map(x=>x[2]),m===1?[n.values[k]]:n.values[k]);
  return rr;
 }
 function x(n,k){return p(n,k)[0];}
 const plus=(o,s)=>o[0]===s[0]&&o[1]===s[1]&&o[2]===s[2];
 function index(n,k){
  const s=find(n,k);assert(s.kind==='n'&&s.end-s.start===2&&s.value===n.values[k]);
  assert(xt.readInt16BE(s.start)===s.value);return [s.start,s.end,s.value];
 }
 function f64word(a){
  const z=xt.readBigUInt64BE(a),e=Number((z>>52n)&2047n);
  if(e===2047||z===0xc2bc928f996e0000n)return null;
  const m=z&((1n<<52n)-1n), sign=(z>>63n)?-1n:1n;
  return sign*(e===0?m:((1n<<52n)|m)<<BigInt(e-1));
 }
 function v3(n,k){
  const s=find(n,k);assert(s.kind==='v'&&s.end-s.start===24);
  return [0,8,16].map(d=>f64word(s.start+d));
 }
 const kinds=new Set([50,51,52,53,54,56,59,60,67,68,124]);
 const bounds=g.nodes.filter(n=>n.type===59),aux=g.nodes.filter(n=>n.type===141),rows=[];
 const user=new Map(),checks={spineOrder:{},blendSide:{},uvAxial:{},extraAux:{},shifted:{},sameBoundary:{},counts:{}};
 function sifter(rs,a,b){
  assert(rs.length===1&&rs[0]===a);
  return b<=0||b!==a;
 }
 function controls(group,subjects){
   for(const h of [-4,-2,2,4]){
     bump(checks.shifted,group+'Trials');
     if(subjects.every(([n,r])=>{
       const a=r[0]+h;if(a<n.start||a+r[1]-r[0]>n.end)return false;
       const q=raw(a);return q&&q[0]===r[2]&&q[1]===r[1]-r[0];
     }))bump(checks.shifted,group+'Matches');
   }
 }
 const candidateRings=new Set(),provedBounds=new Map(),usedAux=new Set(),spineProof=[],delta=[];
 function slotMark(r,k){delta.push([r[0],r[1],k]);}
 for(const n of hit){
  const s=p(n,'surface',2), parent=x(n,'owner'), f=by.get(parent[2]);
  assert(f?.type===14&&x(f,'surface')[2]===n.index&&s.every(r=>kinds.has(by.get(r[2])?.type))&&s[0][2]!==s[1][2]);
  const bnd=p(n,'boundary',2),ends=[x(n,'start'),x(n,'end')],sx=x(n,'spine'),spine=by.get(sx[2]);
  assert(bnd.every(r=>r[2]===0&&r[1]-r[0]===2)&&ends.every(r=>r[2]===0&&r[1]-r[0]===2));
  assert(spine?.type===38);
  const ss=p(spine,'surface',2);
  const same=ss.map(q=>q[2]).join(',')===s.map(q=>q[2]).join(',');
  const swapped=ss.map(q=>q[2]).join(',')===s.map(q=>q[2]).reverse().join(',');
  bump(checks.spineOrder,same?'same':swapped?'swapped':'other');
  const sr=x(spine,'geometric_owner'),sm=by.get(sr[2]);
  assert(sm?.type===141&&x(sm,'owner')[2]===n.index&&x(sm,'shared_geometry')[2]===spine.index);
  assert(['next','previous'].every(k=>x(sm,k)[2]===sm.index)&&aux.filter(m=>m.values.shared_geometry===spine.index).length===1);
  spineProof.push([n.index,spine.index,sx,ss,sr,sm.index,same,swapped]);
  controls('spine',[[n,sx],[spine,sr],[sm,x(sm,'owner')],[sm,x(sm,'shared_geometry')]]);
  slotMark(s[0],'blendEdge.supportSlot0');slotMark(s[1],'blendEdge.supportSlot1');slotMark(sx,'blendEdge.spineCurvePointer');
  for(let j=0;j<2;j++)slotMark(bnd[j],'blendEdge.boundarySlot'+j+'.literalNull');
  for(let j=0;j<2;j++)slotMark(ends[j],'blendEdge.'+['start','end'][j]+'.literalNull');
  candidateRings.add(n.index);for(const r of s)candidateRings.add(r[2]);
  const sides=bounds.filter(q=>q.values.blend===n.index);
  assert(sides.length===2);
  assert.deepEqual(sides.map(b=>b.values.boundary).sort(),[0,1]);
  for(const b of sides){
   const k=index(b,'boundary'),bl=x(b,'blend');
   assert(k[2]===0||k[2]===1);const r=x(b,'geometric_owner'),a=by.get(r[2]);
   assert(a?.type===141&&x(a,'shared_geometry')[2]===b.index&&['next','previous'].every(v=>x(a,v)[2]===a.index));
   assert(aux.filter(m=>m.values.shared_geometry===b.index).length===1);
   const z=by.get(x(a,'owner')[2]);assert(z?.type===38);
   const surfaces=p(z,'surface',2), other=surfaces[1];
   assert(surfaces[0][2]===b.index&&other[2]===s[1-k[2]][2]&&other[2]!==s[k[2]][2]);
   const an=by.get(other[2]);assert(an?.type===51||an?.type===52);
   const chart=by.get(x(z,'chart')[2]),data=by.get(x(z,'intersection_data')[2]);
   assert(chart?.type===40&&data?.name==='INTERSECTION_DATA'&&data.values.uv_type===3);
   const hs=find(chart,'hvec'),vv=find(data,'values');
   const count=chart.values.chart_count;assert(hs.end-hs.start===24*count&&vv.end-vv.start===16*count);
   const orig=v3(an,'pvec'),axis=v3(an,'axis');assert([...orig,...axis].every(x=>x!==null));
   const unit=1n<<1074n,xyz=[];
   for(let j=0;j<count;j++){
    const c=[0,8,16].map(d=>f64word(hs.start+24*j+d));assert(c.every(x=>x!==null));
    const dp=c.reduce((v,u,i)=>v+(u-orig[i])*axis[i],0n);
    const matched=[];
    for(let i=0;i<2;i++){const d=f64word(vv.start+16*j+8*i);if(d!==null&&dp===d*unit)matched.push(i);}
    bump(checks.uvAxial,(an.type===51?'cylinder':'cone')+'.'+(matched.length===1?matched[0]:matched.length?'tie':'none'));
    xyz.push(matched);
   }
   bump(checks.blendSide,an.name+'.oppositeLiteralIndex');
   controls('bound',[[b,bl],[b,r],[a,x(a,'shared_geometry')],[a,x(a,'owner')],[z,surfaces[0]],[z,other]]);
   slotMark(k,'blendBound.literalBoundaryIndex');slotMark(bl,'blendBound.blendedEdgePointer');
   provedBounds.set(b.index,{bound:b.index,n:n.index,rawBoundary:k,blend:bl,anchor:r,related:a.index,
     intersection:z.index,order:surfaces,auxiliary:[b,a,z],axisUnit:axis.reduce((v,x)=>v+x*x,0n)===unit*unit,
     samples:count,axialColumnMatches:xyz,uv:[vv.start,vv.end]});
  }
 }
 for(const id of candidateRings){
   const root=by.get(id), ro=x(root,'geometric_owner'), a=by.get(ro[2]);
   const expected=aux.filter(m=>m.values.shared_geometry===id),ring=[],seen=new Set(),compound=[[root,ro]];
   assert(a?.type===141&&expected.length);
   let at=a.index,previous=x(a,'previous')[2];
   const last=previous;
   while(!seen.has(at)){
    const m=by.get(at);assert(m?.type===141);
    const fields=['owner','shared_geometry','next','previous'].map(f=>x(m,f)),[o,g,n,pv]=fields;
    assert(g[2]===id&&pv[2]===previous&&n[2]>0);
    const parent=by.get(o[2]);assert(parent);
    let field,match;
    if(parent.type===38||parent.type===56){
      const refs=p(parent,'surface',2), idx=refs.map(x=>x[2]).indexOf(id);
      assert(idx>=0&&refs[1-idx][2]!==id);field=parent.name+'.surface'+idx;match=refs[idx];
    }else if(parent.type===59){
      assert(provedBounds.has(parent.index));match=x(parent,'blend');
      assert(match[2]===id);field='BLEND_BOUND.blend';
    }else throw Error('unassigned support parent '+parent.name);
    compound.push(...fields.map(r=>[m,r]),[parent,match]);ring.push([m.index,parent.index,field,fields,match]);
    assert(!usedAux.has(m.index));usedAux.add(m.index);seen.add(at);previous=at;at=n[2];
   }
   assert(at===a.index&&previous===last&&seen.size===expected.length&&expected.every(m=>seen.has(m.index)));
   controls('ring',compound);rows.push([id,root.name,ro,ring]);
 }
 assert(hit.length>0&&provedBounds.size===2*hit.length);
 const side=[...provedBounds.values()].map(({auxiliary,...v})=>v);
 return {counts:{blends:hit.length,bindings:side.length,rings:rows.length,auxiliary:usedAux.size},checks,side,rows,spineProof,delta:delta.sort((a,b)=>a[0]-b[0])};
}

function inspect(xt,g){
 const kinds=g.nodes.filter(n=>n.type===56||n.type===59);
 if(!kinds.length)return null;
 const counts={hasBlend:1,blends:kinds.filter(n=>n.type===56).length,bounds:kinds.filter(n=>n.type===59).length};
 if(!counts.blends)return {counts};
 try{ const q=testBlend(xt,g);return {counts:{...counts,checked:1},q}; }
 catch(e){if(e.code!=='ERR_ASSERTION'&&!String(e.message).startsWith('unassigned support parent '))throw e;return {counts:{...counts,refused:1}};}
}
