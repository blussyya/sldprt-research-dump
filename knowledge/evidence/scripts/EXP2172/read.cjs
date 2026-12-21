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
      TORUS:['centre','pvec','axis','x_axis','major_radius','minor_radius'],SPHERE:['centre','pvec','axis','x_axis','radius']};
    const spans=new Map(G.spans.filter(q=>q.node!==undefined).map(q=>[q.node+':'+q.label,q]));
    const available=(n,k)=>n.values[k]!==undefined;
    const saved=(n,k,length)=>{const a=spans.get(n.index+':'+n.name+'.'+k);
      assert(a&&a.start>=n.start&&a.end<=n.end&&a.end-a.start===8*length);
      return Array.from({length},(_,i)=>bytes.subarray(a.start+i*8,a.start+(i+1)*8).toString('hex'));
    };
    const describe=n=>n?{id:n.index,type:n.name,available:Object.keys(n.values),vals:Object.fromEntries((supported[n.name]??[]).filter(k=>available(n,k)).map(k=>[k,saved(n,k,Array.isArray(n.values[k])?n.values[k].length:1)]))}:null;
    const physicalSense=n=>{
       const a=spans.get(n.index+':'+n.name+'.sense');
       assert(a&&a.end-a.start===1&&a.start>=n.start&&a.end<=n.end);
       const k=String.fromCharCode(bytes[a.start]);
       assert(['+','-'].includes(k)&&k===n.values.sense);return k;
    };
    function rawCheck(n,k){
      if(!n)return;
      const name=n.index+':'+n.name+'.'+k,a=spans.get(name);
      if(!a){assert(!Object.hasOwn(n.values,k));return;}
      assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
      const w=bytes.readInt16BE(a.start);
      assert((w>0&&a.end-a.start===2)||(w<0&&a.end-a.start===4));
      const u=w>0?w-1:bytes.readInt16BE(a.start+2)*32767-w-1;
      assert(u===n.values[k]);
    }
    result.rims=[];
    for(const e of edges){
      const c=ref(e,'curve');
      if(c?.name!=='ELLIPSE')continue;
      const f=ref(e,'fin'), o=ref(f,'other');
      const C={edge:e.index,ellipse:c.index,edgeSaved:e.values.node_id,ellipseSaved:c.values.node_id};
      result.rims.push(C);
      if(ref(c,'owner')!==e||f?.name!=='FIN'||o?.name!=='FIN'||f===o||ref(o,'other')!==f||
         ref(f,'edge')!==e||ref(o,'edge')!==e||f.values.sense===o.values.sense){
          C.status='reciprocalEdgeGuard';continue;
      }
      if([f,o].some(x=>!x.values.vertex||x.values.curve)||f.values.vertex===o.values.vertex){
        C.status='noDistinctOwnFinPointsOrSeparateFinCurve';continue;
      }
      const uses=[];
      for(const fin of [f,o]){
        const l=ref(fin,'loop'),face=ref(l,'face'),surf=ref(face,'surface');
        if(l?.name!=='LOOP'||face?.name!=='FACE'||bodyOf(face)!==B||!surf)continue;
        const V=ref(fin,'vertex'),P0=ref(V,'point');
        if(V?.name!=='VERTEX'||ref(V,'owner')!==B||P0?.name!=='POINT'||ref(P0,'owner')!==V)continue;
        let k=ref(l,'fin'),walk=new Set();
        while(k&&!walk.has(k.index)){
          const fw=ref(k,'forward');
          if(ref(k,'loop')!==l||ref(fw,'backward')!==k)break;
          walk.add(k.index);k=fw;
        }
        if(k!==ref(l,'fin')||!walk.has(fin.index))continue;
        if(ref(ref(ref(fin,'forward'),'other'),'vertex')!==V)continue;
        const front=ref(face,'front_shell'),fr=ref(front,'region');
        if((ref(fr,'body')??ref(front,'body'))!==B)continue;
        let j=ref(face,'loop'),seen=new Set();
        while(j&&!seen.has(j.index)){if(ref(j,'face')!==face)break;seen.add(j.index);j=ref(j,'next');}
        if(j||!seen.has(l.index))continue;
        uses.push({fin:fin.index,loop:l.index,face:face.index,faceSense:face.values.sense,owner:surf.values.owner,finSense:physicalSense(fin),vertex:V.index,point:saved(P0,'pvec',3),
                   surface:describe(surf)});
      }
      if(uses.length!==2||uses[0].face===uses[1].face){C.status='noTwoDistinctSingletonOwnedLoops';continue;}
      for(const k of ['curve','owner','fin'])rawCheck(e,k);
      rawCheck(c,'owner');
      for(const n of [f,o]){
        for(const k of ['edge','other','loop','vertex','curve','forward'])rawCheck(n,k);
        const l=ref(n,'loop'),F=ref(l,'face'),V=ref(n,'vertex'),P0=ref(V,'point');
        for(const k of ['face','fin'])rawCheck(l,k);
        for(const k of ['surface','shell','front_shell'])rawCheck(F,k);
        for(const k of ['owner','point'])rawCheck(V,k);
        rawCheck(P0,'owner');
      }
      C.status='joined';C.uses=uses;C.source=describe(c);C.curveSense=physicalSense(c);
    }

 }
}
assert.equal(rows.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
