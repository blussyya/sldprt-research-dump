'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const Z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,first,second,...roots]=process.argv.slice(2);
const M=require(path.resolve(reader,'src/container/modern'));
const P=require(path.resolve(reader,'src/parasolid/partition'));
const XT=require(path.resolve(reader,'src/parasolid/xt'));
const pending=new Set([first,second].flatMap(f=>JSON.parse(fs.readFileSync(f)).rows.map(r=>r.sha)));
const rows=[];
const hash=b=>createHash('sha256').update(b).digest('hex');
const nameWords={
    moSimpleSurfIdRep_c:1,moEndFaceSurfIdRep_c:2,moFromSktEntSurfIdRep_c:1,
    moFromSktEnt3IntSurfIdRep_c:3,moEndFace3IntSurfIdRep_c:3,moFilletSurfIdRep_c:1,
    moWzdHoleSurfIdRep_c:2
};
const safe=new Set([...Object.keys(nameWords),'FaceIdHolderBase','moFR_c','moExtObject_c','moCStringHandle_c']);
const wide=Buffer.from([255,254,255]);
const frame=(raw,e)=>{
    assert(e.size<=128*1024*1024);
    const b=Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
    assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
    return b;
};
class Stop extends Error{
    constructor(reason,at){super(reason);this.reason=reason;this.at=at;}
}
class Replay{
    constructor(b,code,mode){
        this.b=b;this.code=code;this.mode=mode;this.p=4;this.next=1;
        this.classes=new Map();this.objects=new Map();this.names=[];this.links=[];this.holders=[];
        this.strings=[];this.documents=[];this.stack=[];this.checkedRefs=0;this.fields=[];
    }
    mark(low,high,name){if(low<high)this.fields.push([low,high,name]);}
    stop(reason,at=this.p){throw new Stop(reason,at);}
    take(n){
        if(n<0||this.p+n>this.b.length)this.stop('end of stream');
        const p=this.p;this.p+=n;return p;
    }
    u8(){return this.b[this.take(1)];}
    u16(){return this.b.readUInt16LE(this.take(2));}
    u32(){return this.b.readUInt32LE(this.take(4));}
    i32(){return this.b.readInt32LE(this.take(4));}
    cstring(){
        const start=this.p;
        if(!this.b.subarray(start,start+3).equals(wide))this.stop('wide CString prefix',start);
        this.take(3);
        let n=this.u8();
        if(n===255){n=this.u16();if(n===65535)n=this.u32();}
        if(n>1000000)this.stop('CString length',start);
        this.mark(start,this.p,'unicodeCStringHeader');
        const payload=this.take(2*n);this.mark(payload,this.p,'linkedCStringPayloadUnknown');
        this.strings.push([start,this.p]);return {start,end:this.p,units:n};
    }
    peek(at=this.p){
        if(at<0||at+2>this.b.length)return 'end';
        const t=this.b.readUInt16LE(at);
        if(t===0)return 'null';
        if(t===65535){
            if(at+6>this.b.length)return 'truncated declaration';
            const schema=this.b.readUInt16LE(at+2),len=this.b.readUInt16LE(at+4),end=at+6+len;
            if(schema!==1||len<4||len>60||end>this.b.length)return 'bad literal framing';
            const n=this.b.toString('latin1',at+6,end);
            return safe.has(n)?'literal '+n:'other literal';
        }
        if(t===32767)return 'wide tag';
        if(t&0x8000){
            const n=this.classes.get(t&0x7fff);
            return n?'class '+n:'unregistered class';
        }
        const record=this.objects.get(t);
        return record?'reference '+record.kind:'unallocated reference';
    }
    object(expected=null){
        const start=this.p,t=this.u16();
        if(!t){
            if(expected)this.stop('null where typed object expected',start);
            this.mark(start,this.p,'nullObjectTag');
            return null;
        }
        let name;
        if(t===65535){
            const schema=this.u16(),n=this.u16();
            if(schema!==1||n<4||n>60)this.stop('class declaration framing',start);
            const a=this.take(n),s=this.b.toString('latin1',a,a+n);
            if(!safe.has(s))this.stop('unregistered literal class',start);
            this.classes.set(this.next++,s);name=s;
        }else if(t===32767){
            const q=this.u32();
            if(q&0x80000000)name=this.classes.get(q&0x7fffffff);
            else return this.backref(q,expected,start);
        }else if(t&0x8000)name=this.classes.get(t&0x7fff);
        else return this.backref(t,expected,start);
        if(!name)this.stop('unregistered short class tag',start);
        if(expected&&expected!==name)this.stop('typed object has a different class',start);
        this.mark(start,this.p,t===65535?'classDeclaration':'classReference');
        const record={kind:name,index:this.next++,start};
        this.objects.set(record.index,record);this.stack.push(record);
        if(this.stack.length>100)this.stop('object depth limit');
        this.body(record);
        this.stack.pop();record.end=this.p;
        return record;
    }
    backref(t,expected,start){
        const o=this.objects.get(t);
        if(!o)this.stop('unallocated object reference',start);
        if(expected&&o.kind!==expected)this.stop('object reference has another class',start);
        this.mark(start,this.p,'objectReference');
        this.checkedRefs++;
        return o;
    }
    surface(){
        const a=this.p,o=this.object();
        if(!o||!(o.kind in nameWords))this.stop('surface-name class required',a);
        return o;
    }
    body(o){
        switch(o.kind){
        case 'FaceIdHolderBase': {
            const a=this.p,n=this.u32();o.word=n;
            this.mark(a,this.p,'holderSlotCount');
            if(n<1||n>2000)this.stop('holder count outside checked range',o.start);
            o.names=[];o.slots=[];
            for(let i=0;i<n+this.mode.countShift;i++){
                const at=this.p,name=this.object();
                if(name&&!Object.hasOwn(nameWords,name.kind))this.stop('holder slot outside naming classes',at);
                o.names.push(name?.kind??null);o.slots.push(name);
            }
            if(this.mode.lastNull&&o.names.at(-1)!==null)this.stop('holder array lacks terminal null',this.p);
            this.holders.push(o);return;
        }
        case 'moCStringHandle_c':o.span=this.cstring();return;
        case 'moExtObject_c':{
            o.handles=[this.object('moCStringHandle_c'),this.object('moCStringHandle_c')];
            const flagsAt=this.p;
            const flag=this.u8(),unknown=this.u16();
            if(flag!==2&&flag!==3||unknown!==0)this.stop('external-document flags',flagsAt);
            this.take(4);
            this.mark(flagsAt,this.p,'externalFlagsAndWordsUnknown');
            for(let i=0;i<(this.code>=13000?3:2);i++)this.cstring();
            const prefix=this.take(this.code>=14000?18:17);
            this.mark(prefix,this.p,'externalInlineWordsUnknown');
            o.config=this.cstring();
            const tail=this.take(this.mode.docTail);
            this.mark(tail,this.p,'externalFollowingWordsUnknown');
            this.documents.push(o);return;
        }
        case 'moFR_c':
            o.doc=this.object('moExtObject_c');
            o.featureAt=this.p;
            o.feature=this.u32();o.savedSecond=this.u32();
            if(!o.feature||o.feature>1e6||o.savedSecond<725846400||o.savedSecond>=2145916800)
                this.stop('feature pair outside checked range',o.featureAt);
            this.mark(o.featureAt,o.featureAt+4,'referencedFeatureId');
            this.mark(o.featureAt+4,this.p,'featureStoredSecondUnknown');
            this.links.push(o);return;
        default:{
            if(!(o.kind in nameWords))this.stop('unregistered name handler',o.start);
            o.ctx=this.object();
            o.feature=this.object('moFR_c');
            o.selectorAt=this.p;
            o.selector=Array.from({length:nameWords[o.kind]},()=>this.i32());
            this.mark(o.selectorAt,this.p,'signedSelectorWords');
            const hasChild=(o.kind==='moSimpleSurfIdRep_c'&&!o.ctx&&this.mode.simpleChild)||
                (/^mo(?:EndFace|FromSktEnt)/.test(o.kind)&&
                    (this.mode.endChild==='null-or-surface'?
                        this.peek()==='null'||this.peek().endsWith('SurfIdRep_c'):this.mode.endChild));
            if(hasChild)o.child=this.object();
            this.names.push(o);return;
        }}
    }
}
const declaredType={moEndFaceSurfIdRep_c:40,moFilletSurfIdRep_c:72,moFromSktEntSurfIdRep_c:74,
    moSimpleSurfIdRep_c:77,moEndFace3IntSurfIdRep_c:81,moFromSktEnt3IntSurfIdRep_c:83};
