'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {hash,library,scopes}=require('./native_selection.cjs');
const [reader,evidence,proof,mapA,mapB,...roots]=process.argv.slice(2);
const rows=JSON.parse(fs.readFileSync(proof));
const R=library(reader,evidence),sets=scopes(roots,R,evidence),wanted=new Map([...sets.target,...sets.controls].map(q=>[q.sha,q]));
const X=require(path.resolve(reader,'src/parasolid/xt'));
const M=require(path.resolve(reader,'src/container/modern')),O=require(path.resolve(reader,'src/container/ole'));
const {delta}=require(path.join(path.resolve(evidence),'EXP659/delta_with_forks.cjs'));
const names=JSON.parse(fs.readFileSync(path.join(evidence,'EXP174/names.json')));
const manifestations=JSON.parse(fs.readFileSync(path.join(evidence,'EXP174/bodies.json')));
const FLAG=names.filter(q=>['34fe5ff1','0eab6495','2e6e140a','85aabbde','916d4a0a'].includes(q[0]));
const controls=new Set(['0132519a','09d353a9','543861c9','86514282']);
const counters=(x,y)=>x===null||y===null?null:x-y;
function chunkRead(raw,part){
    const pieces=part.chunks.map(([start,end,from,to])=>{
        const b=z.inflateSync(raw.subarray(start+8,end));
        assert.equal(b.length,to-from);
        return b;
    });
    const q=Buffer.concat(pieces);
    assert.equal(q.length,part.n);
    if(part.digest)assert.equal(hash(q),part.digest);
    return q;
}
function displayStamp(raw){
    const ole=M.isOLE2(raw)?O.read(raw):null;
    const entries=ole?ole.entries:M.readDirectory(raw);
    const e=entries.find(q=>/(?:^|\/)DLUpdateStamp$/.test(q.name));
    if(!e||e.size!==6)return null;
    if(ole)return Buffer.from(ole.stream(e)).readUInt32LE(0);
    const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
    assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
    return b.readUInt32LE(0);
}
function sectionList(stream,type){
    const wanted=type==='LocalBodies'?new Set(['plain','partition']):new Set(['partition']);
    return stream.parts.map((q,j)=>({q,j})).filter(({q})=>wanted.has(q.kind));
}
const checked=[],cases=[],untested=[],historyWitness=[];
for(const row of rows){
    const v=wanted.get(row.sha);assert(v);
    const raw=fs.readFileSync(v.f),arc=R.archive(raw),ref=row.sha.slice(0,8);
    const get=p=>JSON.parse(z.gunzipSync(fs.readFileSync(path.join(p,row.sha+'.json.gz'))));
    const a=get(mapA),b=get(mapB);
    assert(a.sha===row.sha&&b.sha===row.sha);
    const counts={primary:0,local:0,ghost:0,sameCorroboratingBodySet:0},spans=[];
    const bodyFlags=[];
    for(const c of row.configurations){
        for(const [kind,type]of [['primary','Config-N-Partition'],['local','LocalBodies'],['ghost','Config-N-GhostPartition']]){
            const frozen=c[kind];
            if(!frozen.length)continue;
            const name=arc.names.find(n=>{
                if(type==='LocalBodies')return new RegExp('^(?:Contents/)?Config-'+c.cfg+'-FeatureBodies/LocalBodies$','i').test(n);
                if(type==='Config-N-Partition'&&c.cfg===0&&/^(?:Contents\/)?Partition$/i.test(n))return true;
                return new RegExp('^(?:Contents/)?Config-'+c.cfg+(kind==='primary'?'-Partition':'-GhostPartition')+'$','i').test(n);
            });
            assert(name);
            const A=arc.read(name);
            const alias=arc.compoundLocalScopes.includes(c.cfg)&&kind==='local'?'LocalBodies':name;
            const first=a.streams.find(s=>s.name===alias),second=b.streams.find(s=>s.name===alias);
            if(!first||!second){untested.push({sha:row.sha,cfg:c.cfg,kind,reason:'same stream not in both maps'});continue;}
            assert.equal(first.id,second.id);
            assert.equal(first.n,A.length);assert.equal(second.n,A.length);
            const one=sectionList(first,type),two=sectionList(second,type);
            assert.equal(one.length,two.length);
            for(const q of frozen){
                const at=one.find(x=>kind==='local'?one.indexOf(x)===q.section:x.j===q.section);
                if(!at){untested.push({sha:row.sha,cfg:c.cfg,kind,section:q.section,reason:'bound not in original native part maps'});continue;}
                const at2=two[one.indexOf(at)];
                assert.deepEqual([at.q.start,at.q.end,at.q.chunks],[at2.q.start,at2.q.end,at2.q.chunks]);
                if(q.notReadable||at.q.error||at2.q.error){
                    untested.push({sha:row.sha,cfg:c.cfg,kind,section:q.section,reason:'native parse unavailable'});
                    continue;
                }
                const raw1=chunkRead(A,at.q),raw2=chunkRead(A,at2.q);
                assert(raw1.equals(raw2));
                const Xp=X.parse(raw1,true);
                assert(!Xp.error);
                const original=R.bodies(Xp);
                const faceCount=Xp.nodes.filter(n=>n.type===14).length;
                assert.deepEqual(original,q.bodies);
                assert.equal(original.length,at.q.rec?.[12]?.count??at.q.rec?.[12]??0);
                assert.equal(original.length,at2.q.rec?.[12]?.count??at2.q.rec?.[12]??0);
                assert.equal(faceCount,at.q.rec?.[14]?.count??at.q.rec?.[14]??0);
                assert.equal(faceCount,at2.q.rec?.[14]?.count??at2.q.rec?.[14]??0);
                counts[kind]++;counts.sameCorroboratingBodySet++;
                spans.push({cfg:c.cfg,kind,streamId:first.id,start:at.q.start,end:at.q.end,bodies:original.length,faces:faceCount});
                if(kind==='local'&&c.cfg===row.selection.selected){
                    const flags=manifestations.filter(r=>r[0]===ref&&r[1]===first.id&&r[4]===at.q.start);
                    if(flags.length===1){
                        const old=flags[0],flag=A.readUInt32LE(at.q.start-10);
                        assert.equal(flag,old[5]);assert.equal(flag,q.flag);
                        const name=FLAG.find(r=>r[0]===ref&&r[1]===first.id&&r[2]===old[2]);
                        if(name&&original.length===1){
                            const child=original[0];
                            bodyFlags.push({localStream:first.id,entry:old[2],section:old[3],localStart:at.q.start,
                                headerFlagOffset:at.q.start-10,headerFlag:flag,member:child.member,
                                featureStream:name[3],featureStart:name[4],featureEnd:name[5],ownerFeature:name[6],
                                sameModifier:child.modifier===name[6],faceCount,atomPresent:child.atom!==null,type:child.type});
                        }
                    }
                }
                if(ref==='06b5063b'&&kind==='primary'&&at.j===0&&first.parts[1]?.kind==='deltas'){
                    const rb=chunkRead(A,first.parts[1]), snaps=[];
                    const q0=delta(rb,{bytes:raw1,parsed:Xp},X,(g,live)=>{
                        if(g.header[4]===0)snaps.push({stage:g.id,faces:[...live.values()].filter(x=>x.type===14).length,
                            bodies:[...live.values()].filter(x=>x.type===12).length});
                    });
                    assert(!q0.error&&!Object.keys(q0.mismatch??{}).length);
                    historyWitness.push({sha:row.sha,streamId:first.id,mainChain:snaps});
                }
            }
        }
    }
    if(controls.has(ref)){
        const st=arc.exact('ModelStamps'),d=st?arc.read(st):null;
        const m=d?.length===12?d.readUInt32LE(4):null,cache=displayStamp(raw);
        cases.push({sha:row.sha,bodyRows:row.configurations.find(c=>c.cfg===row.selection.selected)?.nativeMemberBodies??null,
            displayBehindBy:counters(m,cache)});
    }
    checked.push({sha:row.sha,cohort:row.cohort,counts,spans,unmarkedOwnership:bodyFlags});
}
const tally={};
for(const row of checked){
    const label=row.cohort==='control'?'control':'meshless';
    const c=tally[label]??={files:0,primary:0,local:0,ghost:0,bodies:0,faces:0};
    c.files++;
    for(const k of ['primary','local','ghost'])c[k]+=row.counts[k];
    for(const p of row.spans){c.bodies+=p.bodies;c.faces+=p.faces;}
}
const ownership=checked.filter(r=>r.unmarkedOwnership.length)
    .map(r=>({sha:r.sha,cohort:r.cohort,witness:r.unmarkedOwnership}));
console.log(JSON.stringify({tally,mapFailures:untested,historyWitness,displayExceptions:cases,ownership,checked},null,2));
