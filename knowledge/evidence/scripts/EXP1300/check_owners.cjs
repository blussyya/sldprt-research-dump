'use strict';

const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const [reader,root,evidence0,diagonals,exclusions,mode,snapshot]=process.argv.slice(2);
const evidence=path.resolve(evidence0);
const {library}=require(evidence+'/EXP1284/native_selection.cjs');
const R=library(reader,evidence);
const hash=b=>createHash('sha256').update(b).digest('hex');
function load(p){return JSON.parse(p.endsWith('.xz')?execFileSync('xz',['-dc',p]):fs.readFileSync(p));}
const misses=load(exclusions);
const target=misses.proof.filter(r=>r.clippedAreaFraction===0&&r.coplanarIntersectingFacets===0);
assert.equal(target.length,6);
assert.equal(new Set(target.map(r=>r.file)).size,6);
const provenance=JSON.parse(fs.readFileSync(evidence+'/EXP1292/pairs-frozen.json'));
const nativeFiles=new Map(provenance.records.map(([scope,dir,sha])=>[sha,path.resolve(root,scope,dir,'model.SLDPRT')]));
const targets=new Set(target.map(r=>r.file));
const rows=[];
for(const [sha,filename] of nativeFiles){
    if(!targets.has(sha))continue;
    const bytes=fs.readFileSync(filename);assert.equal(hash(bytes),sha);
    const A=R.archive(bytes),sel=R.select(A,null);
    assert.equal(sel.selected,0);
    const choices=R.sourceRows(A,sel,false),head=choices.get(sel.selected),graph=R.graphSections(head,'native');
    assert(graph);
    const {M,parsed}=graph,nodes=new Map(parsed.nodes.map(p=>[p.index,p]));
    const bodies=new Map(R.bodies(parsed).map(p=>[p.ptr,p]));
    function shell(p){
        if(!p)return null;
        const s=nodes.get(p);
        assert.equal(s.type,13);
        return s.values;
    }
    const indexedFaces=new Map(),memberChain=new Map(),ownerType=new Map();
    for(const f of nodes.values()) if(f.type===14) {
        const id=f.values.node_id; assert(!indexedFaces.has(id)); indexedFaces.set(id,f);
    }
    for(const b of M.bodies)for(const region of b.regions)for(const s of region.shells){
        const q=shell(s.index);
        ownerType.set(s.index,region.type);
        const current=memberChain.get(s.index)??new Set();
        // SHELL.face is a native list head. Follow FACE.next and reject an open pointer.
        for(let p=q.face,cap=0;p;p=nodes.get(p)?.values.next){
            assert(nodes.get(p)?.type===14);
            if(current.has(p))break;
            assert(++cap<=M.faces.length);
            current.add(p);
        }
        memberChain.set(s.index,current);
    }
    const defs=new Map();
    for(const a of nodes.values())if(a.type===81){
        const f=nodes.get(a.values.owner);
        if(f?.type!==14)continue;
        const def=nodes.get(a.values.definition),name=nodes.get(def?.values.identifier)?.values.string;
        if(!name)continue;
        const s=String(Array.isArray(name)?name.join(''):name);
        // Keep only the hashed definition name; do not read or retain attribute content.
        const q=defs.get(f.index)??[];q.push(hash(Buffer.from(s)));defs.set(f.index,q);
    }
    const faces=[];
    for(const f of M.faces){
        const p=indexedFaces.get(f.id);
        assert(p&&p.type===14);
        const {shell:back,front_shell:front,sense}=p.values;
        assert.equal(shell(back)?.body??shell(front)?.body,f.body);
        const b=bodies.get(f.body);
        assert(b&&b.type==='solid');
        const signature={back:back||null,front:front||null,member:b.member,
            shellChainBack:memberChain.get(back)?.has(p.index)??false,
            shellChainFront:memberChain.get(front)?.has(p.index)??false,
            backRegion:ownerType.get(back)??null,frontRegion:ownerType.get(front)??null,
            rawSense:sense,surfaceKind:f.surface.type,
            attributeDefinitionDigests:(defs.get(p.index)??[]).toSorted()};
        faces.push({id:f.id,body:f.body,nativeNode:p.index,signature});
    }
    const t=target.find(r=>r.file===sha);
    const nativeTarget=faces.find(f=>f.id===t.face);
    assert(nativeTarget);
    rows.push({part:sha,fixture:t.fixture,face:t.face,config:sel.selected,liveBodies:M.bodies.length,
        primaryHeads:head.primary.length, localHeads:head.local.length,
        target:nativeTarget,faces});
}
assert.equal(rows.length,target.length);
if(mode==='source')console.log(JSON.stringify(rows,null,2));
else{
    assert.equal(mode,'compare');
    const pre=fs.readFileSync(snapshot);assert.deepEqual(JSON.parse(pre),rows);
    const proven=load(diagonals);
    assert.equal(proven.nativeFreezeSha,misses.frozenNativeSha);
    const files=new Map(proven.audit.files.map(f=>[f.sha,f]));
    const subset=rows.map(row=>{
        const proof=files.get(row.part);
        const compareTarget=row.target;
        const joins=proof.faces.filter(p=>p.strict.state==='exactCornerPair').map(p=>({ ...row.faces.find(f=>f.id===p.id),diagonal:p.chosenDiagonal }));
        assert(joins.every(f=>f.signature));
        const inBody=joins.filter(f=>f.body===compareTarget.body);
        const sameBack=inBody.filter(f=>f.signature.back!==null&&f.signature.back===compareTarget.signature.back);
        const sameFront=inBody.filter(f=>f.signature.front!==null&&f.signature.front===compareTarget.signature.front);
        const sameFields=sameBack.filter(j=>JSON.stringify(j.signature)===JSON.stringify(compareTarget.signature));
        const sameAttr=(a,b)=>JSON.stringify(a.signature.attributeDefinitionDigests)===JSON.stringify(b.signature.attributeDefinitionDigests);
        return {part:row.part,fixture:row.fixture,face:row.face, config:row.config,
            visibleSolids:row.liveBodies,primaryHeads:row.primaryHeads,localHeads:row.localHeads,
            bodyPointer:compareTarget.body, bodyInPartFlag:compareTarget.signature.member,
            targetArchived:compareTarget.signature,
            sameBodyFaces:row.faces.filter(f=>f.body===compareTarget.body).length,
            sameBodyExactStlSiblings:inBody.map(f=>f.id),sameBackShellExactSiblings:sameBack.map(f=>f.id),
            sameFrontShellExactSiblings:sameFront.map(f=>f.id),
            sameBodyAttrDefinitionSiblings:inBody.filter(f=>sameAttr(f,compareTarget)).map(f=>f.id),
            sameAllCheckedSurfaceAndShellFieldsSiblings:sameFields.map(f=>f.id)};
    });
    console.log(JSON.stringify({sourceFreezeSha:hash(pre),
        rows:subset, withSameBodyExact:subset.filter(r=>r.sameBodyExactStlSiblings.length).length,
        withSameBackShellExact:subset.filter(r=>r.sameBackShellExactSiblings.length).length,
        withSameFrontShellExact:subset.filter(r=>r.sameFrontShellExactSiblings.length).length,
        withSameFaceAttrDefinitions:subset.filter(r=>r.sameBodyAttrDefinitionSiblings.length).length,
        withSameAllCheckedSurfaceAndShellFields:subset.filter(r=>r.sameAllCheckedSurfaceAndShellFieldsSiblings.length).length},null,2));
}
