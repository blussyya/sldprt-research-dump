const support=new Map();
for(const p of JSON.parse(fs.readFileSync(process.env.ROSTER)).sources){
 if(p.reason!=='finiteOrientedHalfCylinder')continue;
 const a=support.get(p.h)??[];a.push(p);support.set(p.h,a);
}
assert.equal(support.size,23);
const targets=new Map([['3e3d3ac9',[258]],['511a14e8',[138,42]],['7e0ff748',[101,201]]]);
for(const k of support.keys())if(!targets.has(k.slice(0,8)))support.delete(k);
assert(support.size===3);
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
 if(targets.has(h.slice(0,8))){
    assert.deepEqual(misses,targets.get(h.slice(0,8)));
    const edges=g.nodes.filter(e=>e.name==='EDGE'&&read(e,'owner')===body);
    const vertices=g.nodes.filter(v=>v.name==='VERTEX'&&read(v,'owner')===body);
    const seenE=new Map(),seenV=new Set(),seenF=new Set(),seenL=new Set(),counts={},failures=[];
    function raw(n, keys){
       const ans={id:n.index,type:n.name,sense:n.values.sense??null};
       for(const k of keys){
          const s=S0.get(n.index+':'+n.name+'.'+k);
          assert(s&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===(k==='radius'?8:24));
          ans[k]=bytes.subarray(s.start,s.end).toString('hex');
       }
       return ans;
    }
    const fac=[];
    for(const f of F){
       const geom=read(f,'surface');
       const loops=route(read(f,'loop'),'loop','next',x=>x.name==='LOOP'&&read(x,'face')===f);
       assert(loops.length>0);
       const records=[];
       for(const l of loops){
          assert(!seenL.has(l.index));seenL.add(l.index);
          const first=read(l,'fin');let fin=first;const local=new Set(), uses=[];
          while(fin&&!local.has(fin.index)){
             local.add(fin.index);assert(!seenF.has(fin.index));seenF.add(fin.index);
             assert(fin.name==='FIN'&&read(fin,'loop')===l&&!read(fin,'curve'));
             const e=read(fin,'edge'),o=read(fin,'other'),next=read(fin,'forward'), c=read(e,'curve');
             assert(e?.name==='EDGE'&&read(e,'owner')===body&&o?.name==='FIN'&&read(o,'edge')===e&&read(o,'other')===fin&&o.values.sense!==fin.values.sense);
             assert([fin,o].includes(read(e,'fin'))&&['+','-'].every(s=>[fin.values.sense,o.values.sense].includes(s)));
             assert(next?.name==='FIN'&&read(next,'backward')===fin);
             function point(u){
                const v=read(u,'vertex');if(!v)return null;
                const P=read(v,'point');
                assert(v.name==='VERTEX'&&read(v,'owner')===body&&P?.name==='POINT'&&read(P,'owner')===v);
                seenV.add(v.index);return raw(P,['pvec']);
             }
             assert(read(read(next,'other'),'vertex')===read(fin,'vertex'));
             seenE.set(e.index,(seenE.get(e.index)??0)+1);
             uses.push({fin:fin.index,edge:e.index,sense:fin.values.sense,peer:read(read(o,'loop'),'face').index,
                start:point(o),end:point(fin),curve:c&&raw(c,({LINE:['pvec','direction'],CIRCLE:['centre','normal','x_axis','radius']})[c.name]??[])});
             fin=next;
          }
          assert(fin===first);records.push({loop:l.index,uses});
       }
       fac.push({face:f.index,sense:f.values.sense,carrier:raw(geom,geom.name==='PLANE'?['pvec','normal','x_axis']:['pvec','axis','x_axis','radius']),records});
    }
    assert(edges.length===seenE.size&&edges.every(e=>seenE.get(e.index)===2));
    assert(vertices.length===seenV.size&&vertices.every(v=>seenV.has(v.index)));
    anatomy={fac,edges:edges.length,vertices:vertices.length,loops:seenL.size,fins:seenF.size};
 }
 ans.push({h,config:c,code:q.code,frame,body:mb.ptr,priorInventory:accepted.has(h),faceCount:F.length,types,
     halfCylinderFaces:covered.map(x=>x.face).sort((a,b)=>a-b),otherCylinderFaces:misses,
     rawRegionRoutesComplete:solidAndVoid&&JSON.stringify(fids)===JSON.stringify(flattened('back'))&&JSON.stringify(fids)===JSON.stringify(flattened('front')),
     solidAndVoid,anatomy,localsAdmitted:q.localKeptFaces,regions:shellRoutes.map(x=>[x.region,x.regionType,x.shell,x.back.length,x.front.length,x.bodyPointer])});
}
assert(support.size===0);
console.log(JSON.stringify(ans.sort((a,b)=>a.faceCount-b.faceCount||a.h.localeCompare(b.h))));