function nativeMap(raw,dir,replayed){
    const L=new Map(),table={partitions:0,readable:0,nativeNameRows:0};
    const text=v=>Array.isArray(v)?v.join(''):v;
    for(const e of dir.filter(e=>/(?:^|\/)Config-\d+-Partition$/.test(e.name))){
        table.partitions++;
        const config=Number(/Config-(\d+)-Partition$/.exec(e.name)[1]);
        for(const s of P.sections(frame(raw,e),0).out.filter(s=>s.kind==='partition')){
            const parsed=XT.parse(Buffer.from(s.body),true);
            if(parsed.error)continue;
            table.readable++;
            const by=new Map(parsed.nodes.map(n=>[n.index,n]));
            for(const n of parsed.nodes){
                const face=by.get(n.values.owner);
                if(n.type!==81||face?.type!==14)continue;
                if(text(by.get(by.get(n.values.definition)?.values.identifier)?.values.string)!=='FACE_ID_2001')continue;
                const v=by.get(n.values.fields[2])?.values?.values;
                if(!v||v.length<5)continue;
                const k=[v[1],v[2]>>>0].join(':');
                if(!L.has(k))L.set(k,[]);
                L.get(k).push({config,selector:Array.from(v).slice(4),type:v[0],id:face.values.node_id??face.index});
                table.nativeNameRows++;
            }
        }
    }
    const types={},sides=[],b=replayed.b;
    const near={featureTimeAndSelector:{},selectorOnly:{}};
    for(const off of [-4,-2,0,2,4]){
        near.featureTimeAndSelector[off]=0;
        near.selectorOnly[off]=0;
    }
    const compare=(a,target)=>a.length===target.length&&a.every((q,i)=>q===target[i]);
    const tallies=()=>({nonNullSlots:0,distinctObjects:0,pairHits:0,nameHits:0,knownNativeTypeHits:0,
        uniqueNativeFaceHits:0,pairsWithAtLeastOneHit:0,pairsWithAllSlotsHit:0});
    const sideResult={A:tallies(),B:tallies()};
    const distinct={A:new Set(),B:new Set()};
    const pairSideSummary={neither:0,both:0,onlyA:0,onlyB:0};
    for(let h=0;h<replayed.holders.length;h+=2){
        const pairFlags=[];
        for(const [j,side] of ['A','B'].entries()){
            const holder=replayed.holders[h+j];
            const check=sideResult[side];
            const names=holder.slots.filter(Boolean);
            let successes=0;
            for(const o of names){
                check.nonNullSlots++;
                distinct[side].add(o.index);
                const f=o.feature;
                const key=[f.feature,f.savedSecond].join(':');
                const candidates=L.get(key)??[];
                const filtered=candidates.filter(n=>compare(o.selector,n.selector));
                check.pairHits+=Number(candidates.length>0);
                check.nameHits+=Number(filtered.length>0);
                successes+=Number(filtered.length>0);
                const type=declaredType[o.kind];
                check.knownNativeTypeHits+=Number(type!==undefined&&filtered.some(r=>r.type===type));
                check.uniqueNativeFaceHits+=Number(new Set(filtered.map(r=>r.config+':'+r.id)).size===1);
                const hits=types[o.kind]??={slots:0,pairHits:0,selectorHits:0,typedNativeHits:0,matchedNativeTypes:{}};
                hits.slots++;
                hits.pairHits+=Number(candidates.length>0);
                hits.selectorHits+=Number(filtered.length>0);
                hits.typedNativeHits+=Number(type!==undefined&&filtered.some(r=>r.type===type));
                for(const c of new Set(filtered.map(r=>r.type)))hits.matchedNativeTypes[c]=(hits.matchedNativeTypes[c]??0)+1;
                for(const shift of [-4,-2,0,2,4]){
                    const a=f.featureAt+shift;
                    if(a<0||a+8>b.length)continue;
                    const k=[b.readUInt32LE(a),b.readUInt32LE(a+4)].join(':');
                    near.featureTimeAndSelector[shift]+=Number((L.get(k)??[]).some(r=>compare(o.selector,r.selector)));
                    const s=o.selectorAt+shift;
                    if(s<0||s+4*o.selector.length>b.length)continue;
                    const vals=Array.from({length:o.selector.length},(_,i)=>b.readInt32LE(s+i*4));
                    near.selectorOnly[shift]+=Number(candidates.some(n=>compare(vals,n.selector)));
                }
            }
            check.pairsWithAtLeastOneHit+=Number(successes>0);
            check.pairsWithAllSlotsHit+=Number(successes>0&&successes===names.length);
            pairFlags.push(successes>0);
        }
        pairSideSummary[pairFlags[0]?(pairFlags[1]?'both':'onlyA'):(pairFlags[1]?'onlyB':'neither')]++;
    }
    sideResult.A.distinctObjects=distinct.A.size;sideResult.B.distinctObjects=distinct.B.size;
    return {table,sides:sideResult,pairSideSummary,byLiteralClass:types,shiftControls:near};
}
function tailShape(replay,start){
    const b=replay.b,base=b.subarray(start),zero=[];
    for(let p=0;p<base.length;){
        if(base[p]){p++;continue;}
        const a=p;while(p<base.length&&!base[p])p++;
        if(p-a>=2)zero.push([a,p]);
    }
    const wideStrings=[];
    for(let i=base.indexOf(wide);i!==-1;i=base.indexOf(wide,i+1)){
        if(i+4>base.length)continue;
        let p=i+3,n=base[p++];
        if(n===255&&p+2<=base.length){n=base.readUInt16LE(p);p+=2;}
        if(n===65535&&p+4<=base.length){n=base.readUInt32LE(p);p+=4;}
        if(n<1000&&p+2*n<=base.length)wideStrings.push({start:i,end:p+2*n,units:n});
    }
    const objectTags=[];
    for(let i=0;i+2<=base.length;i++){
        const next=replay.peek(start+i);
        if(next.startsWith('literal ')||next.startsWith('class '))objectTags.push([i,next]);
    }
    return {start,bytes:base.length,zeroRanges:zero,wideStrings,objectTags};
}
function run(b,code,mode){
    const replay=new Replay(b,code,mode),roots=b.readUInt32LE(0);
    let stop=null,top=0;
    const pairRanges=[];
    replay.mark(0,4,'pairCount');
    let tail=null;
    try{
        if(roots<1||roots>50000)replay.stop('root count outside checked range',0);
        for(let i=0;i<roots+mode.rootShift;i++){
            const start=replay.p;
            replay.take(mode.pairLead);
            replay.mark(start,replay.p,'pairKeyUnknown');
            const a=replay.object('FaceIdHolderBase'),c=replay.object('FaceIdHolderBase');
            pairRanges.push([start,a.start,a.end,c.end]);top++;
        }
        const tailAt=replay.p,doc=replay.object('moExtObject_c');
        tail={start:tailAt,end:doc.end,bytes:doc.end-tailAt,kind:doc.kind};
        if(replay.p!==b.length)replay.stop('bytes after final document object');
    }catch(e){if(!(e instanceof Stop))throw e;stop={reason:e.reason,offset:e.at,stack:replay.stack.map(o=>[o.kind,o.start]),
        next:replay.peek(e.at),nearby:Array.from({length:12},(_,i)=>i*2-6).map(d=>[d,replay.peek(e.at+d)]).filter(([,n])=>/HolderBase|SurfIdRep/.test(n))};}
    return {mode,rootCountWord:roots,rootsCompleted:top,cursor:replay.p,stop,tail,pairRanges,
        support:{classCount:replay.classes.size,objectCount:replay.objects.size,holders:replay.holders.length,
            names:replay.names.length,links:replay.links.length,documents:replay.documents.length,
            boundedCStrings:replay.strings.length,checkedBackReferences:replay.checkedRefs},replay};
}
const modes=[];
for(const countShift of [0,-1,1])for(const pairLead of [4,2,0,6,8])
    for(const lastNull of [true,false])modes.push({countShift,pairLead,lastNull,rootShift:0,docTail:12,simpleChild:false,endChild:false});
