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
edit('display=[], footer=[], chooser=[], from=[];', 'display=[], footer=[], chooser=[], from=[], vertices=[];');
edit('r.chooserNotes=chooser;r.fromNotes=from;', 'r.chooserNotes=chooser;r.fromNotes=from;r.vertexNotes=vertices;');
edit("'chooser,from'", "'chooser,from,vertices'");
const probe=String.raw`
const originalObject=Reader.prototype.object;
Reader.prototype.object=function(where){
 const at=this.p,before=this.next;
 const item=originalObject.call(this,where);
 if(item?.class==='moExtrusion_c' || item?.class==='moProfileFeature_c'){
  const old=this.extrusionOwners??=[];
  const rel=o=>o&&[o.class??null,o.index??null,o.ref??null,o.id??null,o.at??null];
  const sk=item.sketch;
  const profile=sk&&{points:sk.points?.map(y=>[y.id,y.x,y.y]),lines:sk.lines?.items.map(y=>[y.id,y.s,y.e,y.p]),
                    arcs:sk.arcs?.items.map(y=>[y.id,y.s,y.e,y.centre]),rotation:sk.rot,offset:sk.offset,
                    plane:rel(sk.plane),planeFeature:sk.plane?.feature,chain:sk.chains?.map(q=>q.ents),scale:sk.scale,hasRot:sk.hasRot};
  old.push([item.class,item.index,item.id,at,before,this.p,rel(item.node),rel(item.owner),
           (item.node?.children??[]).map(rel),rel(item.sketch),profile]);
 }
 return item;
};
const V=Buffer.from('ffff01000d006d6f5665727465785265665f63','hex');
const S=Buffer.from('7dc39425ad49b2547dc39425ad49b254','hex');
const width=c=>c===4400?39:c<=10000?43:c===11000?67:c===12000?75:c<=16000?79:83;
READ.moCompVertex_c=(r,o)=>{
 const p=r.p,end=p+3+width(r.saveCode);
 if(!r.b.subarray(end,end+V.length).equals(V))throw Error('unhandled component vertex form at '+p);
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
 if(!['0,1,2','0,2,3','3,2,1'].includes(order))throw Error('unknown vertex name order at '+start);
 // The footer bytes are zero in both checked releases; their purpose is unknown.
 const count=r.saveCode===9000?16:r.saveCode===11000?20:0;
 if(!count)throw Error('untested vertex release at '+start);
 if(r.bytes(count+(process.env.BAD_VERTEX_WIDTH==='1'?2:0)).some(Boolean))throw Error('nonzero vertex closing slots at '+r.p);
 r.vertexNotes.push([r.currDigest.slice(0,8),r.saveCode,o.at,at,start,r.p,order,ref.id,ref.second]);
};
const ext=READ.moSketchExtRef_w;
READ.moSketchExtRef_w=(r,o)=>{
 const p=r.p,a=r.saveCode;
 const expected=r.b.subarray(p,p+20).equals(Buffer.from('ffff01000e006d6f436f6d705665727465785f63','hex'));
 if((a!==9000&&a!==11000)||!expected)return ext(r,o);
 o.ent=r.object('ext entity');
 if(o.ent?.vertex?.class!=='moVertexRef_c')throw Error('expected a wrapped vertex at '+p);
 const at=r.p,h=r.bytes(52);
 // The copied save code is 9000 even when the containing archive is 11000.
 if(h.readUInt16LE(0)!==0||h.readInt32LE(18)!==-12345||
    h.readInt32LE(22)!==-12345||h.readUInt32LE(30)!==9000)throw Error('vertex external tail marker at '+at);
 const name=r.str();
 if(name!=='Vertex')throw Error('vertex receiver string at '+at);
 r.vertexNotes.at(-1).push(at,r.p,h.readUInt32LE(2),r.extrusionOwners);
};

`;
const prior="process.env.NEW='1';";
const marker="process.env.TRYA='1';";
const extra="replace('const sha=b=>createHash',"+JSON.stringify(probe+'\nconst sha=b=>createHash')+");\n";
edit(prior,"replace("+JSON.stringify(marker)+","+JSON.stringify(extra+marker)+");\n"+prior);
vm.compileFunction(source,['require'])(createRequire(path));
