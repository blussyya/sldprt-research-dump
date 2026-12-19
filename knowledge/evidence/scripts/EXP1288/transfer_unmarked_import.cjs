'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),zip=require('node:zlib');
const {execFileSync}=require('node:child_process');
const {prior:legacy}=require('./upstream_1284.cjs');
const {library,hash}=require(path.join(legacy,'native_selection.cjs'));
const [mode,reader,evidence,proof,...roots]=process.argv.slice(2);
const prefixes=new Set(['bc3292d7','eb0b2a21','c5784ab3']),fileMap=new Map();
const R=library(reader,evidence);
const previous=JSON.parse(execFileSync('xz',['-dc',path.join(legacy,'active-body-proof.json.xz')],
    {maxBuffer:32*1024*1024})).native;
const older=new Set(previous.map(x=>x.sha));
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
    const file=path.join(root,n),raw=fs.readFileSync(file),sha=hash(raw);
    if(prefixes.has(sha.slice(0,8)))fileMap.set(sha,file);
}
assert.equal(fileMap.size,3);
assert([...fileMap.keys()].every(x=>!older.has(x)));
const states=[],X=require(path.resolve(reader,'src/parasolid/xt')),
    P=require(path.resolve(reader,'src/parasolid/partition'));
if(mode==='native'){
    const bodyLinks=JSON.parse(fs.readFileSync(path.join(evidence,'EXP174/bodies.json')));
    const featureNames=JSON.parse(fs.readFileSync(path.join(evidence,'EXP174/names.json')));
    const inRows={};
    for(const [sha,f] of fileMap){
        const a=R.archive(fs.readFileSync(f));
        const data=l=>{const n=a.exact(l);return n?a.read(n).toString('base64'):null;};
        inRows[sha]={code:a.code,cmgr:data('CMgr'),head:data('CMgrHdr2'),document:null};
    }
    const meta=JSON.parse(execFileSync('python',['-B',path.join(__dirname,'check_named_config_xml.py'),evidence],
        {input:JSON.stringify(inRows),maxBuffer:1024*1024}));
    for(const [sha,f] of fileMap){
        const prefix=sha.slice(0,8),raw=fs.readFileSync(f),a=R.archive(raw),sel=R.select(a,meta[sha]);
        assert(sel.selected!==null&&sel.selected===0);
        const cfg=R.sourceRows(a,{ids:[sel.selected]},false).get(sel.selected);
        const B=bodyLinks.filter(x=>x[0]===prefix);
        assert.equal(B.length,1);
        const archive=B[0],j=featureNames.find(x=>x[0]===prefix&&x[1]===archive[1]&&x[2]===archive[2]);
        assert(j);
        const localName=a.names.find(n=>new RegExp('^(?:Contents/)?Config-'+sel.selected+'-FeatureBodies/LocalBodies$').test(n));
        const b=a.read(localName),start=archive[4],end=start+4+b.readUInt32LE(start);
        const section=P.sections(b.subarray(0,end),start);
        assert(!section.error&&section.out.length===1);
        const parsed=X.parse(section.out[0].body,true);
        assert(!parsed.error);
        const rows=R.bodies(parsed);
        assert.equal(rows.length,1);
        assert.deepEqual(rows,cfg.local[0].rows);
        const one=rows[0],feature=j[6],flag=b.readUInt32LE(start-10);
        const ownerLinked=one.modifier===feature;
        const nativeVariant=R.graphSections(cfg,'native'),explicitVariant=R.graphSections(cfg,'explicit');
        const state={sha,code:a.code,writer:a.writer,selected:sel.selected,selection:sel.why,
            localStreamId:archive[1],nativeStart:start,nativeEnd:end,headerFlagAt:start-10,headerFlag:flag,
            nameFeatureStream:j[3],featureOffset:j[4],featureEnd:j[5],feature,ownerLinked,
            unmarked:one.member===null&&!one.ambiguousMember,hasAtom:one.atom!==null,
            solid:one.type==='solid',primaryFaces:cfg.primary.flatMap(x=>x.rows??[]).reduce((a,b)=>a+b.faces,0),
            candidateFaces:nativeVariant.M.faces.length,strictExplicitFaces:explicitVariant.M.faces.length};
        state.predicatePasses=state.headerFlag===0&&state.unmarked&&state.hasAtom&&state.solid&&
            state.primaryFaces===0&&ownerLinked;
        states.push(state);
    }
}else{
    assert.equal(mode,'score');
    const frozen=JSON.parse(fs.readFileSync(proof));
    const D=require(path.resolve(reader,'src/display')),J=require(path.resolve(reader,'src/brep/display-join'));
    const O=require(path.resolve(reader,'src/container/ole')),M=require(path.resolve(reader,'src/container/modern'));
    const prevScript=fs.readFileSync(path.join(legacy,'compare_saved_controls.cjs'),'utf8');
    const begin=prevScript.indexOf('function displayOnly('),end=prevScript.indexOf('const pieces=',begin);
    assert(begin>=0&&end>begin);
    const targeted=new Function('D','O','M','zip','assert',prevScript.slice(begin,end)+'\nreturn displayOnly;')(D,O,M,zip,assert);
    for(const state of frozen){
        const raw=fs.readFileSync(fileMap.get(state.sha)),a=R.archive(raw),
            cfg=R.sourceRows(a,{ids:[state.selected]},false).get(state.selected);
        const display=targeted(raw,a),model=R.graphSections(cfg,'native').M;
        assert.equal(model.faces.length,state.candidateFaces);
        const joined=J.join(display.faces,model);
        const ids=new Set(),bodySet=new Set();
        let tagged=0,supported=0,supportMisses=0;
        for(const [i,row] of joined.entries()){
            const f=display.faces[i];
            if(f.metadata)tagged++;
            if(!row.face)continue;
            ids.add(row.face.id);bodySet.add(row.face.body);
            const residual=[];
            for(let j=0,step=Math.max(1,Math.floor(f.vertexCount/32));j<f.vertexCount;j+=step){
                const v=J.residual(row.face.surface,Array.from(f.vertices.slice(3*j,3*j+3)));
                if(v!==null)residual.push(Math.abs(v));
            }
            if(residual.length){
                supported++;
                if(!(residual.sort((a,b)=>a-b)[residual.length>>1]<=J.TOL))supportMisses++;
            }
        }
        const exactCheckedSet=display.faces.length>0&&display.faces.length===tagged&&
            ids.size===tagged&&model.faces.length===tagged&&supportMisses===0;
        states.push({sha:state.sha,predicateAlreadyFrozen:state.predicatePasses,displayFaces:display.faces.length,
            tagged,matchedDistinctNativeFaces:ids.size,matchedBodies:bodySet.size,
            sampledAnalyticSupportFaces:supported,supportMisses,exactCheckedSet});
    }
}
console.log(JSON.stringify(states.sort((a,b)=>a.sha.localeCompare(b.sha)),null,2));
