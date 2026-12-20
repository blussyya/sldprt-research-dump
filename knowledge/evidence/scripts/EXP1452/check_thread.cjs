'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const M=require(R+'/src/container/modern'), G=require(R+'/src/geom/eval');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=x=>createHash('sha256').update(x).digest('hex');
const wanted='14f9214bb0e514997bb16493af1d865d429e7288ca3e7c3d2044fde34e95c470';
const raw=fs.readdirSync(ROOT,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).map(x=>fs.readFileSync(path.join(ROOT,x))).find(x=>sha(x)===wanted);
assert(raw);
const entry=M.readDirectory(raw)[9];
assert.equal(entry.name,'Contents/Config-0-ResolvedFeatures');
const b=z.inflateRawSync(raw.subarray(entry.dataStart,entry.dataStart+entry.compSize),{maxOutputLength:entry.size});
assert.equal(M.crc32(b),entry.crc);
const a=177740,end=178130;
assert.equal(b.subarray(a,a+21).toString('hex'),'ffff01000f006d6f43546872656164446174615f63');
const v=k=>b.readDoubleLE(a+k), point=(k,shift=0)=>[0,8,16].map(i=>v(k+shift+i));
assert.equal(v(42),v(287));
const dim=178602;
assert(b.subarray(dim,dim+8).equals(Buffer.from([255,254,255,2,68,0,49,0])));
assert.equal(v(42),b.readDoubleLE(dim+30));
const [p,q,c,c1]=[70,94,118,142].map(i=>point(i));
assert.deepEqual(c,c1);
const bar=1e-9;
assert(Math.abs(G.dist(p,q)-v(62))<bar);
const archive=L.archive(raw),allowed=/^(?:Contents\/)?Config-0-(?:Partition|FeatureBodies\/LocalBodies)$/;
const scoped={...archive,names:archive.names.filter(n=>allowed.test(n)),read(n){assert(allowed.test(n));return archive.read(n);}};
const model=L.graphSections(L.sourceRows(scoped,{ids:[0]},false).get(0),'native').M;
function matches(radius,start,end,axisPoint){
 return model.faces.flatMap(f=>{
  if(f.surface.type!=='cylinder'||Math.abs(f.surface.r-radius)>bar)return [];
  const edges=[...new Set(f.loops.flatMap(l=>l.coedges.map(e=>e.edge)))].map(id=>model.edges.get(id));
  if(edges.length!==2||edges.some(e=>e.curve.type!=='circle'))return [];
  const rims=[start,end].map(p=>edges.filter(e=>{
   const d=G.sub(p,e.curve.c);
   return Math.abs(G.norm(d)-e.curve.r)<=bar&&Math.abs(G.dot(d,e.curve.n))<=bar;
  }));
  if(rims.some(r=>r.length!==1)||rims[0][0]===rims[1][0]||G.dist(rims[0][0].curve.c,axisPoint)>bar)return [];
  return [[f.id,...rims.map(r=>r[0].id)]];
 });
}
const hit=matches(v(190),p,q,c);
assert.deepEqual(hit,[[1875,1861,1862]]);
assert.equal(matches(v(190)+1e-6,p,q,c).length,0);
for(const d of [-4,-2,2,4])
 assert.equal(matches(v(190),point(70,d),point(94,d),point(118,d)).length,0);
process.stdout.write(JSON.stringify({file:sha(raw),stream:9,record:a,nextRelease:end,spanAt:a+62,radiusAt:a+190,pointOffsets:[70,94,118,142].map(i=>a+i),d1CopiesAndNamedValue:[a+42,a+287,dim+30],spanMetres:v(62),radiusMetres:v(190),faceAndRims:hit},null,2)+'\n');
