'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ORIG,NET,ROSTER]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),D=require(R+'/src/container/blast');
const sha=b=>createHash('sha256').update(b).digest('hex');
const C={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},
         inflateRaw:z.inflateRawSync};
const wanted=JSON.parse(fs.readFileSync(ROSTER)).rows.filter(r=>r.code<=3400);
assert.equal(wanted.length,14);
const found=[];
const known={ab35db15:'Default','77b81e1c':'Config-0-Body','3a1007ea':null};
function payloads(raw,A,q){
  const out=[], sel=q.sel.selected;
  if(sel===null){
    assert(M.isOLE2(raw));
    const source=known[q.h.slice(0,8)], ent=O.read(raw);
    assert(source!==undefined);
    const safe=ent.entries.filter(e=>e.type===2&&/^(?:Config-[0-9]+-Body|Default|Config-0|Definition)$/i.test(e.name));
    const meta=[];
    for(const e of safe){
      const b=Buffer.from(ent.stream(e));
      meta.push([e.name,b.length,sha(b),b.indexOf(Buffer.from(P.GUID))>=0]);
      if(e.name!==source)continue;
      assert(b.readUInt32LE(0)===b.length-4);
      let xt,enc,used;
      if(/^Config-/.test(source)){
        const p=D.blast(b.subarray(4),{maxOutput:128<<20});
        assert.equal(p.consumed,b.length-4);xt=Buffer.from(p.data);used=p.consumed;enc='implode';
        assert(xt.subarray(0,4).equals(Buffer.from([80,83,0,0])));
      }else{
        xt=b.subarray(4);used=b.length-4;enc='bare';
        assert(xt[0]===66&&/^: TRANSMIT FILE/.test(xt.subarray(5,20).toString('ascii')));
      }
      out.push({source,enc,xt,streamDigest:sha(b),used,slot:ent.entries.indexOf(e)});
    }
    assert(out.length===(source?1:0));
    return {out,meta,primary:null};
  }
  const names=A.names.filter(n=>new RegExp('^(?:Contents/)?'+(sel===0?'(?:Config-0-)?':'Config-'+sel+'-')+'Partition$','i').test(n));
  assert.equal(names.length,1);const [n]=names;
  const stream=A.read(n),parts=P.sections(stream,0,C);
  assert(!parts.error&&parts.out[0].kind==='partition');
  out.push({source:n,enc:'partition',xt:Buffer.from(parts.out[0].body),streamDigest:sha(stream),used:stream.readUInt32LE(0)+4});
  const locals=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+sel+'-FeatureBodies/LocalBodies$','i').test(n));
  return {out,meta:[],primary:{partitions:parts.out.map(a=>a.kind),localBodies:locals.length}};
}
function audit(w,q){
 const g=X.parse(w.xt,true);
 assert(g.terminated&&!g.error&&g.consumed===g.total);
 const b=g.nodes.filter(n=>n.type===12),seats=new Set(b.map(n=>n.index)),N=new Map(g.nodes.map(n=>[n.index,n]));
 const F=g.nodes.filter(n=>n.type===14), E=g.nodes.filter(n=>n.type===16),V=g.nodes.filter(n=>n.type===18);
 const spans=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const counts={}, miss=[], finOnly=[];
 const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
 function pointer(n,k) {
   const s=spans.get(n.index+':'+n.name+'.'+k);
   if(!s||s.end===s.start)return [null,'omitted'];
   assert.equal(s.kind,'p');
   const v=w.xt.readInt16LE(s.start),r=w.xt.readInt16BE(s.start),le=g.header.littleEndian;
   const p=le?v:r;
   const read=i=>le?w.xt.readInt16LE(i):w.xt.readInt16BE(i);
   assert(p!==0&&s.end-s.start===(p>0?2:4));
   const k0=p>0?p-1:read(s.start+2)*32767-p-1;
   assert.equal(n.values[k],k0);
   return [k0,k0===0?'literalNull':N.get(k0)?.name??'unresolved',s.start,s.end];
 }
 for(const u of g.unresolved){
   const n=N.get(u.from),v=pointer(n,u.field);
   assert(v[0]===u.target&&v[1]==='unresolved');
   miss.push([n.name,n.index,u.field,...v]);
 }
 for(const e of E){
   const p=pointer(e,'curve');bump('EDGE.curve:'+p[1]);
   if(p[1]==='literalNull'){
      const n=N.get(e.values.fin),r=N.get(n?.values.other);
      const ok=n?.type===17&&r?.type===17&&r.values.other===n.index&&n.values.edge===e.index&&r.values.edge===e.index;
      bump('null EDGE reciprocal FIN:'+ok);
      if(ok){
        const pair=[];
        for(const f of [n,r]){
           const p=pointer(f,'curve'), t=N.get(p[0]);
           const l=N.get(pointer(f,'loop')[0]),a=l?.type===15?N.get(pointer(l,'face')[0]):null;
           bump('null EDGE FIN.curve:'+p[1]+(a?.type===14?':ownLoop':':noLoop'));
           if(t?.type!==133||a?.type!==14)continue;
           assert.equal(pointer(t,'owner')[0],f.index);
           const basis=N.get(pointer(t,'basis_curve')[0]),carrier=N.get(pointer(a,'surface')[0]);
           if(basis?.type!==137||!carrier)continue;
           const surface=pointer(basis,'surface'), bs=N.get(pointer(basis,'b_curve')[0]);
           assert(bs?.type===134);
           const nu=N.get(pointer(bs,'nurbs')[0]);assert(nu?.type===136);
           const ctrl=N.get(pointer(nu,'bspline_vertices')[0]),knots=N.get(pointer(nu,'knots')[0]),mult=N.get(pointer(nu,'knot_mult')[0]);
           assert(ctrl?.type===45&&knots?.type===128&&mult?.type===127);
           assert(nu.values.n_vertices*nu.values.vertex_dim===ctrl.length&&nu.values.n_knots===knots.length&&knots.length===mult.length);
           const slot=[f.index,t.index,basis.index,bs.index,nu.index,ctrl.index,knots.index,mult.index,a.index,carrier.name,carrier.index,surface[0]===carrier.index];
           pair.push(slot);
           bump('null EDGE exact SP_CURVE own FACE support:'+slot.at(-1));
        }
        if(pair.length===2)finOnly.push([e.index,pair]);
      }
   }
 }
 for(const f of F)bump('FACE.surface:'+pointer(f,'surface')[1]);
 for(const v of V)bump('VERTEX.point:'+pointer(v,'point')[1]);
 assert.equal(q.native?.bodies,b.length); assert.equal(q.native?.faces,F.length);
 const bodyHeads=b.map(n=>[n.index,Object.fromEntries(['next','previous','region','shell','surface','curve','point','edge','vertex'].map(k=>[k,pointer(n,k)]))]);
 const rootNodes=g.nodes.filter(n=>n.type===101).map(n=>[n.index,pointer(n,'body')]);
 return {source:w.source,encoding:w.enc,bodyCount:b.length,faceCount:F.length,edgeCount:E.length,vertexCount:V.length,
         streamDigest:w.streamDigest,expandedDigest:sha(w.xt),used:w.used,bytes:w.xt.length,slot:w.slot??null,
         schema:g.header.schema,unresolved:miss,counts,bodyHeads,rootNodes,finOnly};
}
for(const [group,root] of [['original',ORIG],['net',NET]]){
 const W=new Map(wanted.filter(a=>a.group===group).map(a=>[a.h,a]));
 for(const f of fs.readdirSync(root,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(f))continue;
   const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),q=W.get(h);
   if(!q)continue;W.delete(h);
   const A=L.archive(raw);assert(A.code===q.code);
   const s=payloads(raw,A,q);
   found.push({h,code:q.code,group,selection:q.sel,primary:s.primary,scope:s.meta,frames:s.out.map(w=>audit(w,q))});
 }
 assert.equal(W.size,0);
}
console.log(JSON.stringify(found.sort((a,b)=>a.h.localeCompare(b.h))));
