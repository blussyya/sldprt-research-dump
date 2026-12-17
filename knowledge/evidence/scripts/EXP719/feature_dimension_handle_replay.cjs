'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const path=require.resolve('../EXP311/extrusion_boundary_replay.js');
let source=fs.readFileSync(path,'utf8');
const edit=(a,b)=>{
 if(source.split(a).length!==2)throw Error('edit anchor '+a);
 source=source.replace(a,b);
};
edit('display=[], footer=[], chooser=[], from=[];', 'display=[], footer=[], chooser=[], from=[], vertices=[], allocations=[];');
edit('r.chooserNotes=chooser;r.fromNotes=from;', 'r.chooserNotes=chooser;r.fromNotes=from;r.vertexNotes=vertices;r.dimensionAllocations=allocations;');
edit("'chooser,from'", "'chooser,from,vertices,allocations'");
const probe=String.raw`

const PARALLEL='ParallelPlaneDistanceDim_c';
const parallelTag=Buffer.concat([Buffer.from([255,255,1,0,PARALLEL.length,0]),Buffer.from(PARALLEL)]);
const priorHandle=READ.moFeatureDimHandle_c;
READ.moFeatureDimHandle_c=(r,o)=>{
 const a=r.p;
 const widths={9000:67,11000:91};
 const n=widths[r.saveCode]===undefined?0:widths[r.saveCode]+Number(process.env.HANDLE_WIDTH_CONTROL??'0');
 if(!n||process.env.HANDLE_FIX!=='1'||!r.b.subarray(a+n,a+n+parallelTag.length).equals(parallelTag))
  return priorHandle(r,o);
 const before=r.next;
 o.x0=r.bytes(n).toString('hex');
 o.dim=r.object('feature dimension');
 if(o.dim?.class!==PARALLEL)throw Error('parallel dimension class at '+a);
 const parameter=o.dim?.param;
 const node=parameter?.node;
 r.dimensionAllocations.push([r.currDigest.slice(0,8),r.saveCode,a,a+n,r.p,before,r.next,
                             o.dim?.index??null,parameter?.class??null,parameter?.index??null,node?.index??null,
                             Number.isFinite(parameter?.value),parameter?.value??null,node?.name==='D1']);
};
const originalObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 this.probePath??=[];
 this.probePath.push(where??'unspecified');
 try{return originalObject.call(this,where);}
 catch(e){
  if(!e.vertexChecked&&this.vertexTail&&this.currDigest&&this.probePath.length>1){
   e.vertexChecked=true;
   const tag=this.b.readUInt16LE(this.p-2)&0x7fff;
   const a=this.p, z=a+2+width(this.saveCode)+1;
   const b=this.b.slice(a,a+200);
   const short=this.b.readUInt16LE(z);
   const kind=this.b.readUInt32LE(z+10);
   const first=this.b.readUInt16LE(a);
   const comp=this.b.readUInt16LE(a+2);
   const sent=this.b.subarray(z+22,z+38).equals(S);
   const pref=sent?[this.b.readUInt32LE(z+2),this.b.readUInt32LE(z+6),kind]:null;
   const cls=k=>this.classes.get(k)?.name??this.pre[k]??null;
   this.vertexNotes.at(-1).push(a,where,tag,this.start,this.next,cls(tag),this.objects.get(tag)?.class??null,
                              first&0x7fff,cls(first&0x7fff),comp,this.b[z-1],short&0x7fff,cls(short&0x7fff),pref);

  }
  throw e;
 }
 finally{this.probePath.pop();}
};
const V=Buffer.from('ffff01000d006d6f5665727465785265665f63','hex');
const S=Buffer.from('7dc39425ad49b2547dc39425ad49b254','hex');
const width=c=>c===4400?39:c<=10000?43:c===11000?67:c===12000?75:c<=16000?79:83;
READ.moCompVertex_c=(r,o)=>{
 const p=r.p,end=p+3+width(r.saveCode);
 const q=r.b.readUInt16LE(end);
 const literal=r.b.subarray(end,end+V.length).equals(V);
 if(!literal&&(r.classes.get(q&0x7fff)?.name!=='moVertexRef_c'||(q&0x8000)===0))
  throw Error('unhandled component vertex form at '+p);

 o.component=r.objectAs('@comp','vertex component');
 r.expect(0,r.u8(),'vertex component separator');
 r.expect(end,r.p,'vertex declaration');
 o.vertex=r.object('wrapped vertex');
};
READ.moVertexRef_c=(r,o)=>{
 const at=r.p;
 const h=r.bytes(38);
 if(h.readUInt32LE(0)!==0xffffffff||h.readUInt32LE(4)!==0xffffffff||!h.subarray(20,36).equals(S)||h.readUInt16LE(36)!==0)
  throw Error('unhandled vertex reference prefix at '+at);
 const start=r.p;
 const role=k=>r.classes.get(k)?.name??r.pre[k]??null;
 const begin=role(r.b.readUInt16LE(start)&0x7fff);
 const first=begin==='@shortChooserFirst', next=begin==='@shortChooserNext';
 if(!first&&!next)throw Error('unknown vertex naming class at '+start);
 const roles=first?['@shortChooserFirst','@shortChooserNext','@shortChooserNext']
                  :['@shortChooserNext','@shortChooserNext','@shortChooserFirst'];
 const rows=[];
 for(const n of roles){
  const p=r.p,o=r.object('vertex naming row');
  if(o?.class!==n||o.frame?.class!=='@shortChooserLink')throw Error('invalid vertex naming row at '+p);
  rows.push(o);
 }
 r.expect(start+64,r.p,'vertex naming row length');
 const ref=rows[0].frame, order=rows.map(x=>x.ordinal).join(',');
 if(!rows.every(x=>x.frame.id===ref.id&&x.frame.second===ref.second))
  throw Error('vertex names disagree at '+start);
 if(!r.vertexTail&&!['0,1,2','0,2,3','3,2,1'].includes(order))
  throw Error('unknown first vertex name order at '+start);
 if(r.vertexTail&&rows.some(x=>!Number.isInteger(x.ordinal)||x.ordinal<0||x.ordinal>40))
  throw Error('unreasonable later vertex name ordinal at '+start);

 const count=r.saveCode===9000?16:r.saveCode===11000?20:0;
 if(!count)throw Error('untested vertex release at '+start);
 if(r.bytes(count+(process.env.BAD_VERTEX_WIDTH==='1'?2:0)).some(Boolean))throw Error('nonzero vertex closing slots at '+r.p);
 r.vertexNotes.push([r.currDigest.slice(0,8),r.saveCode,o.at,at,start,r.p,order,ref.id,ref.second]);
};
const ext=READ.moSketchExtRef_w;
READ.moSketchExtRef_w=(r,o)=>{
 const p=r.p,a=r.saveCode;
 const expected=r.b.subarray(p+6,p+20).toString('ascii')==='moCompVertex_c'&&r.b.readUInt32LE(p)===0x1ffff&&r.b.readUInt16LE(p+4)===14;
 const t=r.b.readUInt16LE(p),seen=r.classes.get(t&0x7fff)?.name==='moCompVertex_c'&&((t&0x8000)!==0);
 if((a!==9000&&a!==11000)||(!expected&&!seen))return ext(r,o);
 o.ent=r.object('ext entity');
 if(o.ent?.vertex?.class!=='moVertexRef_c')throw Error('second vertex class at '+p);

 const at=r.p,h=r.bytes(52);
 if(h.readUInt16LE(0)!==0||h.readInt32LE(18)!==-12345||
    h.readInt32LE(22)!==-12345||h.readUInt32LE(30)!==9000)throw Error('vertex external tail marker at '+at);
 const name=r.str();
 if(name!=='Vertex')throw Error('vertex receiver string at '+at);
 r.vertexNotes.at(-1).push(at,r.p,h.readUInt32LE(2));
 r.vertexTail=true;
 r.vertexNotes.at(-1).push(Number(expected),o.ent.index);

};

`;
const prior="process.env.NEW='1';";
const marker="process.env.TRYA='1';";
const extra="replace('const sha=b=>createHash',"+JSON.stringify(probe+'\nconst sha=b=>createHash')+");\n";
edit(prior,"replace("+JSON.stringify(marker)+","+JSON.stringify(extra+marker)+");\n"+prior);
vm.compileFunction(source,['require'])(createRequire(path));
