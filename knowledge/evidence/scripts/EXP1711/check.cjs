const old=JSON.parse(fs.readFileSync(process.env.PRIOR)).filter(x=>[6739,6835].includes(x.body));
assert.equal(old.length,2);
const out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw);
 if(h!==old[0].h)continue;
 const q=proof.get(h);assert(q?.sel?.selected===0&&q.code===15000);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x]));
 const idx=new Map();
 for(const n of p.nodes)for(const x of n.pointers){
     const a={from:n.index,kind:n.name,field:x.field,target:x.target};
     if(!idx.has(x.target))idx.set(x.target,[]);
     idx.get(x.target).push(a);
 }
 function attribute(n){
   const def=N.get(n.values.definition),ident=N.get(def?.values.identifier),str=ident?.values.string;
   const name=Array.isArray(str)?str.join(''):str??null;
   return {index:n.index,owner:n.values.owner,definition:def?.index??null,identifier:name,fieldNodes:
     (n.values.fields??[]).map(i=>{const x=N.get(i);return {index:i,kind:x?.name??null,count:x?.length??null};})};
 }
 const literalEqual=(a,b)=>{
   if(!a||!b||a.name!=='CIRCLE'||b.name!=='CIRCLE')return false;
   return ['centre','normal','x_axis','radius','sense'].every(k=>Array.isArray(a.values[k])?
     a.values[k].length===b.values[k]?.length&&a.values[k].every((x,i)=>Object.is(x,b.values[k][i])):
     Object.is(a.values[k],b.values[k]));
 };
 function representation(x){
   if(!x)return null;
   return {index:x.index,kind:x.name,nodeId:x.values.node_id??null,fields:Object.keys(x.values).sort(),
           pointers:x.pointers.map(y=>[y.field,y.target,N.get(y.target)?.name??null])};
 }
 for(const t of old){
   const B=N.get(t.body);
   assert(B?.name==='BODY'&&B.values.body_type===3&&L.bodies(p).find(x=>x.ptr===B.index)?.member===1);
   const owned=p.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===B.index);
   assert.deepEqual(owned.map(x=>x.index).sort((a,b)=>a-b),t.rows.map(x=>x.edge).sort((a,b)=>a-b));
   const records=[];
   for(const oldRow of t.rows){
    const e=N.get(oldRow.edge),c=N.get(oldRow.circle),f=N.get(e.values.fin),g=N.get(f.values.other);
    assert(e.values.curve===c.index&&c?.name==='CIRCLE'&&c.values.owner===e.index&&
       f.values.edge===e.index&&g.values.edge===e.index&&g.values.other===f.index&&f.values.sense==='+'&&g.values.sense==='-');
    assert(!f.values.curve&&!g.values.curve&&!f.values.vertex&&!g.values.vertex);
    const loops=[f,g].map(x=>N.get(x.values.loop)).filter(Boolean);
    const faces=loops.map(l=>N.get(l.values.face));
    const support=faces.map(a=>N.get(a.values.surface));
    assert.deepEqual(faces.map(a=>a.index),oldRow.faces.map(a=>a.face));
    const relevantSet=new Set([e.index,c.index,f.index,g.index,...loops.map(x=>x.index),...faces.map(x=>x.index)]);
    const surfaceSet=new Set(support.map(x=>x.index));
    const wrapperOrPcurve=x=>x?.name==='TRIMMED_CURVE'||x?.name==='SP_CURVE';
    const typed=p.nodes.filter(wrapperOrPcurve);
    const exactOtherCircle=p.nodes.filter(x=>x.index!==c.index&&literalEqual(x,c));
    const curveSet=new Set([c.index,...exactOtherCircle.map(x=>x.index)]);
    const direct=typed.filter(x=>x.pointers.some(y=>curveSet.has(y.target)&&['basis_curve','original'].includes(y.field)));
    const contextual=typed.filter(x=>x.pointers.some(y=>relevantSet.has(y.target)&&['owner','geometric_owner'].includes(y.field)||
        surfaceSet.has(y.target)&&y.field==='surface'));
    const geo=N.get(c.values.geometric_owner),geoLinks=geo?geo.pointers.map(y=>N.get(y.target)).filter(wrapperOrPcurve):[];
    const reverse=[e,c,f,g,...loops].map(x=>({index:x.index,kind:x.name,refs:idx.get(x.index)??[]}));
    const ownersWithContext=new Set([...relevantSet,...surfaceSet,B.index]);
    const attrs=p.nodes.filter(x=>x.name==='ATTRIBUTE'&&ownersWithContext.has(x.values.owner)).map(attribute);
    records.push({edge:e.index,circle:c.index,attributes:attrs,positiveFIN:f.index,negativeFIN:g.index,loopIds:loops.map(x=>x.index),
      faces:faces.map(x=>x.index),surfaces:support.map(x=>x.index),circleSchemaFieldNames:Object.keys(c.values).filter(k=>!['merge_section','section_node_id'].includes(k)).sort(),
      directTrimOrPcurveAliases:direct.map(representation),
      sameContextTypedCurves:contextual.map(representation),geometricOwner:representation(geo),geometricOwnerTypedLinks:geoLinks.map(representation),
      exactOtherCircleIds:exactOtherCircle.map(x=>x.index),reverse,typedWholeFrameCounts:{trimmed:typed.filter(x=>x.name==='TRIMMED_CURVE').length,
                                                                          pCurve:typed.filter(x=>x.name==='SP_CURVE').length}});
   }
   out.push({h,code:q.code,config:q.sel.selected,body:B.index,records});
 }
 break;
}
assert.equal(out.length,2);
console.log(JSON.stringify(out));
