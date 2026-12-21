'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,scope]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const rows=new Map(JSON.parse(fs.readFileSync(scope)).map(r=>[r.h,r]));
const countsOf=(rows,key)=>Object.fromEntries([...new Set(rows.map(key))].sort().map(k=>[k,rows.filter(o=>key(o)===k).length]));
const out=[];
for(const [group,root] of [['original',ORI],['net',NET]]){
 for(const file of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,file)),h=sha(raw),scope=rows.get(h);
    if(!scope||scope.group!==group)continue;
    rows.delete(h);
    const A=L.archive(raw),cfg=scope.sel.selected;
    assert.equal(+A.code,scope.code);
    const names=A.names.filter(n=>{const a=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);return a&&Number(a[1]??0)===cfg;});
    const result={h,group,code:scope.code,config:cfg,previous:scope.counts};
    out.push(result);
    if(names.length!==1){result.status='primaryStreamNotUnique';continue;}
    const stream=A.read(names[0]),p=P.sections(stream,0,codec);
    if(p.error||p.out?.[0]?.kind!=='partition'){result.status='unsupportedPrimaryFrame';continue;}
    const bytes=Buffer.from(p.out[0].body),G=X.parse(bytes,true);
    if(G.error||!G.terminated||G.total!==G.consumed||G.header.littleEndian){result.status='unsupportedNativeTransmit';continue;}
    const member=L.bodies(G).filter(b=>b.member===1&&b.type==='solid');
    if(member.length!==1){result.status='notOneExplicitSolid';continue;}
    const N=new Map(G.nodes.map(n=>[n.index,n])),B=N.get(member[0].ptr);
    const ref=(n,k)=>N.get(n?.values[k]);
    const bodyOf=(n)=>{const sh=ref(n,'shell');return ref(ref(sh,'region'),'body')??ref(sh,'body');};
    const faces=G.nodes.filter(i=>i.name==='FACE'&&bodyOf(i)===B);
    const edges=G.nodes.filter(i=>i.name==='EDGE'&&ref(i,'owner')===B);
    const vertices=G.nodes.filter(i=>i.name==='VERTEX'&&ref(i,'owner')===B);
    if(faces.length!==scope.counts[1]||edges.length!==scope.counts[2]||vertices.length!==scope.counts[3]){
      result.status='literalRostersDiffer';continue;
    }
    result.status='boundedNativeRoster';
    result.body=B.index;
    result.faces=countsOf(faces,x=>ref(x,'surface')?.name??'NO SURFACE');
    result.edges=countsOf(edges,x=>ref(x,'curve')?.name??'NO CURVE');
    result.expanded=sha(bytes);result.stream=sha(stream);
    result.vertexless=vertices.length===0;
    const supported={CIRCLE:['centre','normal','x_axis','radius'],ELLIPSE:['centre','normal','x_axis','major_radius','minor_radius'],
      PLANE:['pvec','normal','x_axis'],CYLINDER:['pvec','axis','x_axis','radius'],CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
      TORUS:['centre','axis','x_axis','major_radius','minor_radius'],SPHERE:['centre','axis','x_axis','radius']};
    const spans=new Map(G.spans.filter(q=>q.node!==undefined).map(q=>[q.node+':'+q.label,q]));
    const available=(n,k)=>n.values[k]!==undefined;
    const saved=(n,k,length)=>{const a=spans.get(n.index+':'+n.name+'.'+k);
      assert(a&&a.start>=n.start&&a.end<=n.end&&a.end-a.start===8*length);
      return Array.from({length},(_,i)=>bytes.subarray(a.start+i*8,a.start+(i+1)*8).toString('hex'));
    };
    const describe=n=>n?{id:n.index,type:n.name,available:Object.keys(n.values),vals:Object.fromEntries((supported[n.name]??[]).filter(k=>available(n,k)).map(k=>[k,saved(n,k,Array.isArray(n.values[k])?n.values[k].length:1)]))}:null;
    const targets=new Set(['1c9e2d95','eeb0d04f']);
    if(targets.has(h.slice(0,8))){
      result.edgeDetails=edges.map(e=>{
        const f=ref(e,'fin'),o=ref(f,'other'),curve=ref(e,'curve');
        assert(f?.name==='FIN'&&o?.name==='FIN'&&f!==o&&ref(o,'other')===f&&ref(f,'edge')===e&&ref(o,'edge')===e);
        assert(curve&&ref(curve,'owner')===e&&f.values.sense!==o.values.sense);
        const list=[f,o].map(n=>{
          const l=ref(n,'loop'),face=ref(l,'face'),surf=ref(face,'surface'),v=ref(n,'vertex'),q=ref(v,'point');
          assert(l?.name==='LOOP'&&face?.name==='FACE'&&surf&&bodyOf(face)===B);
          assert(!ref(n,'curve')&&n.values.curve===0);
          if(v)assert(v.name==='VERTEX'&&q?.name==='POINT'&&ref(v,'owner')===B&&ref(q,'owner')===v);
          let j=ref(l,'fin'),walk=new Set();
          while(j&&!walk.has(j.index)){assert(ref(j,'loop')===l&&ref(ref(j,'forward'),'backward')===j);walk.add(j.index);j=ref(j,'forward');}
          assert(j===ref(l,'fin')&&walk.has(n.index));
          return {fin:n.index,loop:l.index,face:face.index,surfaceOwner:surf.values.owner,surface:describe(surf),vertex:v?.index,point:q?saved(q,'pvec',3):null,sense:n.values.sense};
        });
        return {e:e.index,curve:describe(curve),list,sense:curve.values.sense};});
    }

 }
}
assert.equal(rows.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
