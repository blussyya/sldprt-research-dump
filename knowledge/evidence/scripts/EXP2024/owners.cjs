'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,F,SCANS]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),
    P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
    Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const classBytes=Buffer.from([255,255,1,0,18,0,...Buffer.from('faceRadiusObject_c')]);
const release=Buffer.from('ffff000003ffffffff00000000000080bf','hex');
const shift=[-4,-2,2,4], lens=[1,2,3,5,7];
const wanted=new Map();
for(const row of JSON.parse(fs.readFileSync(SCANS)).rows)if(row[6]){
    const a=wanted.get(row[0])??[];a.push(row);wanted.set(row[0],a);
}
const report=[];
for(const file of fs.readdirSync(F,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(p=>p==='not-a-part'||p==='.git'))continue;
    const raw=fs.readFileSync(path.join(F,file)),h=sha(raw),rows=wanted.get(h);
    if(!rows)continue;wanted.delete(h);
    const a=L.archive(raw), ole=a.ole?O.read(raw):null, dir=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    for(const [,save,cfg,rfSlot,at,digest,,prior]of rows){
        const ent=dir[rfSlot];assert(new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(ent?.name));
        const b=ole?Buffer.from(ole.stream(ent)):inflateRawSync(raw.subarray(ent.dataStart,ent.dataStart+ent.compSize),{maxOutputLength:Math.max(1,ent.size)});
        if(!ole)assert(b.length===ent.size&&Z.crc32(b)===ent.crc);
        const src=a.exact('Config-'+cfg+'-Partition')??(cfg===0?a.exact('Partition'):null);
        const row={h,save,cfg,rfSlot,at,digest,checks:[]};report.push(row);
        assert.equal(sha(b),digest);assert(b.subarray(at,at+24).equals(classBytes));
        assert(b.subarray(at+42,at+42+release.length).equals(release));
        const readFrame=p=>{
            if(p<0||p+16>b.length)return null;
            const k=[0,2,4,6].map(q=>b.readUInt16LE(p+q));
            if(k[0]<0x8000||k[0]===0xffff||k[1]||k[2]<0x8000||k[2]===0xffff||!k[3]||k[3]>=0x8000)return null;
            return [k,b.readUInt32LE(p+8),b.readUInt32LE(p+12)];
        };
        const possible=[-96,-90,-68,-62].map(d=>[d,at+d,readFrame(at+d)]).filter(t=>t[2]);
        assert.deepEqual(possible.filter(q=>q[0]===-96||q[0]===-68).map(q=>q[1]),prior);
        if(!src){row.refusal='No unique same numbered ordinary source';continue;}
        assert(/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(src));
        const zs=P.sections(a.read(src),0,{inflate:inflateSync,inflateRaw:inflateRawSync});
        assert(!zs.error);
        const n=zs.out.findIndex(x=>x.kind==='partition');assert(n>=0);
        const bytes=Buffer.from(zs.out[n].body), parsed=X.parse(bytes,true);
        assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
        row.nativeDigest=sha(bytes);
        const stageRows=[], borrowed=[];
        function scan(nodes,stage){
            const M=new Map(nodes.map(v=>[v.index,v])), records=[];
            for(const x of nodes){
                if(x.type!==81)continue;
                const f=M.get(x.values.owner);
                const id=M.get(M.get(x.values.definition)?.values.identifier)?.values.string;
                const k=Array.isArray(id)?id.join(''):id;
                const q=Array.from(M.get(x.values.fields?.[2])?.values?.values??[]);
                if(f?.name!=='FACE'||k!=='FACE_ID_2001'||q[3]!==0||!lens.includes(q.length-4))continue;
                if(!possible.some(([,p,g])=>g[1]===q[1]&&g[2]===(q[2]>>>0)||shift.some(j=>
                    b.readUInt32LE(p+8+j)===q[1]&&b.readUInt32LE(p+12+j)===(q[2]>>>0))))continue;
                const s=[f.values.shell,f.values.front_shell].map(j=>M.get(j));
                const bs=[...new Set(s.filter(v=>v?.name==='SHELL'&&M.get(v.values.body)?.name==='BODY').map(v=>v.values.body))];
                if(bs.length!==1)continue;
                const carrier=M.get(f.values.surface);
                if(carrier?.name==='CYLINDER'&&Number.isFinite(carrier.values.radius)&&carrier.values.radius>0) {
                    for(const [rel,p,g] of possible) if(g[1]===q[1]&&g[2]===(q[2]>>>0)&&q.slice(4).every((v,i)=>v===b.readInt32LE(p+16+4*i))) {
                        const radius=carrier.values.radius, anchors=[];
                        for(let y=p+20;y+8<=at+73;y++)if(b.readDoubleLE(y)===radius)anchors.push(y-at);
                        borrowed.push([stage,rel,anchors]);
                    }
                }
                records.push({type:q[0],feature:q[1],second:q[2]>>>0,ws:q.slice(4),body:bs[0],face:f.index,carrier:M.get(f.values.surface)?.name});
            }
            stageRows.push([stage,records]);
        }
        scan(parsed.nodes,'base');
        if(zs.out[n+1]?.kind==='deltas'){
            const t=delta(Buffer.from(zs.out[n+1].body),{bytes,parsed},X,(g,N)=>scan([...N.values()],g.id));
            assert(!t.error&&!Object.keys(t.mismatch??{}).length);
        }
        row.replayed=stageRows.length;row.checkedLocalCylinderRadius=borrowed;
        for(const [rel,p,g]of possible){
            const [,feature,second]=g;
            const match=(r,j,k)=>p+16+4*r.ws.length+j<=at&&r.feature===b.readUInt32LE(p+8+k)
                &&r.second===b.readUInt32LE(p+12+k)&&r.ws.every((v,i)=>v===b.readInt32LE(p+16+4*i+j));
            const a={rel,p,owners:[],shiftName:[0,0,0,0],shiftSuffix:[0,0,0,0],typedIdentity:0};
            for(const [stage,records]of stageRows){
                const hits=records.filter(r=>match(r,0,0)).map(r=>[r.type,r.ws.length,r.body,r.face,r.carrier]);
                hits.sort((a,b)=>a[3]-b[3]||a[0]-b[0]);
                if(hits.length)a.owners.push([stage,hits]);
                a.typedIdentity+=records.filter(r=>r.feature===feature&&r.second===second).length;
                shift.forEach((j,k)=>{
                    a.shiftName[k]+=records.filter(r=>match(r,j,j)).length;
                    a.shiftSuffix[k]+=records.filter(r=>match(r,j,0)).length;
                });
            }
            row.checks.push(a);
        }
    }
}
assert.equal(wanted.size,0);
report.sort((a,b)=>a.h.localeCompare(b.h)||a.rfSlot-b.rfSlot||a.at-b.at);
console.log(JSON.stringify(report));
