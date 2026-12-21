'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict');
const {createRequire}=require('node:module');
const z=require('node:zlib');
const [S,R,ROOT,WANTED]=process.argv.slice(2).map(x=>path.resolve(x));
const wanted=JSON.parse(fs.readFileSync(WANTED));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const P=require(R+'/src/parasolid/partition');
const safe=/^(?:Contents\/)?Config-\d+(?:-ResolvedFeatures)?$/i;
const names=new Set(wanted.names);
P.streams=raw=>{
  const ole=M.isOLE2(raw)?O.read(raw):null;
  const all=ole?ole.entries.filter(x=>x.type===2):M.readDirectory(raw);
  const obj={};
  for(const e of all){
    if(!names.has(e.name))continue;
    assert(safe.test(e.name));
    const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:128*1024*1024});
    if(!ole){assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);}
    obj[e.name]=b;
  }
  return obj;
};
const p=S+'/EXP759/replay_original_configurations.cjs';
let source=fs.readFileSync(p,'utf8');
const oldStep="vm.compileFunction(src,['require','__dirname'])";
const step="vm.compileFunction(src,['require','__dirname','Wanted'])";
assert.equal(source.split(oldStep).length,2);
const put=`   const ext=[...Replay.objects.values()].filter(o=>o.class==='moExtObject_c');`;
const add=`
   for(const [d,i,code,at,tag,doc] of relevant){
     if(Wanted.bindings[i]!==cfg)continue;
     const cls=Replay.classes.get(doc&0x7fff),fr=Replay.classes.get(tag&0x7fff);
     const handles=[b.readUInt16LE(at+4),b.readUInt16LE(at+6)];
     const H=handles.map(x=>Replay.objects.get(x)?.class??null);
     const literal=[...Replay.objects.values()].filter(o=>o.class==='moExtObject_c'&&o.h?.length===2);
     const sameHandles=literal.filter(o=>o.h.every((h,j)=>(h.ref??h.index)===handles[j])).map(o=>[o.at,o.end]);
     const before=Replay.next===b.readUInt32LE(0);
     const inheritedCheck=[before,observedNodes,nodeClass,compClass];
     const shifts=[-4,-2,2,4].map(j=>Replay.classes.get(b.readUInt16LE(at+2+j)&0x7fff)?.name==='moExtObject_c');
     const probe={d,cfg,i,at,scopeEnds:Replay.p===q.length&&!err,
        extClass:cls?.name??null,frClass:fr?.name??null,handleClasses:H,
        handleDistinct:handles[0]!==handles[1],inheritedCheck,sameHandles,shifts,classes:[doc&0x7fff,tag&0x7fff],handleIndices:handles};
     process.stdout.write(JSON.stringify(probe)+'\\n');
   }
`;
source=source.replace(oldStep,`{
 const key=${JSON.stringify(put)};
 if(src.split(key).length!==2)throw Error('ordinary parser insertion changed');
 src=src.replace(key,${JSON.stringify(add)}+key);
}
`+step);
source=source.replace("if(!Replay.staticChecks&&!Replay.objects.has(slot))readLaterNamedFaces(Replay,slot);",
                      "if(slot<0x8000&&!Replay.staticChecks&&!Replay.objects.has(slot))readLaterNamedFaces(Replay,slot);");
source=source.replace("(createRequire(path),p.dirname(path));","(createRequire(path),p.dirname(path),Wanted);");
const silent=console.log;console.log=()=>{};
process.argv=[process.argv[0],p,ROOT,R,WANTED+'.rows','9000'];
try{vm.compileFunction(source,['require','__dirname','Wanted'],{filename:p})(createRequire(p),path.dirname(p),wanted);}
finally{console.log=silent;}
