'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [base,reader,original,net,...roots]=process.argv.slice(2);
const digest=b=>createHash('sha256').update(b).digest('hex');
const script=fs.readFileSync(base,'utf8');
assert.equal(digest(script),'abb42a66517d656cc2f24060b9fe21d986cfae777825578a4a1aac4b63f0fcc7');
const boundary=script.indexOf('\nconst modes=[];');
assert(boundary>0);
const processForReplay={argv:['node',base,reader,original,net,...roots]};
const {Replay,run,frame,M,P,XT}=new Function('require','process',
    script.slice(0,boundary)+'\nreturn {Replay, run, frame, M, P, XT};')(require,processForReplay);
const OLE=require(path.resolve(reader,'src/container/ole'));
const body=Replay.prototype.body;
Replay.prototype.body=function(o){
    const bodyAt=this.p;
    body.call(this,o);
    if(o.kind==='moExtObject_c'){
        o.flagAt=o.config.start-(this.code>=14000?18:17)-
          this.strings.slice(-(this.code>=13000?4:3),-1).reduce((s,[a,b])=>s+b-a,0)-7;
        o.flag=this.b[o.flagAt];
        o.headerWord=this.b.readUInt32LE(o.flagAt+3);
        o.inlineSpans=this.strings.slice(-(this.code>=13000?4:3),-1).map(([start,end])=>({start,end}));
        o.bodyAt=bodyAt;
        o.fixedEnd=this.p;
    }
};
const mode={countShift:0,pairLead:4,lastNull:true,rootShift:0,docTail:12,simpleChild:false,endChild:false};
const targets=new Set([original,net].flatMap(p=>JSON.parse(fs.readFileSync(p)).rows.map(r=>r.sha)));
const files=new Map(),stems=new Map(),cases=[];
const normalize=s=>s.normalize('NFC').toUpperCase();
const getStem=s=>normalize(s.split(/[\\/]/).at(-1)).replace(/\.SLDPRT$/,'');
assert.equal(getStem('C:'+String.fromCharCode(92)+'Folder'+String.fromCharCode(92)+'test.SLDPRT'),getStem('Test.sldprt'));
const addTo=(m,k,v)=>{if(!m.has(k))m.set(k,new Set());m.get(k).add(v);};
function decode(b,span){
    assert(span.end>=span.start+4);
    const [a,z]=[span.start,span.end];
    let i=a+3,n=b[i++];
    if(n===255){n=b.readUInt16LE(i);i+=2;}
    if(n===65535){n=b.readUInt32LE(i);i+=4;}
    assert(z===i+2*n);
    return b.toString('utf16le',i,z).replace(/\0+$/,'');
}
const docText=(b,o)=>[...o.handles.map(h=>h.span),...o.inlineSpans,o.config].map(s=>decode(b,s));
function keyAt(b,o,shift=0){
    const p=o.feature.featureAt+shift;
    return [b.readUInt32LE(p),b.readUInt32LE(p+4),...o.selector].join(':');
}
const shifts=[-4,-2,0,2,4];
const interest=new Set(),prefixes=new Set();
let attempted=0;
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const file=path.join(root,f),raw=fs.readFileSync(file),sha=digest(raw);
    attempted++;
    addTo(stems,getStem(f),sha);
    if(files.has(sha))continue;
    files.set(sha,file);
    if(!targets.has(sha))continue;
    const dir=M.readDirectory(raw);
    const version=+dir.flatMap(q=>[...q.name.matchAll(/(?:^|\/)_MO_VERSION_(\d+)\//g)].map(a=>a[1]))[0];
    const stream=frame(raw,dir.find(q=>/(?:^|\/)MBLinkData$/.test(q.name)));
    const replayer=run(stream,version,mode);
    assert(!replayer.stop);
    const replay=replayer.replay,pairs=replayer.pairRanges.map(([start],index)=>{
        const holders=replay.holders.slice(2*index,2*index+2).map(h=>h.slots.filter(Boolean));
        for(const h of holders)for(const n of h){
            for(const d of shifts)interest.add(keyAt(stream,n,d));
            prefixes.add(keyAt(stream,n).split(':',2).join(':'));
        }
        return {start,key:stream.readUInt32LE(start),holders};
    });
    const finalDoc=replay.documents.find(o=>o.start===replayer.tail.start);
    assert(finalDoc);
    cases.push({sha,version,stream,pairs,finalDoc});
}
assert.equal(cases.length,targets.size);
const exact=new Map(),partials=new Map(),ownNative=new Map();
const counts={inputs:attempted,distinctParts:files.size,readableConfigParts:0,readableLegacyFallbackParts:0,
    nativePartWithNames:0,nativeNames:0,readErrors:0};
const text=v=>Array.isArray(v)?v.join(''):v;
for(const [sha,file] of files){
    try{
        const raw=fs.readFileSync(file),ole=M.isOLE2(raw)?OLE.read(raw):null;
        const entries=ole?ole.entries:M.readDirectory(raw);
        if(!entries){counts.readErrors++;continue;}
        let readable=false,fallback=false,withName=false;
        const collect=(parsed,config)=>{
            if(parsed.error)return;
            const by=new Map(parsed.nodes.map(n=>[n.index,n]));
            const bodyOrder=new Map(parsed.nodes.filter(n=>n.type===12).map((n,i)=>[n.index,i]));
            const faces=parsed.nodes.filter(n=>n.type===14);
            const faceOrder=new Map(faces.map((n,i)=>[n.index,i]));
            for(const n of parsed.nodes){
                const face=by.get(n.values.owner);
                if(n.type!==81||face?.type!==14)continue;
                if(text(by.get(by.get(n.values.definition)?.values.identifier)?.values.string)!=='FACE_ID_2001')continue;
                const v=by.get(n.values.fields[2])?.values?.values;
                if(!v||v.length<5)continue;
                const pair=[v[1],v[2]>>>0].join(':'),key=[pair,...Array.from(v).slice(4)].join(':');
                counts.nativeNames++;withName=true;
                if(prefixes.has(pair))addTo(partials,pair,sha);
                if(interest.has(key)){
                    if(!exact.has(key))exact.set(key,new Map());
                    addTo(exact.get(key),sha,config);
                    if(targets.has(sha)){
                        const recordKey=sha+':'+key;
                        const shellIndex=face.values.shell;
                        const shell=by.get(shellIndex);
                        const bodyIndex=shell?.values?.body;
                        const body=by.get(bodyIndex);
                        const row={config,faceId:face.values.node_id,faceIndex:face.index,
                            faceOrdinal:faceOrder.get(face.index),shellId:shell?.values?.node_id,
                            shellIndex,bodyIndex,bodyOrdinal:bodyOrder.get(bodyIndex),
                            bodyFlag:body?.values?.body_type};
                        (ownNative.get(recordKey)??ownNative.set(recordKey,[]).get(recordKey)).push(row);
                    }
                }
            }
        };
        for(const e of entries.filter(e=>/(?:^|\/)Config-\d+-Partition$/.test(e.name))){
            const config=+e.name.match(/Config-(\d+)-Partition$/)[1];
            const buf=ole?Buffer.from(ole.stream(e)):frame(raw,e);
            for(const s of P.sections(buf,0).out.filter(s=>s.kind==='partition')){
                const parsed=XT.parse(Buffer.from(s.body),true);
                if(parsed.error)continue;
                readable=true;collect(parsed,config);
            }
        }
        if(!readable&&ole){
            try{
                const chosen=P.readBody(raw);
                if(!chosen.parsed.error){collect(chosen.parsed,null);fallback=true;}
            }catch{}
        }
        counts.readableConfigParts+=Number(readable);
        counts.readableLegacyFallbackParts+=Number(fallback);
        counts.nativePartWithNames+=Number(withName);
    }catch{counts.readErrors++;}
}
const makeSide=()=>({slots:0,refFlags:{},ctxObjects:{},extDocShapes:{},anyPartStem:0,
    selfPartStem:0,crossPartStem:0,crossPartStemWithPair:0,crossPartStemWithExact:0,
    bareCrossStem:0,bareCrossStemWithExact:0,
    anyOtherNativePair:0,anyOtherNativeExact:0,uniqueOtherNativeExact:0,
    sameAsTerminalDocId:0,sameAsTerminalDocText:0,otherMatchDistinctParts:new Set(),
    terminalPerFieldEqual:[],stemCandidatesByField:[],sameHeaderWordAsTerminal:0,firstSecondStemAgree:0,
    nameClasses:{},sameFileExact:0,nativeKeyMatches:{},shiftCrossExact:shifts.map(()=>0),
    sameHeaderWordByShift:shifts.map(()=>0),
    keysFromOurs:{},keysFromLiteralSelector:{},pairKeyControl:{},selVectors:{},
    docSlotsWithSldprtFields:0,docSlotsWithOnlyEmptyFields:0,docSignatureCount:0});
const add=(d,k)=>d[k]=(d[k]??0)+1;
const bucket=(d,k,v)=>d[k]=(d[k]??0)+v;
const data=[];
for(const row of cases.sort((a,b)=>a.sha.localeCompare(b.sha))){
    const {sha,version,stream,pairs,finalDoc}=row;
    const terminal=docText(stream,finalDoc),sideData={};
    const roles={sameABDocText:0,checkedPairs:0,sameABFeature:0,distinctKeys:new Set(),
        sameKeyShapeStable:0,sameKeyShapeVaries:0,pairKeyFromEitherFeature:0,repeatKeysWithDuplicatePairs:0,
        sameNonnullCounts:0,repeatKeyGroups:0,
        keyGroupStable:{AName:0,BName:0,AFeature:0,BFeature:0,BNativeFaceSet:0,BNativeBodySet:0},
        bothSameLastString:0};
    const documentSets=[new Set(),new Set()],keysToDocShapes=new Map(),keysToPairSignatures=new Map();
    const perKeySummary=new Map(),perShift=new Map(shifts.map(d=>[d,new Map()]));
    for(let index=0;index<pairs.length;index++){
        const pair=pairs[index],pairsBySignature=pair.holders.map(h=>h.map(o=>keyAt(stream,o)).sort().join(';'));
        if(pair.holders[0].length===pair.holders[1].length)roles.sameNonnullCounts++;
        const o=pair.holders.flat();
        if(pair.holders.every(h=>h.length)){
            roles.checkedPairs++;
            const a=new Set(pair.holders[0].map(n=>docText(stream,n.feature.doc).join('\0')));
            const b=new Set(pair.holders[1].map(n=>docText(stream,n.feature.doc).join('\0')));
            roles.sameABDocText+=Number([...a].some(x=>b.has(x)));
            const f=new Set(pair.holders[0].map(n=>n.feature.feature));
            roles.sameABFeature+=Number(pair.holders[1].some(n=>f.has(n.feature.feature)));
            const aConfig=new Set(pair.holders[0].map(n=>docText(stream,n.feature.doc).at(-1)));
            const bConfig=new Set(pair.holders[1].map(n=>docText(stream,n.feature.doc).at(-1)));
            roles.bothSameLastString+=Number([...aConfig].some(x=>bConfig.has(x)));
        }
        roles.distinctKeys.add(pair.key);
        roles.pairKeyFromEitherFeature+=Number(o.some(n=>n.feature.feature===pair.key));
        addTo(keysToDocShapes,pair.key,pair.holders.map(h=>[...new Set(h.map(o=>docText(stream,o.feature.doc).join('\0')))].sort().join(';')).join('\u0001'));
        addTo(keysToPairSignatures,pair.key,pairsBySignature.join('\u0002'));
        const now={AName:pairsBySignature[0],BName:pairsBySignature[1]};
        for(const [i,h] of pair.holders.entries()){
            const label=['A','B'][i];
            now[label+'Feature']=[...new Set(h.map(o=>keyAt(stream,o).split(':',2).join(':')))].sort().join(';');
            if(i===1){
                const local=h.flatMap(o=>ownNative.get(sha+':'+keyAt(stream,o))??[]);
                now.BNativeFaceSet=[...new Set(local.map(r=>[r.config,r.faceId].join(':')))].sort().join(';');
                now.BNativeBodySet=[...new Set(local.map(r=>[r.config,r.bodyIndex].join(':')))].sort().join(';');
            }
            const side=(sideData[label]??=makeSide());
            for(const n of h){
                side.slots++;
                const doc=n.feature.doc,fields=docText(stream,doc),candidate=new Set(),bare=new Set();
                documentSets[i].add(fields.join('\0'));
                add(side.refFlags,doc.flag);
                add(side.nameClasses,n.kind);
                side.sameHeaderWordAsTerminal+=Number(doc.headerWord===finalDoc.headerWord);
                for(const [j,d] of shifts.entries())
                    side.sameHeaderWordByShift[j]+=Number(stream.readUInt32LE(doc.flagAt+3+d)===
                                                         stream.readUInt32LE(finalDoc.flagAt+3+d));
                side.firstSecondStemAgree+=Number(Boolean(fields[0]&&fields[1])&&getStem(fields[0])===getStem(fields[1]));
                add(side.ctxObjects,n.ctx?.kind??'null');
                side.docSlotsWithSldprtFields+=Number(fields.some(s=>/\.sldprt$/i.test(s)));
                side.docSlotsWithOnlyEmptyFields+=Number(fields.every(s=>!s));
                add(side.extDocShapes,fields.map(s=>!s?'0':/\.sldprt$/i.test(s)?'P':/[\\/]/.test(s)?'D':'T').join(''));
                for(const [j,v] of fields.entries()){
                    side.terminalPerFieldEqual[j]=(side.terminalPerFieldEqual[j]??0)+Number(v===terminal[j]);
                    if(!v)continue;
                    const named=/\.sldprt$/i.test(v),byStem=stems.get(getStem(v))??[];
                    if(!side.stemCandidatesByField[j])side.stemCandidatesByField[j]={self:0,other:0};
                    for(const x of byStem){
                        (named?candidate:bare).add(x);
                    }
                    side.stemCandidatesByField[j].self+=Number([...byStem].includes(sha));
                    side.stemCandidatesByField[j].other+=Number([...byStem].some(c=>c!==sha));
                }
                side.sameAsTerminalDocId+=Number(doc.index===finalDoc.index);
                side.sameAsTerminalDocText+=Number(fields.every((v,j)=>v===terminal[j]));
                const k=keyAt(stream,n),partial=k.split(':',2).join(':');
                const prefixMatch=partials.get(partial)??new Set(),full=exact.get(k)??new Map();
                const other=[...full.keys()].filter(s=>s!==sha);
                const stemOther=[...candidate].filter(x=>x!==sha);
                side.anyPartStem+=Number(candidate.size>0);
                side.selfPartStem+=Number(candidate.has(sha));
                side.crossPartStem+=Number(stemOther.length>0);
                side.crossPartStemWithPair+=Number(stemOther.some(x=>prefixMatch.has(x)));
                side.crossPartStemWithExact+=Number(stemOther.some(x=>full.has(x)));
                side.bareCrossStem+=Number([...bare].some(x=>x!==sha));
                side.bareCrossStemWithExact+=Number([...bare].some(x=>x!==sha&&full.has(x)));
                side.anyOtherNativePair+=Number([...prefixMatch].some(x=>x!==sha));
                side.anyOtherNativeExact+=Number(other.length>0);
                side.uniqueOtherNativeExact+=Number(other.length===1);
                for(const x of other)side.otherMatchDistinctParts.add(x);
                for(const [j,d] of shifts.entries()){
                    const m=exact.get(keyAt(stream,n,d));
                    side.shiftCrossExact[j]+=Number(Boolean(m)&&[...m.keys()].some(x=>x!==sha));
                }
                add(side.selVectors,n.selector.length);
                const own=ownNative.get(sha+':'+k)??[];
                side.sameFileExact+=Number(own.length>0);
                for(const d of shifts){
                    const a=pair.start+d;
                    if(a<0||a+4>stream.length)continue;
                    const z=stream.readUInt32LE(a);
                    bucket(side.keysFromOurs,d,Number(n.feature.feature===z));
                    bucket(side.keysFromLiteralSelector,d,Number(n.selector.includes(z)));
                    const t=(side.nativeKeyMatches[d]??={});
                    for(const field of ['faceId','faceIndex','faceOrdinal','shellId','shellIndex','bodyIndex','bodyOrdinal','bodyFlag']){
                        bucket(t,field,Number(own.some(r=>r[field]!==undefined&&r[field]===z)));
                        if(field.endsWith('Ordinal'))bucket(t,field+'OneBased',Number(own.some(r=>r[field]!==undefined&&r[field]+1===z)));
                    }
                }
                bucket(side.pairKeyControl,'pairOrdinal',Number(pair.key===index));
                bucket(side.pairKeyControl,'featureId',Number(pair.key===n.feature.feature));
                bucket(side.pairKeyControl,'creationSecond',Number(pair.key===n.feature.savedSecond));
            }
        }
        const v=(perKeySummary.get(pair.key)??perKeySummary.set(pair.key,[]).get(pair.key));
        v.push(now);
        for(const [d,map] of perShift){
            const at=pair.start+d;
            if(at<0||at+4>stream.length)continue;
            const word=stream.readUInt32LE(at);
            (map.get(word)??map.set(word,[]).get(word)).push(now);
        }
    }
    for(const [key,set] of keysToDocShapes){
        const slots=perKeySummary.get(key);
        if(slots.length>1){
            roles.repeatKeyGroups++;
            if(set.size===1)roles.sameKeyShapeStable++;else roles.sameKeyShapeVaries++;
            if(keysToPairSignatures.get(key).size===1)roles.repeatKeysWithDuplicatePairs++;
            for(const k of Object.keys(roles.keyGroupStable)){
                if(slots.every(r=>r[k]===slots[0][k]&&r[k]))roles.keyGroupStable[k]++;
            }
        }
    }
    const fieldKeys=['AFeature','BFeature','AName','BName'];
    roles.globalDistinctSignatures=Object.fromEntries(fieldKeys.map(k=>[k,new Set([...perKeySummary.values()].flat().map(q=>q[k])).size]));
    roles.sameSignatureAcrossTrueKeys=Object.fromEntries(fieldKeys.map(k=>{
        const bySignature=new Map();
        for(const [key,values] of perKeySummary)for(const q of values)addTo(bySignature,q[k],key);
        return [k,[...bySignature.values()].filter(v=>v.size>1).length];
    }));
    roles.truePairAFeatureSetWidths={};
    for(const g of perKeySummary.values())for(const o of g)add(roles.truePairAFeatureSetWidths,o.AFeature?o.AFeature.split(';').length:0);
    roles.shiftedKeyGroups=Object.fromEntries([...perShift].map(([d,map])=>[d,{
        distinctWords:map.size,
        repeated:[...map.values()].filter(v=>v.length>1).length,
        stableA:[...map.values()].filter(v=>v.length>1&&v.every(q=>q.AFeature===v[0].AFeature)).length,
        stableB:[...map.values()].filter(v=>v.length>1&&v.every(q=>q.BFeature===v[0].BFeature)).length,
    }]));
    for(const [i,s] of Object.values(sideData).entries()){
        s.otherMatchDistinctParts=[...s.otherMatchDistinctParts].sort();
        s.docSignatureCount=documentSets[i].size;
    }
    roles.distinctKeys=roles.distinctKeys.size;
    data.push({sha,version,pairs:pairs.length,terminalFieldShape:terminal.map(s=>!s?'0':/\.sldprt$/i.test(s)?'P':/[\\/]/.test(s)?'D':'T').join(''),
        terminalFlag:finalDoc.flag,roles,sides:sideData});
}
console.log(JSON.stringify({counts,shifts,rows:data},null,2));
