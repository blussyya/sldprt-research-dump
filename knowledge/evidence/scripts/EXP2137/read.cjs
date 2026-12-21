'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,MAN]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const roster=new Map(JSON.parse(fs.readFileSync(MAN)).rows.map(r=>[r.h,r])),out=[];
for(const [group,root] of [['original',ORI],['net',NET]]){
 for(const file of fs.readdirSync(root,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
   const raw=fs.readFileSync(path.join(root,file)),h=sha(raw),m=roster.get(h);
   if(!m||m.group!==group)continue;
   roster.delete(h);
   const A=L.archive(raw),cfg=m.sel?.selected;
   assert(m.code===A.code);
   const result={h,group,code:A.code,config:cfg,control:m.control,
                 priorConeNominationCount:m.strictPriorConeNominationCount,status:null};
   out.push(result);
   if(cfg===null||cfg===undefined){result.status='unverifiedSelection';continue;}
   const names=A.names.filter(n=>{const a=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);return a&&Number(a[1]??0)===cfg;});
   if(names.length!==1){result.status='primaryStreamNotUnique';continue;}
   const stream=A.read(names[0]),p=P.sections(stream,0,codec);
   if(p.error||p.out?.[0]?.kind!=='partition'){result.status='unsupportedPrimaryFrame';continue;}
   const bytes=Buffer.from(p.out[0].body),G=X.parse(bytes,true);
   if(G.error||!G.terminated||G.total!==G.consumed||G.header.littleEndian){result.status='unsupportedNativeTransmit';continue;}
   const members=new Set(L.bodies(G).filter(b=>b.member===1&&b.type==='solid').map(x=>x.ptr));
   if(!members.size){result.status='noExplicitNativeSolidMember';continue;}
   const N=new Map(G.nodes.map(z=>[z.index,z])),S=new Map(G.spans.filter(z=>z.node!==undefined).map(z=>[z.node+':'+z.label,z]));
   const span=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
   const stored=(n,k)=>{const s=span(n,k);assert(s&&s.start>=n.start&&s.end<=n.end);return bytes.subarray(s.start,s.end);};
   const word=(n,k)=>stored(n,k).toString('hex');
   const ref=(n,k)=>N.get(n?.values[k]);
   const coneFaces=G.nodes.filter(n=>n.name==='FACE'&&ref(n,'surface')?.name==='CONE');
   const counters={},inc=k=>counters[k]=(counters[k]??0)+1;
   const apex=[];
   for(const f of coneFaces){
      const C=ref(f,'surface'), shell=ref(f,'shell'),reg=ref(shell,'region');
      const B=ref(reg,'body')??ref(shell,'body');
      if(!members.has(B?.index)){inc('coneFacesWithoutMemberPath');continue;}
      const alt=ref(f,'front_shell'),altRegion=ref(alt,'region'),altBody=ref(altRegion,'body')??ref(alt,'body');
      if(alt?.name!=='SHELL'||altBody!==B){inc('coneFacesWithoutBothShells');continue;}
      inc('coneFacesWithBothShells');
      if(ref(C,'owner')!==f){inc('coneFacesWithoutDirectSurfaceOwner');continue;}
      const seen=new Set();
      for(let L0=ref(f,'loop');L0&&!seen.has(L0.index);L0=ref(L0,'next')){
        seen.add(L0.index);
        if(L0.name!=='LOOP'||ref(L0,'face')!==f){inc('unboundLoop');break;}
        const F=ref(L0,'fin');
        if(F?.name!=='FIN'||ref(F,'loop')!==L0||ref(F,'forward')!==F||ref(F,'backward')!==F)continue;
        const E=ref(F,'edge'),G0=ref(F,'other'),CR=ref(E,'curve');
        if(E?.name!=='EDGE'||G0?.name!=='FIN'||F===G0||CR?.name!=='CIRCLE'||ref(E,'owner')!==B||
           ref(CR,'owner')!==E||ref(G0,'edge')!==E||ref(G0,'other')!==F||
           [F,G0].every(n=>ref(E,'fin')!==n))continue;
        if([F,G0].some(n=>n.values.vertex||n.values.curve))continue;
        if(![F,G0].every(n=>['vertex','curve'].every(k=>{
           const w=span(n,k); if(!w)return false; const b=stored(n,k);return b.length===2&&b.readUInt16BE()===1;
        })))continue;
        if(!['+','-'].every(k=>[F.values.sense,G0.values.sense].includes(k)))continue;
        const l2=ref(G0,'loop'),f2=ref(l2,'face'),p2=ref(f2,'surface');
        if(l2?.name!=='LOOP'||f2?.name!=='FACE'||f2===f||ref(l2,'fin')!==G0||ref(G0,'forward')!==G0||ref(G0,'backward')!==G0)continue;
        const sh2=ref(f2,'shell'),g2=ref(sh2,'region');if(sh2?.name!=='SHELL'||ref(g2,'body')!==B)continue;
        const cn=Object.fromEntries(['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'].map(k=>[k,word(C,k)]));
        const cs=Object.fromEntries(['centre','normal','x_axis','radius'].map(k=>[k,word(CR,k)]));
        const pr=(['PLANE','CYLINDER','CONE'].includes(p2?.name))?
          Object.fromEntries((p2.name==='PLANE'?['pvec','normal','x_axis']:p2.name==='CYLINDER'?['pvec','axis','x_axis','radius']:
               ['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']).map(k=>[k,word(p2,k)])):null;
        apex.push({cone:C.index,body:B.index,face:f.index,loop:L0.index,fin:F.index,edge:E.index,circle:CR.index,
                   otherFIN:G0.index,peerFace:f2.index,peer:p2?[p2.index,p2.name]:null,geom:cn,ring:cs,peerGeom:pr});
      }
   }
   result.status='completePrimary';result.stream=sha(stream);result.expanded=sha(bytes);result.counters=counters;result.rings=apex;
 }
}
assert(roster.size===0,JSON.stringify([...roster.keys()]));
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
