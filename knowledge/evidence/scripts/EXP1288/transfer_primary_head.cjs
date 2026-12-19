'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zlib=require('node:zlib'),{execFileSync}=require('node:child_process');
const {prior}=require('./upstream_1284.cjs');
const {library,hash}=require(path.join(prior,'native_selection.cjs'));
const [reader,evidence,census,...roots]=process.argv.slice(2);
const R=library(reader,evidence);
const modern=require(path.resolve(reader,'src/container/modern'));
const list=JSON.parse(fs.readFileSync(census)),want=new Map(list.rows.map(x=>[x.sha,x]));
assert.equal(list.rows.length,1255);
const inputs=new Map();
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const file=path.join(root,f),raw=fs.readFileSync(file),sha=hash(raw),q=want.get(sha);
    if(!q)continue;
    want.delete(sha);
    inputs.set(sha,{file,...q});
}
assert.equal(want.size,0);
function exactDocumentXml(A,raw){
    if(A.ole)return null;
    const keys=A.names.filter(n=>/^(?:Contents\/)?docProps\/ISolidWorksInformation\.xml$/.test(n));
    if(keys.length!==1)return null;
    const e=A.by.get(keys[0]);
    assert(e.size<=1024*1024);
    const bytes=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
    assert.equal(bytes.length,e.size);assert.equal(modern.crc32(bytes),e.crc);
    return bytes.toString('base64');
}
const all=[];
const ordered=[...inputs.values()].sort((a,b)=>a.sha.localeCompare(b.sha));
for(let i=0;i<ordered.length;i+=64){
    const batch=ordered.slice(i,i+64),data={};
    for(const p of batch){
        const raw=fs.readFileSync(p.file),a=R.archive(raw);
        assert(a);
        const get=n=>{const k=a.exact(n);return k?a.read(k).toString('base64'):null;};
        data[p.sha]={code:a.code,cmgr:get('CMgr'),head:get('CMgrHdr2'),document:exactDocumentXml(a,raw)};
    }
    const Q=JSON.parse(execFileSync('python',['-B',path.join(__dirname,'check_named_config_xml.py'),evidence],
        {input:JSON.stringify(data),maxBuffer:8*1024*1024}));
    for(const p of batch){
        const raw=fs.readFileSync(p.file),a=R.archive(raw),memo=Q[p.sha];
        const selection=R.select(a,memo);
        const selected=selection.selected;
        const xmlIds=memo.xmlNameToId,xml=xmlIds?[...new Set([...xmlIds.header,...xmlIds.manager])]:[];
        const xmlId=xml.length===1?xml[0]:null;
        const bodySets={};
        if(selected!==null){
            const body=R.sourceRows(a,{ids:[selected]},false).get(selected);
            for(const [k,frames]of Object.entries({head:body.primary.slice(0,1),ghost:body.ghost})){
                bodySets[k]={sections:frames.length,unread:frames.filter(q=>q.notReadable).length,
                    bodies:[],faces:0};
                for(const frame of frames)for(const b of frame.rows??[]){
                    const value=({type:b.type,faces:b.faces,member:b.member,withAtom:b.atom!==null});
                    bodySets[k].bodies.push(value);
                    bodySets[k].faces+=b.faces;
                }
            }
            assert.equal(body.local.length,0);
            bodySets.graph={};
            for(const f of ['native','all','explicit']){
                const build=R.graphSections(body,f);
                bodySets.graph[f]=build?{faces:build.M.faces.length,solid:build.M.bodies.filter(x=>x.type==='solid').length,
                    sheet:build.M.bodies.filter(x=>x.type==='sheet').length,bodies:build.M.bodies.length}:null;
            }
        }
        all.push({sha:p.sha,cohort:p.cohort,archive:p.archive,code:p.saveCode,
            selection,xmlId,xmlSourceCount:memo.xmlPropertyCount,xmlCandidateIds:xml,
            nativeParts:p.nativePartitions,ghostParts:p.ghostPartitions,bodySets});
    }
}
console.log(JSON.stringify(all,null,2));