for(const rootShift of [-1,1])modes.push({countShift:0,pairLead:4,lastNull:true,rootShift,docTail:12,simpleChild:false,endChild:false});
for(const docTail of [10,14])modes.push({countShift:0,pairLead:4,lastNull:true,rootShift:0,docTail,simpleChild:false,endChild:false});
for(const [simpleChild,endChild] of [[true,false],[false,true],[false,'null-or-surface']])
    modes.push({countShift:0,pairLead:4,lastNull:true,rootShift:0,docTail:12,simpleChild,endChild});
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(root,f)),sha=hash(raw);
    if(!pending.delete(sha))continue;
    const dir=M.readDirectory(raw),e=dir.find(q=>/(?:^|\/)MBLinkData$/.test(q.name)),b=frame(raw,e);
    const codes=[...new Set(dir.flatMap(q=>[...q.name.matchAll(/(?:^|\/)_MO_VERSION_(\d+)\//g)].map(a=>+a[1])))];
    assert.equal(codes.length,1);
    const tested=modes.map(m=>run(b,codes[0],m));
    tested.sort((a,b)=>a.mode.rootShift===b.mode.rootShift?(Number(!!a.stop)-Number(!!b.stop)||
        b.rootsCompleted-a.rootsCompleted||b.cursor-a.cursor):Math.abs(a.mode.rootShift)-Math.abs(b.mode.rootShift));
    const [best]=tested;
    assert(!best.stop&&best.rootsCompleted===best.rootCountWord&&best.cursor===b.length);
    const native=nativeMap(raw,dir,best.replay);
    const keys=best.pairRanges.map(([start])=>b.readUInt32LE(start));
    const pairKeyStructure={unique:new Set(keys).size,allNondecreasing:keys.every((r,i)=>i===0||r>=keys[i-1]),
        allIncreaseByOne:keys.every((r,i)=>i===0||r===keys[i-1]+1),zeros:keys.filter(x=>!x).length,distinctLow:[...new Set(keys.filter(x=>x<=10))].sort((a,b)=>a-b)};
    const tail=tailShape(best.replay,best.tail.start);
    const atlasRanges=best.replay.fields;
    let cursor=0;
    for(const [a,z] of atlasRanges){assert(a===cursor&&a<z);cursor=z;}
    assert.equal(cursor,b.length);
    rows.push({sha,saveCode:codes[0],bytes:b.length,native,atlasRanges,
        prefix4:4,pairKeyStructure,tail,
        bestHolders:best.replay.holders.map(o=>({start:o.start,end:o.end,word:o.word,children:o.names.length,nulls:o.names.filter(x=>x===null).length})),
        trials:tested.map(({replay,pairRanges,...q},i)=>i?{...q,pairRangesCount:pairRanges.length}:{...q,pairRanges})});
}
assert.equal(pending.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.sha.localeCompare(b.sha)),null,2));
