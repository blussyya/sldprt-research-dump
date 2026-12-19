'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),zip=require('node:zlib');
const {hash,library,scopes}=require('./native_selection.cjs');
const [reader,evidence,proof,...roots]=process.argv.slice(2);
const frozen=JSON.parse(fs.readFileSync(proof)),R=library(reader,evidence);
const D=require(path.resolve(reader,'src/display')),J=require(path.resolve(reader,'src/brep/display-join')),
    O=require(path.resolve(reader,'src/container/ole')),M=require(path.resolve(reader,'src/container/modern'));
function displayOnly(raw,archive){
    try {
        if(archive.ole){
            const data=O.displayLists(raw,zip.inflateSync).bytes;
            return D.extractDisplayLists(data,true);
        }
        const entries=archive.names.filter(n=>/(?:^|\/)DisplayLists$/i.test(n));
        for(const n of entries){
            const e=archive.by.get(n);
            if(e.size<=100||e.size>128*1024*1024)continue;
            const compressed=raw.subarray(e.dataStart,e.dataStart+e.compSize);
            let bytes;
            try{bytes=zip.inflateRawSync(compressed,{maxOutputLength:e.size});}
            catch{bytes=zip.inflateSync(compressed,{maxOutputLength:e.size});}
            assert.equal(bytes.length,e.size);assert.equal(M.crc32(bytes),e.crc);
            if(bytes.readUInt32LE(0)===1&&bytes.readUInt32LE(4)===1)return D.extractDisplayLists(bytes,false);
        }
    }catch{}
    return {faces:[]};
}
const pieces=scopes(roots,R,evidence),inputs=new Map([...pieces.target,...pieces.controls].map(q=>[q.sha,q]));
const cmgrLists=JSON.parse(fs.readFileSync(path.join(evidence,'EXP1065/components.json')));
const ordered=v=>[...v].sort((a,b)=>a-b),set=v=>new Set(v);
function matchMesh(mesh,M){
    if(!M)return null;
    const active=mesh.faces.filter(f=>Boolean(f.metadata));
    const joined=J.join(active,M),states={},byFace=set(),byBody=new Map();
    let checkedSupport=0,supportMiss=0;
    for(const [i,x] of joined.entries()){
        states[x.how]=(states[x.how]??0)+1;
        if(!x.face)continue;
        const face=x.face,df=active[i];
        byFace.add(face.id);
        if(!byBody.has(face.body))byBody.set(face.body,set());
        byBody.get(face.body).add(face.id);
        const r=[];
        for(let k=0,step=Math.max(1,Math.floor(df.vertexCount/32));k<df.vertexCount;k+=step){
            const p=Array.from(df.vertices.slice(k*3,k*3+3)),v=J.residual(face.surface,p);
            if(v!==null)r.push(Math.abs(v));
        }
        if(r.length){
            checkedSupport++;
            if(!(r.sort((a,b)=>a-b)[r.length>>1]<=J.TOL))supportMiss++;
        }
    }
    const countEq=M.faces.length===mesh.faces.length;
    return {nativeFaces:M.faces.length,nativeBodies:M.bodies.length,bodyTypes:M.bodies.map(b=>b.type).sort(),countEq,
        taggedFaces:active.length,uniqueNativeFaces:byFace.size,coveredBodies:byBody.size,joinStates:states,
        checkedSupport,supportMiss,rawIdFaceSetMatch:active.length===mesh.faces.length&&countEq&&byFace.size===active.length,
        exactObservedFaceSet:active.length===mesh.faces.length&&countEq&&byFace.size===active.length&&supportMiss===0};
}
const out=[],ghosts=new Map();
for(const r of frozen){
    const f=inputs.get(r.sha);assert(f);
    const raw=fs.readFileSync(f.f),a=R.archive(raw);
    assert(a);
    const expect=r.cohort!=='control',selection=r.selection;
    const mesh=displayOnly(raw,a);
    const proofRow={sha:r.sha,cohort:r.cohort,priorPinned:r.priorPinned,saveCode:r.saveCode,writer:r.writer,
        sourceSelection:selection,seenDisplayFaces:mesh.faces.length,
        seenTaggedDisplayFaces:mesh.faces.filter(x=>x.metadata).length,
        withoutReadableDisplay:!mesh.faces.length,variants:[],activeCmgrLists:[]};
    for(const c of r.configurations){
        const n=a.names.find(x=>new RegExp('^(?:Contents/)?Config-'+c.cfg+'-GhostPartition$','i').test(x));
        if(n&&expect){
            const key=hash(a.read(n)),q=ghosts.get(key)??[];
            q.push({sha:r.sha,cfg:c.cfg,ghostFaces:c.ghost.flatMap(x=>x.bodies??[]).reduce((t,x)=>t+x.faces,0),
                ghostBodies:c.ghost.flatMap(x=>x.bodies??[]).length,
                headFaces:c.variants.native?.faces??0});
            ghosts.set(key,q);
        }
    }
    const l=cmgrLists.find(t=>t.file===r.sha);
    if(l){
        const kind=l.literalBodyClass==='moCompSurfaceBody_c'?'sheet':'solid';
        for(const g of l.groups){
            const c=r.configurations.find(q=>q.cfg===g.config);if(!c)continue;
            const live=set(c.liveAtoms),prior=set(c.earlierOnlyAtoms),ghost=set(c.ghostOnlyAtoms);
            const candidates=[...(c.primary[0]?.bodies??[]),...c.local.flatMap(x=>x.bodies??[])]
                .filter(b=>b.type===kind&&b.atom!==null&&b.faces>0);
            const active=set(candidates.filter(b=>b.member!==0).map(b=>b.atom));
            const excluded=set(candidates.filter(b=>b.member===0).map(b=>b.atom));
            const first=g.entries.map(e=>e.firstAtom),second=g.entries.map(e=>e.secondAtom);
            const exact=V=>ordered(set(V)).join(':')===ordered(active).join(':')&&V.length===active.size;
            proofRow.activeCmgrLists.push({cfg:g.config,selected:g.config===selection.selected,kind,
                declared:g.count,framed:g.entries.length,
                exactFirstVisibleSet:exact(first),exactSecondVisibleSet:exact(second),
                firstVisible:first.filter(q=>active.has(q)).length,
                firstHidden:first.filter(q=>excluded.has(q)).length,
                firstHistoryOnly:first.filter(q=>prior.has(q)).length,
                firstGhostOnly:first.filter(q=>ghost.has(q)).length,
                firstWithoutReadOwner:first.filter(q=>!live.has(q)&&!excluded.has(q)&&!prior.has(q)&&!ghost.has(q)).length,
                activeTypedBodyAtoms:active.size,
            });
        }
    }
    if(mesh.faces.length){
        const cfgs=R.sourceRows(a,selection,false);
        for(const [cfg,x] of cfgs){
            const variants={};
            for(const v of ['native','all','explicit']){
                const V=R.graphSections(x,v);
                variants[v]=matchMesh(mesh,V?.M);
                if(variants[v])assert.equal(variants[v].nativeFaces,r.configurations.find(q=>q.cfg===cfg).variants[v].faces);
            }
            proofRow.variants.push({cfg,variants});
        }
    }
    out.push(proofRow);
}
const nofaces=out.filter(x=>x.cohort!=='control'),controls=out.filter(x=>x.cohort==='control');
assert(nofaces.every(r=>!r.seenDisplayFaces));
const count=(rows,p)=>rows.filter(p).length;
const selected=(r,m)=>r.variants.find(q=>q.cfg===r.sourceSelection.selected)?.variants[m];
const qualified=controls.filter(r=>r.seenDisplayFaces&&r.seenTaggedDisplayFaces===r.seenDisplayFaces);
const tally={meshless:{files:nofaces.length,recheckedNoFaces:count(nofaces,r=>r.withoutReadableDisplay),
        sameConfigCmgrBodyLists:nofaces.flatMap(r=>r.activeCmgrLists.filter(x=>x.selected)).length,
        fullExactCmgrBodyLists:nofaces.flatMap(r=>r.activeCmgrLists.filter(x=>x.selected&&x.exactFirstVisibleSet)).length},
    controls:{files:controls.length,readableDisplay:count(controls,r=>r.seenDisplayFaces),
        fullTagged:qualified.length,selectedSomeCandidate:count(qualified,r=>Boolean(selected(r,'native'))),
        matchedSourceSelection:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet),
        matchedSomeNativeCandidate:count(qualified,r=>r.variants.some(q=>q.variants.native?.exactObservedFaceSet)),
        matchedLowestNative:count(qualified,r=>r.variants.slice().sort((a,b)=>a.cfg-b.cfg)[0]?.variants.native?.exactObservedFaceSet),
        matchedOnlySourceConfig:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&
            r.variants.filter(q=>q.variants.native?.exactObservedFaceSet).length===1),
        matchedMultipleIncludingSource:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&
            r.variants.filter(q=>q.variants.native?.exactObservedFaceSet).length>1),
        sameSourceCfgAllBodiesAlsoExact:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&selected(r,'all')?.exactObservedFaceSet),
        sameSourceCfgStrictExplicitAlsoExact:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&selected(r,'explicit')?.exactObservedFaceSet),
        sourceFilterNecessary:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&!selected(r,'all')?.exactObservedFaceSet),
        sourceUnmarkedNecessary:count(qualified,r=>selected(r,'native')?.exactObservedFaceSet&&!selected(r,'explicit')?.exactObservedFaceSet),
        noCompleteTaggedSet:count(controls,r=>r.seenDisplayFaces&&r.seenTaggedDisplayFaces!==r.seenDisplayFaces),
    }};
console.log(JSON.stringify({nativeSelectionSha:hash(fs.readFileSync(proof)),tally,
    sharedGhostByteStreams:[...ghosts.values()].filter(g=>g.length>1),rows:out},null,2));
