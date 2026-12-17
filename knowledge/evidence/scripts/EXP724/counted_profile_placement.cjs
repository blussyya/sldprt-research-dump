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
  if(where==='sketch'&&this.vertexTail&&o?.class==='sgSketch')
   this.edgeEnds.push(['sketchClosed',this.currDigest.slice(0,8),this.saveCode,o.index,at,this.p,
    o.onPlane,o.points?.length,o.lines?.items?.length,o.arcs?.items?.length,
    o.diams?.length,o.dims?.length,o.dims3?.length,o.offsets?.length,
    o.rel1?.length,o.rel2?.length,o.rel3?.length,o.chains?.length,
    o.plane?.class??null,o.facePlane?.class??null,o.rawSize??null,
    o.plane?.at??null,o.facePlane?.at??null,o.facePlane?.end??null,
    o.onPlane?o.pl:null,o.scale??null,this.next,o.facePlane?.data?.class??null,
    o.facePlane?.data?.at??null,o.facePlane?.data?.end??null,
    o.facePlane?.data?.ref?.class??null,o.facePlane?.data?.ref?.at??null,o.facePlane?.data?.ref?.end??null,
    o.pl??null,o.hasRot??null,o.s2??null,o.pl3??null]);
  if(where==='top'&&this.vertexTail)
   this.edgeEnds.push(['top',this.currDigest.slice(0,8),this.saveCode,at,this.p,o?.class??null,o?.ref??null,this.next]);
  return o;
 }
`;
edit(' try{return originalObject.call(this,where);}',readAttribute);
edit(' catch(e){\n  if(!e.vertexChecked', ' catch(e){\n  if(!e.stopRecorded&&this.vertexTail){e.stopRecorded=true; this.edgeEnds.push(["stop",this.currDigest.slice(0,8),this.saveCode,at,this.p,where,e.message.split(" at ")[0],this.next,this.probePath.slice()]);}\n  if(!e.vertexChecked');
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

const oldLead="o.g0=r.bytes(12).toString('hex');const ne=r.u16();o.faceEdges=[];for(let i=0;i<ne;i++)o.faceEdges.push(r.object('face edge'));";
const newLead=String.raw`const edgeStart=r.p;
    const shape=(r.saveCode===9000||r.saveCode===11000)&&r.vertexTail&&
      !r.b.subarray(edgeStart,edgeStart+12).some(Boolean)&&r.b.readUInt16LE(edgeStart+12)===4&&
      r.b.subarray(edgeStart+36,edgeStart+52).equals(Buffer.from('7dc39425ad49b2547dc39425ad49b254','hex'));
    o.g0=r.bytes(12).toString('hex');
    const ne=r.u16();o.faceEdges=[];
    for(let i=0;i<ne;i++){
     r.readFaceEdge=shape&&process.env.FACE_EDGES==='1';
     try{o.faceEdges.push(r.object('face edge'));}finally{r.readFaceEdge=false;}
    }
    if(shape&&process.env.FACE_EDGES==='1')r.edgeEnds.push(['embeddedEdges',r.currDigest.slice(0,8),r.saveCode,edgeStart,r.p,
      r.sketchIndex,o.faceEdges.map(e=>[e.at,e.end,e.topologyWord,e.rows])]);`;

const afterAxis="o.x11=[r.u32(),r.u16()];o.axis=r.object('sketch axis');";
const axisPatch=String.raw`

 if (o.axis?.class==='moOneContour_c'&&process.env.CONTOUR_NEXT==='1') {
   o.otherContour=[];
   for(let d=0;d<8;d++){
    const a=r.p;
    const k=r.b.readUInt32LE(a+12);
    const ready=!r.b.subarray(a,a+10).some(Boolean)&&r.b.readUInt16LE(a+10)===1&&
      (k===100000||k===100001);
    if(!ready)break;
    r.bytes(16);
    const branchAt=r.p;
    const attr=r.object('next contour');
    if(attr!==null&&attr?.class!=='moOneContour_c')throw Error('next contour class at '+a);
    o.otherContour.push(attr);
    r.edgeEnds.push(['laterContour',r.currDigest.slice(0,8),r.saveCode,a,k,branchAt,r.p,
        r.b.readUInt16LE(r.p),r.classes.get(r.b.readUInt16LE(r.p)&0x7fff)?.name??null,d,attr?.class??null]);
    if(attr===null)break;
   }
 }

