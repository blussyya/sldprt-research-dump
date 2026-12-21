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
    const supported={CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
      PLANE:['pvec','normal','x_axis'],CYLINDER:['pvec','axis','x_axis','radius']};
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
    const atom=n=>n?[n.index,n.name]:null;
    const fieldBytes=(n,k)=>{const a=field(n,k);return bytes.subarray(a.start,a.end);};
    const multi=(n,k)=>{
      const a=field(n,k), ba=fieldBytes(n,k);
      assert(a.kind==='p');let at=0;const r=[];
      while(at<ba.length){
        const w=ba.readInt16BE(at);at+=2;
        if(w>0)r.push(w-1);
        else {const x=ba.readInt16BE(at);at+=2;assert(w<0&&x>0);r.push(x*32767-w-1);}
      }
      assert.deepEqual(r,n.values[k]);return r.map(i=>N.get(i));
    };
    result.edgeDetails=edges.filter(e=>ref(e,'curve')?.name==='INTERSECTION').map(e=>{
      const f=ptr(e,'fin'),m=ptr(f,'other'),c=ptr(e,'curve');
      assert(f.name==='FIN'&&m.name==='FIN'&&f!==m&&ptr(m,'other')===f&&c.name==='INTERSECTION'&&ptr(c,'owner')===e);
      assert.deepEqual([f.values.sense,m.values.sense].sort(),['+','-']);
      const peers=[f,m].map(n=>{
        assert(ptr(n,'edge')===e&&ptr(n,'curve')===undefined&&n.values.curve===0);
        const l=ptr(n,'loop'),F=ptr(l,'face'),S=ptr(F,'shell'),V=ptr(S,'region');
        assert(l.name==='LOOP'&&F.name==='FACE'&&S.name==='SHELL'&&V.name==='REGION'&&ptr(V,'body')===B);
        const st=ptr(l,'fin'),seen=new Set();let q=st;
        while(!seen.has(q.index)){assert(q.name==='FIN'&&ptr(q,'loop')===l);seen.add(q.index);
          const nx=ptr(q,'forward');assert(ptr(nx,'backward')===q);q=nx;}
        assert(q===st&&seen.has(n.index));
        const v=ptr(n,'vertex'),p=v&&ptr(v,'point');
        if(v)assert(v.name==='VERTEX'&&p.name==='POINT'&&ptr(v,'owner')===B&&ptr(p,'owner')===v);
        return {fin:n.index,face:F.index,surface:geom(ptr(F,'surface')),v:atom(v),p:atom(p),point:p?fieldBytes(p,'pvec').toString('hex'):null};
      });
      const surfaces=multi(c,'surface').map(geom),chart=ptr(c,'chart');
      const limits=['start','end'].map(k=>{
        const n=ptr(c,k);assert(n?.name==='LIMIT');
        return {id:n.index,tag:n.values.type,span:fieldBytes(n,'hvec').length,coord:fieldBytes(n,'hvec').toString('hex')};
      });
      return {edge:e.index,curve:c.index,sense:c.values.sense,surfaces,peers,chart:atom(chart),chartWords:fieldBytes(chart,'hvec').toString('hex'),nChart:chart.values.chart_count,limits};
    });
    assert(result.edgeDetails.length===2);
 }
}
assert.equal(rows.size,0);
console.log(JSON.stringify(out));
