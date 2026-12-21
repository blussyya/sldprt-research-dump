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
    const supported={CIRCLE:['centre','normal','x_axis','radius'],ELLIPSE:['centre','axis','x_axis','major','minor'],
      PLANE:['pvec','normal','x_axis'],CYLINDER:['pvec','axis','x_axis','radius'],CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
      TORUS:['centre','axis','x_axis','major_radius','minor_radius'],SPHERE:['centre','axis','x_axis','radius']};
    const S0=new Map(G.spans.filter(o=>o.node!==undefined).map(o=>[o.node+':'+o.label,o]));
    const field=(n,k)=>{const o=S0.get(n.index+':'+n.name+'.'+k);assert(o&&o.start>=n.start&&o.end<=n.end);return o;};
    const ptr=(n,k)=>{
      const o=field(n,k),a=bytes.readInt16BE(o.start);
      assert(o.kind==='p'&&((a>0&&o.end-o.start===2)||(a<0&&o.end-o.start===4)));
      const v=a>0?a-1:bytes.readInt16BE(o.start+2)*32767-a-1;
      assert(v===n.values[k]);return N.get(v);
    };
    function geom(n){
      assert(n&&supported[n.name]);
      return {id:n.index,type:n.name,words:Object.fromEntries(supported[n.name].map(k=>{
        const z=field(n,k);assert(z.kind==='v'||z.kind==='f');
        return [k,bytes.subarray(z.start,z.end).toString('hex')];
      }))};
    }
    result.edgeDetails=edges.map(e=>{
      const f=ptr(e,'fin'),m=ptr(f,'other'),cr=ptr(e,'curve');
      assert(f.name==='FIN'&&m.name==='FIN'&&f!==m&&ptr(m,'other')===f&&cr.name==='CIRCLE'&&ptr(cr,'owner')===e);
      assert.deepEqual([f.values.sense,m.values.sense].sort(),['+','-']);
      const peers=[f,m].map(n=>{
        assert(ptr(n,'edge')===e&&ptr(n,'forward')===n&&ptr(n,'backward')===n);
        assert(ptr(n,'vertex')===undefined&&n.values.vertex===0&&ptr(n,'curve')===undefined&&n.values.curve===0);
        const l=ptr(n,'loop'),F=ptr(l,'face'),S=ptr(F,'shell'),V=ptr(S,'region');
        assert(l.name==='LOOP'&&ptr(l,'fin')===n&&F.name==='FACE'&&S.name==='SHELL'&&V.name==='REGION'&&ptr(V,'body')===B);
        return {fin:n.index,face:F.index,surface:geom(ptr(F,'surface'))};
      });
      return {edge:e.index,ring:geom(cr),peers};
    });
 }
}
assert.equal(rows.size,0);
console.log(JSON.stringify(out));