`;
const placementPrior="o.pl=r.u32();o.hasRot=r.u8();if(o.hasRot)o.rot=[r.vec(),r.vec(),r.vec()];o.offset=r.vec();o.scale=r.f64();o.pl1=[r.u8(),r.u32()];o.pl2=r.bytes(23).toString('hex');o.s2=r.f64();o.pl3=[r.u8(),r.u32()];";
const placementFixed=String.raw`
  if(process.env.SKETCH_PLACEMENT==='1'&&o.otherContour?.at(-1)===null&&o.facePlane?.data?.class==='moFaceRefPlnData_c'){
   const a=r.p,data=o.facePlane.data;
   const version=Buffer.from('c7cfffffc7cfffff0000000028230000','hex');
   const offsets=r.saveCode===9000?[6,22]:r.saveCode===11000?[34,50]:[];
   const sites=offsets.filter(p=>r.b.subarray(a+p,a+p+16).equals(version));
   if(sites.length!==1)throw Error('unsupported sketch placement version fields at '+a);
   const w=sites[0]+185+Number(process.env.PLACEMENT_SHIFT??0);
   r.bytes(w-1);
   r.expect(1,r.u8(),'sketch placement rotation flag');
   const at=r.p;
   const rot=[r.vec(),r.vec(),r.vec()],v=r.vec(),scale=r.f64();
   const want=(data.rot??[[1,0,0],[0,1,0],[0,0,1]]).flat();
   const dist=Math.hypot(...v.map((x,j)=>x-data.v[j]));
   if(!rot.flat().every((x,j)=>x===want[j])||dist>1e-9||scale!==1)
    throw Error('sketch placement differs from its plane at '+at);
   const tail=r.bytes(41);
   if(tail.readDoubleLE(28)!==1||![2,3,4].includes(tail.readUInt32LE(37)))
    throw Error('sketch placement end fields at '+r.p);
   o.rot=rot;o.offset=v;o.scale=scale;
   r.rightSketchPlacement=true;
   r.edgeEnds.push(['placementRestored',r.currDigest.slice(0,8),r.saveCode,a,at,r.p,w,dist,data.at,o.index,tail.readUInt32LE(37)]);
  }else{`+placementPrior+`}`;
const profileLead="function profileTail(r,o){o.t=[r.i32(),r.u32(),r.u32()];";
const profileAdditional=String.raw`
 if(process.env.SKETCH_PLACEMENT==='1'&&r.rightSketchPlacement){
  r.rightSketchPlacement=false;
  const w=r.u16();
  const tag=Buffer.from('ffff010012006d6f436f6e746f757243686f6f7365725f63','hex');
  if(w!==11||!r.b.subarray(r.p,r.p+tag.length).equals(tag))
   throw Error('unchecked sketch profile chooser prefix at '+r.p);
  r.countedProfileChooser=true;
  try{o.chooser=r.object('counted profile chooser');}finally{r.countedProfileChooser=false;}
  r.edgeEnds.push(['profileCountedChooser',r.currDigest.slice(0,8),r.saveCode,o.at,o.id,r.p,o.chooser?.at,
    o.sketch?.index,o.chooser?.items?.length]);
  throw Error('end of checked profile chooser range at '+r.p);
 }
`;
const classPatches="settings.edits.push("+JSON.stringify([oldLead,newLead])+","+JSON.stringify([afterAxis,afterAxis+axisPatch])+
 ","+JSON.stringify([placementPrior,placementFixed])+","+JSON.stringify([profileLead,profileLead+profileAdditional])+");\n";
const nestedMarker="const prior=\"process.env.NEW='1';\";";
edit(nestedMarker,"const anchor='process.env.NEW=\\'1\\';';\nedit(anchor,"+JSON.stringify(classPatches)+"+anchor);\n"+nestedMarker);
const traceEdges=String.raw`
const wrappedGeometry=READ.moEdgeRef_c;
READ.moEdgeRef_c=(r,o)=>{
 if(!r.readFaceEdge)return wrappedGeometry(r,o);
 r.readWrappedEdge=true;
 try{wrappedGeometry(r,o);}finally{r.readWrappedEdge=false;}
 const n=(r.saveCode===9000?4:8)+Number(process.env.FACE_EDGE_PAD??0);
 if(r.bytes(n).some(Boolean))throw Error('embedded face edge nonzero at '+r.p);
};
`;
edit('const ext=READ.moSketchExtRef_w;',traceEdges+'const ext=READ.moSketchExtRef_w;');

const contourReader=String.raw`

