const support=new Map();
for(const p of JSON.parse(fs.readFileSync(process.env.ROSTER)).sources){
 if(p.reason!=='finiteOrientedHalfCylinder')continue;
 const a=support.get(p.h)??[];a.push(p);support.set(p.h,a);
}
assert.equal(support.size,23);
const accepted=new Set(JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json')).solids.map(x=>x.fileSHA256));
const ans=[];
for(const file of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(NET,file)),h=hash(raw),covered=support.get(h);
 if(!covered)continue;
 support.delete(h);
 const q=proof.get(h),A=L.archive(raw),c=q.sel.selected;
 assert(q.group==='net'&&c!==null&&covered.every(x=>x.config===c));
 const names=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+c+'-Partition$','i').test(n));
 assert.equal(names.length,1);
 const sb=A.read(names[0]), z=require('node:zlib'), p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error);
 const [j,...other]=p.out.filter(x=>x.kind==='partition');assert(j&&!other.length);
 const bytes=Buffer.from(j.body),g=X.parse(bytes,true),frame=hash(bytes);
 assert(covered.every(x=>x.frame===frame));
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 const [mb,...others]=L.bodies(g);assert(mb?.type==='solid'&&mb.member===1&&!others.length);
 const N=new Map(g.nodes.map(x=>[x.index,x])),body=N.get(mb.ptr);
 const S0=new Map(g.spans.filter(a=>a.node!==undefined).map(a=>[a.node+':'+a.label,a]));
 function read(n,k){
    if(!n)return null;
    const s=S0.get(n.index+':'+n.name+'.'+k);
    if(!s){assert(!Object.hasOwn(n.values,k));return null;}
    assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
    const w=bytes.readInt16BE(s.start),v=w>0?w-1:bytes.readInt16BE(s.start+2)*32767-w-1;
    assert(v===n.values[k]&&s.end-s.start===(w>0?2:4));
    assert(v===0||N.has(v));return v===0?null:N.get(v);
 }
 function route(n,k0,k1,scope){
    const d=[];const seen=new Set();let link=n;
    while(link){
       assert(!seen.has(link.index)&&scope(link));seen.add(link.index);d.push(link);link=read(link,k1);
    }
    return d;
 }
 const regions=route(read(body,'region'),'region','next',r=>r.name==='REGION'&&read(r,'body')===body);
 const shellRoutes=[];
 for(const r of regions){
    const sh=route(read(r,'shell'),'shell','next',x=>x.name==='SHELL'&&read(x,'region')===r);
    for(const x of sh){
       const back=route(read(x,'face'),'face','next',y=>y.name==='FACE'&&read(y,'shell')===x);
       const front=route(read(x,'front_face'),'front_face','next_front',y=>y.name==='FACE'&&read(y,'front_shell')===x);
       shellRoutes.push({region:r.index,regionType:r.values.type,shell:x.index,front:front.map(a=>a.index),back:back.map(a=>a.index),bodyPointer:read(x,'body')?.index??null});
    }
 }
 const F=g.nodes.filter(f=>f.name==='FACE'&&read(read(read(f,'shell'),'region'),'body')===body);
 assert(F.length===q.primaryFaces&&F.length===q.explicit.faces);
 assert(covered.every(a=>a.body===mb.ptr&&F.some(f=>f.index===a.face&&read(f,'surface').index===a.surface)));
 const types={};let misses=[];
 for(const f of F){
    const t=read(f,'surface').name;
    types[t]=(types[t]??0)+1;
    if(t==='CYLINDER'&&!covered.some(a=>a.face===f.index))misses.push(f.index);
 }
 const fids=F.map(x=>x.index).sort((a,b)=>a-b);
 const flattened=k=>shellRoutes.flatMap(r=>r[k]).sort((a,b)=>a-b);
 const solidAndVoid=regions.length===2&&regions.some(x=>x.values.type==='S')&&regions.some(x=>x.values.type==='V');
 let anatomy=null;
 if(!misses.length&&!accepted.has(h)){
    assert(h.startsWith('4871e1a1'));
    const edges=g.nodes.filter(e=>e.name==='EDGE'&&read(e,'owner')===body);
    const vertices=g.nodes.filter(v=>v.name==='VERTEX'&&read(v,'owner')===body);
    const planeRaw=new Map(), lineRaw=new Map();
    const seenE=new Map(),seenV=new Set(),seenF=new Set(),seenL=new Set(),counts={},failures=[];
    const U=1n<<1074n;
    function exact(k){
        const w=bytes.readBigUInt64BE(k),e=Number((w>>52n)&2047n),f=w&((1n<<52n)-1n);
        assert(e<2047&&w!==0xc2bc928f996e0000n);
        return (w>>63n?-1n:1n)*(e?((1n<<52n)+f)<<BigInt(e-1):f);
    }
    function vec(n,k){
        const s=S0.get(n.index+':'+n.name+'.'+k);
        assert(s.kind==='v'&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===24);
        return [s.start,s.start+8,s.start+16].map(exact);
    }
    const dot=(a,b)=>a.reduce((w,x,j)=>w+x*b[j],0n);
    const sub=(a,b)=>a.map((x,i)=>x-b[i]);
    function bin2(a,b){
       let k=a.toString(2).length-b.toString(2).length;
       const f=j=>j>=0?a>=b<<BigInt(j):a<<BigInt(-j)>=b;
       if(!f(k))k--;
       assert(f(k)&&!f(k+1));return k;
    }
    for(const f of F){
       const geom=read(f,'surface');
       const loops=route(read(f,'loop'),'loop','next',x=>x.name==='LOOP'&&read(x,'face')===f);
       assert(loops.length>0);
       for(const l of loops){
          assert(!seenL.has(l.index));seenL.add(l.index);
          const first=read(l,'fin');let fin=first;const local=new Set();
          while(fin&&!local.has(fin.index)){
             local.add(fin.index);assert(!seenF.has(fin.index));seenF.add(fin.index);
             assert(fin.name==='FIN'&&read(fin,'loop')===l&&!read(fin,'curve'));
             const e=read(fin,'edge'),o=read(fin,'other'),next=read(fin,'forward');
             assert(e?.name==='EDGE'&&read(e,'owner')===body&&o?.name==='FIN'&&read(o,'edge')===e&&read(o,'other')===fin&&o.values.sense!==fin.values.sense);
             assert([fin,o].includes(read(e,'fin'))&&['+','-'].every(s=>[fin.values.sense,o.values.sense].includes(s)));
             assert(next?.name==='FIN'&&read(next,'backward')===fin);
             const v=read(fin,'vertex'),P=read(v,'point');
             assert(v?.name==='VERTEX'&&read(v,'owner')===body&&P?.name==='POINT'&&read(P,'owner')===v);
             // Each FIN ends at its own vertex; the next FIN starts there.
             assert(read(read(next,'other'),'vertex')===v);
             seenV.add(v.index);seenE.set(e.index,(seenE.get(e.index)??0)+1);
             const W=(n,k)=>{vec(n,k);const a=S0.get(n.index+':'+n.name+'.'+k);return bytes.subarray(a.start,a.end).toString('hex');};
             const C=read(e,'curve');
             if(C?.name==='LINE'){
                const r=lineRaw.get(e.index)??{line:C.index,D:W(C,'direction'),O:W(C,'pvec'),Q:[]};
                r.Q.push([fin.index,fin.values.sense,P.index,W(P,'pvec')]);lineRaw.set(e.index,r);
             }
             if(geom.name==='PLANE'){
                counts.planePointUses=(counts.planePointUses??0)+1;
                const a=vec(geom,'normal'),O=vec(geom,'pvec'),V=vec(P,'pvec'),n=dot(a,a);
                assert(n>0n);const q=dot(sub(V,O),a);
                const words=(n,k)=>{const a=S0.get(n.index+':'+n.name+'.'+k);return bytes.subarray(a.start,a.end).toString('hex');};
                const check=planeRaw.get(f.index)??{surface:geom.index,N:words(geom,'normal'),O:words(geom,'pvec'),X:W(geom,'x_axis'),Q:[]};
                check.Q.push([P.index,words(P,'pvec')]);planeRaw.set(f.index,check);
                if(q)failures.push({face:f.index,loop:l.index,fin:fin.index,edge:e.index,point:P.index,surface:geom.index,
                                     residualSign:q>0n?1:-1,squaredPlaneDistanceBinMetresSquared:bin2(q*q,n*U*U)});
             }
             fin=next;
          }
          assert(fin===first);
       }
    }
    assert(edges.length===seenE.size&&edges.every(e=>seenE.get(e.index)===2));
    assert(vertices.length===seenV.size&&vertices.every(v=>seenV.has(v.index)));
    anatomy={completeReciprocalOwnedEdgeAndVertexRosters:true,edges:edges.length,vertices:vertices.length,loops:seenL.size,fins:seenF.size,counts,failures,planeRaw:[...planeRaw],lineRaw:[...lineRaw]};
 }
 ans.push({h,config:c,code:q.code,frame,body:mb.ptr,priorInventory:accepted.has(h),faceCount:F.length,types,
     halfCylinderFaces:covered.map(x=>x.face).sort((a,b)=>a-b),otherCylinderFaces:misses,
     rawRegionRoutesComplete:solidAndVoid&&JSON.stringify(fids)===JSON.stringify(flattened('back'))&&JSON.stringify(fids)===JSON.stringify(flattened('front')),
     solidAndVoid,anatomy,localsAdmitted:q.localKeptFaces,regions:shellRoutes.map(x=>[x.region,x.regionType,x.shell,x.back.length,x.front.length,x.bodyPointer])});
}
assert(support.size===0);
console.log(JSON.stringify(ans.sort((a,b)=>a.faceCount-b.faceCount||a.h.localeCompare(b.h))));
