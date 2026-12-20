'use strict';
const path=require('node:path'),assert=require('node:assert/strict'),readline=require('node:readline');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,MODE]=process.argv.slice(2);
const X=require(path.resolve(R)+'/src/parasolid/xt'),P=require(path.resolve(R)+'/src/parasolid/partition');
const sha=b=>createHash('sha256').update(b).digest('hex'),key=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const allow={
    BODY_IN_LIGHTWEIGHT_PERM:{owner:12,value:'membership'},
    FACE_ID_2001:{owner:14,value:'faceName'},
    EDGE_ID_2001:{owner:16,value:'edgeName'},
    LAST_BODY_MODIFYING_FEATURE_ID:{owner:12,value:'lastModifier'}
};
const counts={},shapes={},controls={},rows=[];
const bump=(d,k,n=1)=>{d[k]=(d[k]??0)+n};
function measure(g,raw){
    const d=new DataView(raw.buffer,raw.byteOffset,raw.length),le=g.header.littleEndian;
    const N=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),indices=new Map(),sizes=new Map();
    for(const s of g.spans){
        if(s.node!==undefined){
            const m=fields.get(s.node)??new Map();
            assert(!m.has(s.label));m.set(s.label,s);fields.set(s.node,m);
        }else if(s.label==='node_index')indices.set(s.value,s);
        else if(s.label==='variable_length')sizes.set(s.end,s);
    }
    const uses=new Map(), witnesses=[],byLabel={}, duplicate=new Map(), scalarCases=[];
    assert.equal(le,false);
    const pick=(n,k)=>fields.get(n.index)?.get(n.name+'.'+k);
    function pointer(start,w){
        if(start<0||start+w>raw.length)return null;
        const t=d.getInt16(start,le);
        if(t>0&&w===2)return t-1;
        if(t>=0||w!==4)return null;
        const u=d.getInt16(start+2,le);
        return u>0?u*32767-t-1:null;
    }
    function header(n){
        assert.equal(d.getInt16(n.start,le),n.type);
        const q=indices.get(n.index);
        assert(q&&q.start>=n.start+2&&q.end<=n.end);
        assert.equal(pointer(q.start,q.end-q.start),n.index);
        if(n.length===null)return null;
        const s=sizes.get(q.start);
        assert(s&&s.start>=n.start+2&&s.end-s.start===4);
        assert.equal(d.getInt32(s.start,le),n.length);
        return s;
    }
    function pvalues(span,node){
        assert(span?.kind==='p');
        let p=span.start;
        return [span.value].flat().map(v=>{
            assert(p+2<=span.end);
            const w=d.getInt16(p,le)<0?4:2;
            assert.equal(pointer(p,w),v);
            const res=[p,p+w,v];
            assert(res[1]<=span.end&&span.start>=node.start&&span.end<=node.end);
            p+=w;
            if(v!==0&&w===4)bump(controls,'longRawPointer');
            return res;
        }).map((x,i,arr)=>{if(i+1===arr.length)assert.equal(p,span.end);return x;});
    }
    function emit(s,label,n,expect=[]){
        if(!s||s.start===s.end)return;
        const row=[s.start,s.end,'nativeAttribute.'+label,n.index];
        const prior=uses.get(s.start);
        if(prior)assert.deepEqual(prior,row);
        else uses.set(s.start,row);
        if(expect.length)witnesses.push([s.start,s.end,s.kind,expect]);
    }
    for(const n of g.nodes){
        if(n.type!==81)continue;
        const def=N.get(n.values.definition);
        if(!def){bump(counts,'unresolvedDefinition');continue;}
        if(def.type!==80){bump(counts,'wrongDefinitionType');continue;}
        const id=N.get(def.values.identifier);
        if(!id){bump(counts,'unresolvedIdentifier');continue;}
        if(id.type!==79){bump(counts,'wrongIdentifierType');continue;}
        const name=id.values.string;
        if(!Object.hasOwn(allow,name))continue;
        const rule=allow[name];
        bump(counts,name+'.candidate');
        const owner=N.get(n.values.owner);
        if(!owner||owner.type!==rule.owner){
            bump(counts,name+(owner?'.wrongOwnerType':'.unresolvedOwner'));continue;
        }
        const fs=n.values.fields??[];
        const payload=fs.map(x=>N.get(x));
        const length=payload.map(q=>q?[q.type,q.length??0]:[0,0]);
        bump(shapes,name+':'+JSON.stringify([def.values.fields,length]));
        const face=rule.owner===14, scalar=rule.owner===12;
        const expected=face?[9,9,1,1]:[9,1];
        const idxs=face?[2,3]:[1], begin=face?2:1;
        if(JSON.stringify(def.values.fields)!==JSON.stringify(expected)||fs.length!==expected.length||
           !fs.slice(0,begin).every(x=>x===0)||
           !idxs.every(j=>fs[j]===0?scalar:payload[j]?.type===82)){
            bump(counts,name+'.refusedDeclaredShape');continue;
        }
        if(!scalar&&!(face?payload[2].length>=5&&payload[3].length>=2:payload[1].length===1)){
            bump(counts,name+'.refusedPayloadWidth');continue;
        }
        bump(byLabel,name);
        const k=owner.index+':'+name;
        const a=duplicate.get(k)??[];
        a.push(payload.map(q=>q?.values.values??null));
        duplicate.set(k,a);
        const countN=header(n),defCount=header(def),countName=header(id);header(owner);
        assert.equal(n.length,expected.length);
        assert.equal(def.length,expected.length);
        const kindCodes=pick(def,'fields');
        assert.equal(kindCodes.kind,'u');
        assert.equal(kindCodes.end-kindCodes.start,expected.length);
        assert(raw.subarray(kindCodes.start,kindCodes.end).equals(Buffer.from(expected)));
        const text=pick(id,'string');
        assert.equal(text.kind,'c');
        assert.equal(text.end-text.start,name.length);
        assert(raw.subarray(text.start,text.end).equals(Buffer.from(name,'ascii')));
        const allPointers=[];
        const ptr=(m,f,role)=>{
            const s=pick(m,f),values=pvalues(s,m);
            assert.equal(values.length,[s.value].flat().length);
            emit(s,role,m);
            allPointers.push(...values);
        };
        ptr(n,'definition','definitionRef');
        ptr(n,'owner','ownerRef');
        ptr(def,'identifier','identifierRef');
        ptr(n,'fields','valueRefs');
        emit(countN,'valueRefCountBE32',n);
        emit(defCount,'definitionKindCountBE32',def);
        emit(kindCodes,'definitionKindsU8',def);
        emit(countName,'literalNameLength',id);
        emit(text,'literalName',id);
        if(scalar&&fs[1]===0)bump(counts,name+'.noScalarPayload');
        for(const [slot,v] of payload.entries())if(v?.type===82){
            const gCount=header(v),s=pick(v,'values');
            assert(s&&s.kind==='d'&&Array.isArray(s.value));
            assert.equal(s.end-s.start,4*s.value.length);
            assert.equal(v.length,s.value.length);
            const words=s.value.map((x,j)=>{
                const Y=d.getInt32(s.start+j*4,le);
                assert.equal(Y===-32764?null:Y,x);
                return Y;
            });
            bump(counts,name+'.INT_VALUES');
            const isScalar=rule.owner===12;
            if(isScalar&&(slot!==1||fs[0]!==0||v.length!==1)){
                bump(counts,name+'.refusedScalarShape');continue;
            }
            if(name==='BODY_IN_LIGHTWEIGHT_PERM'&&words[0]!==0&&words[0]!==1){
                bump(counts,name+'.refusedScalarValue');continue;
            }
            if(isScalar&&words[0]===-32764){
                bump(counts,name+'.refusedNullValue');continue;
            }
            const family=rule.value+(face?(slot===2?'.primary':'.companion'):'');
            if(isScalar){
                bump(counts,name+'.acceptedScalarPayload');
                if(name==='BODY_IN_LIGHTWEIGHT_PERM')bump(counts,name+'.value'+words[0]);
                scalarCases.push([name,n.index,owner.index,v.index,s.start,s.end,words[0]]);
            }
            emit(gCount,family+'.wordCountBE32',v);
            const typeField=family+(isScalar?'.scalarBE32':'.wordsBE32');
            emit(s,typeField,v,words);
        }
        for(const shift of [-4,-2,2,4]){
            bump(controls,'wholeChainAlternatives');
            if(allPointers.length&&allPointers.every(([a,b,v])=>pointer(a+shift,b-a)===v)){
                bump(controls,'allChainPointersShiftMatch');
                if(text.start+shift>=0&&text.end+shift<=raw.length&&raw.subarray(text.start+shift,text.end+shift).equals(Buffer.from(name,'ascii')))
                    bump(controls,'wholeChainShiftMatches');
            }
        }
    }
    for(const [key,v] of duplicate)if(v.length>1){
        bump(counts,'duplicateOwnerAndName');
        bump(counts,'duplicateOwnerAndNameExtra',v.length-1);
        bump(counts,new Set(v.map(x=>JSON.stringify(x))).size>1?'differingDuplicatePayload':'equalDuplicatePayload');
        bump(counts,key.split(':')[1]+'.duplicateOwnerAndName');
    }
    for(const [a,b,kind,v] of witnesses)for(const shift of [-4,-2,2,4]){
        bump(controls,'integerBlockAlternatives');
        if(a+shift>=0&&b+shift<=raw.length&&v.every((x,j)=>d.getInt32(a+shift+4*j,le)===x))
            bump(controls,'integerBlockShiftMatches');
    }
    const spans=[...uses.values()].sort((a,b)=>a[0]-b[0]);
    assert(spans.every((x,j)=>!j||x[0]>=spans[j-1][1]));
    for(const [a,b] of spans){bump(counts,'verifiedSpans');bump(counts,'verifiedBytes',b-a);}
    return {spans,byLabel,scalarCases};
}
async function main(){
 for await(const line of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
    bump(counts,'RFStreams');
    const [h,i,c,data]=JSON.parse(line),b=Buffer.from(data,'base64');
    let rf=null;
    for(let q=b.indexOf(key);q>=0;q=b.indexOf(key,q+1)){
        if(q<4)continue;
        const a=q-4,end=q+b.readUInt32LE(a);
        if(end>b.length||end-q>8388608)continue;
        const p=P.sections(b.subarray(0,end),a,codec);
        if(p.error||p.out.length!==1)continue;
        const [s]=p.out;
        if(s.kind!=='plain'&&s.kind!=='partition')continue;
        const t=Buffer.from(s.body),g=X.parse(t,true);
        if(g.error||!g.terminated||g.consumed!==g.total)continue;
        bump(counts,'completeNativeFrames');
        const {spans,byLabel,scalarCases}=measure(g,t);
        if(spans.length)bump(counts,'framesWithTypedChains');
        if(!rf)rf=sha(b);
        const row={h,i,c,a,end,rf,width:t.length,expanded:sha(t),le:g.header.littleEndian,
                   fieldsCount:spans.length,digest:sha(JSON.stringify(spans)),labels:byLabel,scalarCases};
        if(MODE==='orig')row.fields=spans;
        rows.push(row);
    }
 }
 console.log(JSON.stringify({counts,shapes,controls,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)}));
}
main().catch(e=>{console.error(e.stack);process.exitCode=1;});