const angleIndex=new Map((process.env.ANGULAR_MAP?JSON.parse(fs.readFileSync(process.env.ANGULAR_MAP,'utf8')):[])
                        .map(row=>[row[0]+':'+row[2]+':'+row[4],row]));
const oldAngle=READ.sgAnglDim;
READ.sgAnglDim=(r,o)=>{
 const row=angleIndex.get(r.currDigest.slice(0,8)+':'+r.saveCode+':'+o.at);
 if(!r.vertexTail||!row||(row[10]&&row[10]!=='sgAnglDim')){
  if(oldAngle)return oldAngle(r,o);
  throw Error('angular dimension outside counted input at '+o.at);
 }
 const [_,stream,c,sketch,start,body,value,meta,footer,end,kind,mode,flag,handles]=row;
 r.expect(body,r.p,'angular body');
 r.expect(0,r.u32(),'angular header');
 o.param=r.object('angular parameter');
 r.expect('moAngleParameter_c',o.param?.class,'angular parameter type');
 r.expect(value+8,r.p,'angular scalar end');
 if(!Number.isFinite(o.param?.value)||!o.param?.node)throw Error('angular parameter scalar at '+value);
 const first=handles[0][0];
 if(first-r.p<0)throw Error('angular pre-handle size at '+r.p);
 o.pre=r.bytes(first-r.p);
 o.handles=[];
 for(const [p,z,k,slot] of handles){
  r.expect(p,r.p,'angular handle start');
  const h=r.object('angular handle');
  r.expect(z,r.p,'angular handle end');
  r.expect(slot,h?.id,'angular slot');
  if(k)r.expect(k,h?.class,'angular handle class');
  o.handles.push(h);
 }
 r.expect(footer,r.p,'angular footer');
 r.bytes(end-footer);
 r.edgeEnds.push(['checkedAngle',r.currDigest.slice(0,8),c,stream,sketch,o.at,end,mode,flag,
     o.param.value,o.handles.map(h=>[h.id,h.class])]);
};
const priorContourChooser=READ.moContourChooser_c;
READ.moContourChooser_c=(r,o)=>{
 if(!r.countedProfileChooser)return priorContourChooser(r,o);
 const start=r.p,n=r.u16();
 if(n!==1&&n!==2)throw Error('unsupported counted profile chooser count at '+start);
 o.items=[];
 for(let j=0;j<n;j++){
  const v=r.object('profile selected contour');
  if(v?.class!=='moOneContour_c')throw Error('profile expected a contour object at '+r.p);
  o.items.push(v);
  const tail=r.bytes(10);
  if(tail.some(Boolean))throw Error('selected contour tail zero region at '+r.p);
 }
 const count=r.b.readUInt32LE(r.p);
 const value=r.b.readUInt32LE(r.p+4);
 r.edgeEnds.push(['profileChooserOwner',r.currDigest.slice(0,8),r.saveCode,r.p,count,value,
     r.objects.get(value)?.class??null,r.objects.get(value)?.id??null,r.objects.get(value)?.at??null]);
 r.edgeEnds.push(['profileChooserEnd',r.currDigest.slice(0,8),r.saveCode,o.at,start,n,r.p,
                  r.b.subarray(r.p,r.p+32).toString('hex'),o.items.map(v=>[v.at,v.end,v.box.centre,v.box.diagonal])]);
};
const contourDocument=READ.moExtObject_c;
READ.moExtObject_c=(r,o)=>{
 if(!r.readOneContour)return contourDocument(r,o);
 const a=r.p;
 o.h=[r.objectAs('moCStringHandle_c','contour document path'),r.objectAs('moCStringHandle_c','contour document name')];
 const words=[r.u8(),r.u16(),r.u32()];
 if(![2,3].includes(words[0])||words[1]!==0)throw Error('contour document flags at '+a);
 for(let j=0;j<(r.saveCode===9000?1:2);j++){
  if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('contour document string tag at '+r.p);
  r.str();
 }
 r.bytes(17);
 if(!r.b.subarray(r.p,r.p+3).equals(Buffer.from('fffeff','hex')))throw Error('contour document configuration tag at '+r.p);
 r.str();
 r.bytes(12);
};
const contourLink=READ['@shortChooserLink'];
READ['@shortChooserLink']=(r,o)=>{
 if(!r.readOneContour)return contourLink(r,o);
 const ext=r.objectAs('moExtObject_c','contour document');
 if(ext?.class!=='moExtObject_c'&&(!ext?.ref||ext.ref>=r.next))throw Error('contour link context at '+r.p);
 o.id=r.u32();o.second=r.u32();
};
const savedRef=READ.moEdgeRef_c;
const literalAt=(r,p)=>{
 const z=r.b.readUInt16LE(p);
 if(z===65535&&r.b.readUInt16LE(p+2)===1){
  const n=r.b.readUInt16LE(p+4);
  if(n<64)return r.b.subarray(p+6,p+6+n).toString('ascii');
 }
 return r.classes.get(z&0x7fff)?.name??r.pre[z&0x7fff]??null;
};
READ.moEdgeRef_c=(r,o)=>{
 if(!r.readOneContour)return savedRef(r,o);
 const start=r.p,h=r.bytes(38);
 if(h.readUInt32LE(0)!==1||h.readUInt32LE(4)!==0||h.readUInt32LE(8)!==5||
    !h.subarray(20,36).equals(S)||h.readUInt16LE(36)!==0)throw Error('contour edge header at '+start);
 const allowed=['moSimpleSurfIdRep_c','moSegmRightTrimEdgeIdRep_c','moSegmLeftTrimEdgeIdRep_c'];
 o.items=[];
 for(let z=0;z<8;z++){
  const tag=literalAt(r,r.p);
  if(!allowed.includes(tag))break;
  const rep=r.object('contour naming rep');
  if(!rep?.fr?.id)throw Error('contour name without feature link at '+rep?.at);
  o.items.push([rep.at,rep.end,rep.class,rep.fr.id,rep.fr.second,rep.entity??null,rep.b??null]);
 }
 if(!o.items.length)throw Error('empty contour naming list at '+start);
 r.edgeEnds.push(['contourEdgeProbe',r.currDigest.slice(0,8),r.saveCode,o.at,start,r.p,o.items,
                                  r.b.subarray(r.p,r.p+32).toString('hex')]);
 const width=r.saveCode===9000?4:8;
 if(r.bytes(width).some(Boolean))throw Error('nonzero contour edge end at '+r.p);
};
READ.moOneContour_c=(r,o)=>{
 const n=r.u16();
 if(n!==3&&n!==4)throw Error('unsupported contour count at '+r.p);
 r.edgeEnds.push(['contourStart',r.currDigest.slice(0,8),r.saveCode,o.at,n,r.p]);
 r.readOneContour=true;
 try{
  o.items=[];
  for(let j=0;j<n;j++)o.items.push(r.object('contour edge'));
 }finally{r.readOneContour=false;}
 const a=r.p;
 const kinds=[];
 for(let k=0;k<=48;k+=2){
  const p=a+k,t=r.b.readUInt16LE(p),kind=literalAt(r,p);
  if(kind)kinds.push([k,kind,t]);
 }
 r.edgeEnds.push(['contourGroupProbe',r.currDigest.slice(0,8),r.saveCode,o.at,n,r.p,
                  kinds,r.next]);
 r.expect(1,r.u16(),'contour box count');
 o.box=r.object('contour box');
 if(o.box?.class!=='moBBoxCenterData_c'||!o.box.centre?.every(Number.isFinite)||!Number.isFinite(o.box.diagonal))
  throw Error('contour box type or values at '+r.p);
 r.edgeEnds.push(['contourAfterBox',r.currDigest.slice(0,8),r.saveCode,o.at,r.p,o.box.at,o.box.a,o.box.centre,
  o.box.diagonal,o.box.b,o.box.list,o.box.c,o.box.owner?.ref??null,
  [0,2,4,6,8,10,12,14].map(k=>[k,r.b.readUInt16LE(r.p+k),literalAt(r,r.p+k)])]);
 if(process.env.CONTOUR_NEXT!=='1')throw Error('diagnostic contour box observed at '+r.p);
};
`;
edit('const ext=READ.moSketchExtRef_w;',contourReader+'const ext=READ.moSketchExtRef_w;');
vm.compileFunction(source,['require'])(createRequire(path));
