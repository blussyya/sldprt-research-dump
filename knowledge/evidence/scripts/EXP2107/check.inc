function inspect(xt,g,t,proof){
 const N=new Map(g.nodes.map(n=>[n.index,n])), S=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{const s=slot(n,k);assert(s&&s.kind!==null);return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];};
 const val=(n,k)=>{const s=slot(n,k);assert(s&&s.value===n.values[k]);return s.value;};
 const ptr=(n,k)=>{
    const s=slot(n,k);assert(s&&s.kind==='p'&&s.value===n.values[k]);const r=xt.readInt16BE(s.start);
    const v=r>0?r-1:xt.readInt16BE(s.start+2)*32767-r-1;
    assert(r!==0&&v===s.value);return N.get(v);
 };
 const supportRows=[];
 for(const e of g.nodes.filter(x=>x.type===38)){
  const pair=e.values.surface.map(i=>N.get(i));
  if(pair.length!==2||pair.some(q=>!q))continue;
  if(!pair.some(n=>n.type===67)||!pair.some(n=>n.type===50))continue;
  const c=ptr(e,'chart'),a=ptr(e,'intersection_data');
  if(c?.type!==40||a?.name!=='INTERSECTION_DATA'||a.values.uv_type!==4)continue;
  assert(g.nodes.filter(n=>n.type===38&&n.values.chart===c.index).length===1);
  assert(g.nodes.filter(n=>n.type===38&&n.values.intersection_data===a.index).length===1);
  const path=pair.findIndex(q=>q.type===67), sw=pair[path],P=pair[1-path],section=ptr(sw,'section');
  const ownerCoords=raw(sw,'sweep'),scale=raw(sw,'scale');
  const rows=c.values.chart_count; const bits=raw(a,'values'),xyz=raw(c,'hvec');
  if(bits[1]-bits[0]!==rows*32||xyz[1]-xyz[0]!==rows*24)continue;
  const ds=section?.type===134?ptr(section,'nurbs'):null;
  let B=null;
  if(ds?.type===136){
    const names=['degree','n_vertices','vertex_dim','n_knots','periodic','closed','rational'];
    const p=ptr(ds,'bspline_vertices'), k=ptr(ds,'knots'), m=ptr(ds,'knot_mult');
    assert(p?.type===45&&k?.type===128&&m?.type===127);
    B={n:ds.index, ...Object.fromEntries(names.map(k=>[k,val(ds,k)])),
       cs:raw(p,'vertices'),ks:raw(k,'knots'),ms:m.values.mult,sense:section.values.sense};
  }
  const terminal=(k)=>{const q=ptr(e,k);return q?{id:q.index,kind:q.name,p:slot(q,'hvec')?raw(q,'hvec'):null,flag:q.values.type}:null;};
  supportRows.push({edge:e.index,path,sw:sw.index,plane:P.index,section:section?.index,kind:section?.name,
                    line:section?.type===30?{p:raw(section,'pvec'),d:raw(section,'direction')}:null,
                    B,axis:ownerCoords,scale,p:raw(P,'pvec'),n:raw(P,'normal'),uvw:bits,xyz,rows,
                    chart:c.index,companion:a.index,limits:[terminal('start'),terminal('end')]});
 }
 return {supportRows};
}
