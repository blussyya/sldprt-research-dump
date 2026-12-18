'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 H=require(p.join(reader,'src/container/history')),{build}=require(p.join(reader,'src/brep/native'));
const GUID=Buffer.from(P.GUID),C={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const counts={},rows=[],seen=new Set();
const hash=b=>createHash('sha256').update(b).digest('hex');
const inc=(name,n=1)=>counts[name]=(counts[name]??0)+n;
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,n)),file=hash(raw);
 if(seen.has(file))continue;
 seen.add(file);inc('files');
 let streams;
 try{streams=P.streams(raw,C);}catch(e){inc('containerError');continue;}
 const hist=H.saved(Object.keys(streams),k=>streams[k]),code=hist.version??hist.history.at(-1)?.version??null;
 for(const [name,s]of Object.entries(streams)){
  if(!/-ResolvedFeatures$/.test(name))continue;
  const configuration=Number(name.match(/Config-(\d+)-ResolvedFeatures$/)?.[1]);
  if(!Number.isInteger(configuration))continue;
  const b=Buffer.from(s);
  inc('featureStreams');
  for(let i=b.indexOf(GUID);i>=0;i=b.indexOf(GUID,i+GUID.length)){
   const key={file,code,configuration,at:i};
   inc('markers');
   if(i<10||i+32>b.length){rows.push({...key,error:'missing frame header'});continue;}
   const frame=b.readUInt32LE(i-4),end=i+frame;
   const prefix=b[i-10]===0&&b[i-5]===0&&b.readUInt32LE(i-9)===frame+5;
   if(!prefix||frame<32||end>b.length||b.readBigUInt64LE(end-8)!==0n){
    rows.push({...key,error:'unverified envelope'});continue;
   }
   let cursor=i+16,encoded=0,length=0;
   const parts=[],chunks=[];
   while(cursor<end-8){
    if(cursor+8>end-8)break;
    const exp=b.readUInt32LE(cursor),cp=b.readUInt32LE(cursor+4),a=cursor+8,zlibEnd=a+cp;
    if(!exp||exp>1048576||cp<2||zlibEnd>end-8||length+exp>16*1024*1024)break;
    let buf;
    try{
     const decoded=z.inflateSync(b.subarray(a,zlibEnd),{maxOutputLength:exp,info:true});
     if(decoded.engine.bytesWritten!==cp)break;
     buf=decoded.buffer;
    }
    catch(e){break;}
    if(buf.length!==exp)break;
    parts.push(buf);length+=exp;encoded+=cp;
    chunks.push([cursor,zlibEnd,exp,cp]);
    cursor=zlibEnd;
   }
   if(!parts.length||cursor!==end-8){rows.push({...key,error:'unverified chunk table'});continue;}
   const raw=Buffer.concat(parts),payload=hash(raw);
   const record={...key,length,encoded,frameEnd:end,followingZero:true,prefix:true,payload,chunks};
   if(raw[0]===80&&raw[1]===83){
    const q=XT.parse(raw,true);
    if(!q.error){
     inc('nativePayloads');
     record.nodes=q.nodes.length;
     record.terminated=q.terminated;
     record.consumed=q.consumed;
     if(q.terminated&&q.consumed===raw.length)inc('closedNativePayloads');
     try{
      const m=build(q);
      record.bodies=m.bodies.length;record.edges=m.edges.size;
      record.faces=m.faces.length;
      record.loops=m.faces.reduce((x,f)=>x+f.loops.length,0);
      record.surfaces=Object.fromEntries([...new Set(m.faces.map(f=>f.surface.type))].sort()
                        .map(k=>[k,m.faces.filter(f=>f.surface.type===k).length]));
     }catch(e){record.geometryError=true;}
    }else record.nativeError=true;
   }
   if(chunks.length>1)inc('multipleChunks');
   rows.push(record);
  }
 }
}
console.log(JSON.stringify({counts,rows},null,2));
