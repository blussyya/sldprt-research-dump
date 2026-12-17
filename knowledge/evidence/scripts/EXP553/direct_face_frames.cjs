'use strict';

// EXP-553. Read fixed frames before the auxiliary arrays and next face.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const zlib=require('node:zlib');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const D=require(path.join(reader,'src/display'));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const u32=(b,p)=>b.readUInt32LE(p);
const inc=(o,k,n=1)=>o[k]=(o[k]||0)+n;

function indexNativeEdges(raw){
  const edges=new Map();
  let model;
  try{model=build(P.readBody(raw).parsed);}catch{return edges;}
  for(const face of model.faces){
    for(const loop of face.loops)for(const fin of loop.coedges){
      const id=model.edges.get(fin.edge)?.displayId;
      if(!Number.isInteger(id))continue;
      if(!edges.has(id))edges.set(id,new Set());
      edges.get(id).add(face);
    }
  }
  return edges;
}

function arrayEnd(b,p,stop,stride){
  if(p+16>stop||u32(b,p)!==stride||u32(b,p+4)!==100||u32(b,p+8)!==2)return;
  const end=p+16+stride*u32(b,p+12);
  if(end<=stop)return end;
}

function frameAfterBounds(b,f,next,g){
  if(!f.bounds)return;
  const m=f.metadata;
  const start=f.geometryEnd;
  const limit=next?.offset??b.length;
  const hits=[];
  for(const extra of [0,8]){
    const a=start+92+extra;
    const z=a+40;
    if(extra&&Math.abs(b.readDoubleLE(a-8)-2*f.bounds.radius)>1e-9)continue;
    const d=arrayEnd(b,z,limit,8);
    if(d===undefined||d+4>limit||u32(b,d)!==1)continue;
    const e=arrayEnd(b,d+4,limit,12);
    if(e===undefined||arrayEnd(b,e,limit,12)===undefined)continue;
    if(u32(b,a+4)!==1||u32(b,a+36)!==1)continue;
    const flags=[0,12,16].map(v=>u32(b,a+v));
    if(flags.some(v=>v>1))continue;
    hits.push([a,z,extra,flags]);
  }
  if(hits.length!==1)return;
  const [a,z,extra,flags]=hits[0];
  inc(g,'boundsFrames');
  inc(g,'boundsUnparsedMetadata',Number(!m));
  inc(g,'boundsFrameWithDiameter',Number(extra!==0));
  inc(g,'boundsNonzeroWordAt8',Number(u32(b,a+8)!==0));
  inc(g,'boundsMarkersShifted',Number(u32(b,a+6)===1&&u32(b,a+38)===1));
  const [q,x,y,t]=[20,24,28,32].map(v=>b.readFloatLE(a+v));
  const direction=Math.abs(Math.hypot(x,y,t)-1)<=1e-5;
  const both=flags[1]===1&&flags[2]===1;
  inc(g,'boundsUnitWithBothFlags',Number(both&&direction));
  inc(g,'boundsUnitWithoutBothFlags',Number(!both&&direction));
  inc(g,'boundsBothFlags',Number(both));
  if(both){
    if(m?.typeTag===4002){
      const d=m.direction;
      inc(g,'boundsCylinderWithBothFlags');
      inc(g,'boundsCylinderDirectionPerpendicular',Number(Math.abs(x*d[0]+y*d[1]+t*d[2])<=1e-6));
    }
    let min=Infinity;
    for(let j=0;j<f.normals.length;j+=3){
      const n=f.normals;
      min=Math.min(min,x*n[j]+y*n[j+1]+t*n[j+2]);
    }
    inc(g,'boundsScalarMatchesMinNormalDot',Number(Math.abs(min-q)<=1e-6));
  }
  return [a,z,both&&direction];
}

function trailer(b,f,next){
  if(!next)return;
  const a=f.metadata.end;
  const z=next.offset-10;
  const width=z-a;
  if(width!==42&&width!==50)return;
  if(u32(b,a+8)>1||u32(b,a+16)!==1||b.readInt32LE(a+20)!==-1)return;
  if(width===42&&u32(b,a+34)!==0)return;
  if(width===50&&(u32(b,a+34)!==1||b.readInt32LE(a+38)!==-1||![1,2].includes(u32(b,a+42))))return;
  return [a,z,width];
}

function checkTrailer(b,f,n,e,g){
  const [a,z,width]=n;
  const m=f.metadata;
  const id=u32(b,z-4);
  inc(g,'trailers'+width);
  inc(g,'trailerCopiesFaceId',Number(id===m.rawId));
  inc(g,'trailerCopiesShiftedRight',Number(u32(b,z-2)===m.rawId));
  inc(g,'trailerCopiesShiftedLeft',Number(u32(b,z-6)===m.rawId));
  const value=b.readDoubleLE(a);
  inc(g,'trailerScalarNonzero',Number(value!==0));
  inc(g,'trailerScalarNonfinite',Number(!Number.isFinite(value)));
  const ids=[...new Set(f.edgeAnnotations.map(o=>o.id).filter(v=>e.has(v)))];
  if(ids.length>=2){
    const found=[...e.get(ids[0])].filter(w=>ids.every(v=>e.get(v).has(w)));
    if(found.length===1){
      inc(g,'trailersWithNativeOwner');
      inc(g,'trailerCopiesNativeId',Number(id===found[0].displayId));
    }
  }
}

const counts={},rows=[],seen=new Set();
for(const file of fs.readdirSync(root,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).sort()){
  const raw=fs.readFileSync(path.join(root,file));
  const sha=hash(raw);
  if(seen.has(sha))continue;
  seen.add(sha);
  const a=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,sha+'.json.gz'))));
  if(a.version<7000)continue;
  const display=a.streams.filter(s=>s.type==='DisplayLists'&&s.spans.some(q=>q[2]==='displayGeometry'));
  if(!display.length)continue;
  const all=P.streams(raw);
  const g=counts[a.version]??={};
  let native=null;
  for(const s of display){
    const b=all[s.name];
    const {faces}=D.extractDisplayLists(b,false);
    for(const [j,f] of faces.entries()){
      const bound=frameAfterBounds(b,f,faces[j+1],g);
      if(bound)rows.push([sha.slice(0,8),s.id,'bounds',...bound]);
      if(!f.metadata)continue;
      inc(g,'metadataFaces');
      const tail=trailer(b,f,faces[j+1]);
      if(tail){
        if(native===null)native=indexNativeEdges(raw);
        checkTrailer(b,f,tail,native,g);
        rows.push([sha.slice(0,8),s.id,'trailer',...tail]);
      }
    }
  }
}
console.log(JSON.stringify({counts,rows}));
