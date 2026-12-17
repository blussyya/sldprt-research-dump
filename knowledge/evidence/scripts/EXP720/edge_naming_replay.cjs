'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const path=require.resolve('../EXP719/feature_dimension_handle_replay.cjs');
let source=fs.readFileSync(path,'utf8');
function edit(a,b){
 if(source.split(a).length!==2)throw Error('patch anchor '+a);
 source=source.replace(a,b);
}
edit('vertices=[], allocations=[];', 'vertices=[], allocations=[], edges=[], edgeEnds=[];');
edit('r.dimensionAllocations=allocations;', 'r.dimensionAllocations=allocations;r.edgeNotes=edges;r.edgeEnds=edgeEnds;');
edit(",vertices,allocations'", ",vertices,allocations,edges,edgeEnds'");
const readAttribute=String.raw`
 const at=this.p;
 try {
  const o=originalObject.call(this,where);
  if(this.vertexTail&&where==='entity external ref')
   this.edgeEnds.push([this.currDigest.slice(0,8),this.saveCode,at,this.p,o?.class??null]);
  return o;
 }
`;
edit(' try{return originalObject.call(this,where);}',readAttribute);
const wrappers=String.raw`
const EDGE_COMP=Buffer.from('ffff01000c006d6f436f6d70456467655f63','hex');
const EDGE_REF=Buffer.from('ffff01000b006d6f456467655265665f63','hex');
const edgeName=Buffer.from('fffeff044500640067006500','hex');
const isTyped=(r,p,literal,n)=>{
 const t=r.b.readUInt16LE(p);
 return t===65535?r.b.subarray(p,p+literal.length).equals(literal):
   Boolean((t&0x8000)&&r.classes.get(t&0x7fff)?.name===n);
};
const compEdge=READ.moCompEdge_c;
const nativeEdge=READ.moEdgeRef_c;
READ.moCompEdge_c=(r,o)=>{
 if(!r.readWrappedEdge)return compEdge(r,o);
 o.comp=r.objectAs('@comp','edge comp');
 r.expect(0,r.u8(),'edge component separator');
 o.edge=r.object('edge ref');
 if(o.edge?.class!=='moEdgeRef_c'||!o.edge?.wrapped)throw Error('wrong wrapped edge type at '+r.p);
};
READ.moEdgeRef_c=(r,o)=>{
 if(!r.readWrappedEdge)return nativeEdge(r,o);
 const start=r.p;
 const h=r.bytes(38);
 if(h.readUInt32LE(0)!==1||h.readUInt32LE(4)!==0||h.readUInt32LE(8)!==4||
    !h.subarray(20,36).equals(S)||h.readUInt16LE(36)!==0)
  throw Error('unsupported wrapped edge prefix at '+start);
 o.wrapped=true;o.topologyWord=h.readUInt32LE(16);
 const n=Number(process.env.EDGE_ROWS??4);
 o.rows=[];
 for(let j=0;j<n;j++){
  const a=r.p,before=r.next;
  const row=r.object('edge naming row');
  const width=row?.class==='@shortChooserFirst'?24:row?.class==='@shortChooserNext'?20:0;
  if(!width||row.frame?.class!=='@shortChooserLink'||r.p!==a+width||r.next!==before+2)
   throw Error('unsupported wrapped edge name row at '+a);
  o.rows.push([a,width,row.frame.id,row.frame.second,row.ordinal,
     r.b.readUInt16LE(a+6)]);
 }
};
`;
edit('const ext=READ.moSketchExtRef_w;', wrappers+'const ext=READ.moSketchExtRef_w;');
const parent=String.raw`
 if(process.env.EDGE_FIX==='1'&&r.vertexTail&&(a===9000||a===11000)&&isTyped(r,p,EDGE_COMP,'moCompEdge_c')){
  const compBody=p+(r.b.readUInt16LE(p)===65535?EDGE_COMP.length:2);
  const declared=compBody+3+width(a);
  if(isTyped(r,declared,EDGE_REF,'moEdgeRef_c')){
   const before=r.next;
   r.readWrappedEdge=true;
   try{o.ent=r.object('ext entity');}finally{r.readWrappedEdge=false;}
   const e=o.ent.edge;
   const zeroAt=r.p;
   const zeroWidth=(a===9000?72:76)+Number(process.env.EDGE_PAD??0);
   if(r.bytes(zeroWidth).some(Boolean))throw Error('nonzero wrapped edge zero region at '+zeroAt);
   const hdrAt=r.p,h=r.bytes(52);
   if(h.readUInt16LE(0)!==0||h.readInt32LE(18)!==-12345||
     h.readInt32LE(22)!==-12345||h.readUInt32LE(30)!==9000||
     !r.b.subarray(r.p,r.p+edgeName.length).equals(edgeName))
    throw Error('wrapped edge trailer at '+hdrAt);
   r.expect('Edge',r.str(),'wrapped edge label');
   r.edgeNotes.push([r.currDigest.slice(0,8),a,r.sketchIndex,p,o.at,o.ent.at,e.at,zeroAt,hdrAt,r.p,
       before,r.next,e.topologyWord,e.rows,h.readUInt32LE(2)]);
   return;
  }
 }
`;
const prior=' if((a!==9000&&a!==11000)||(!expected&&!seen))';
edit(prior,parent+prior);
vm.compileFunction(source,['require'])(createRequire(path));
