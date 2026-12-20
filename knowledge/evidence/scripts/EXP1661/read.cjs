'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [R,ROOT,EX]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex');
const excluded=new Set(JSON.parse(fs.readFileSync(EX)));
const seen=new Set(),result=[];
const sig=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
const material=sig('moMaterial_c'),density=sig('moDensityParameter_c'),part=sig('uoPart_c'),model=sig('uoModelData_c'),hatch=sig('gcXhatch_c');
function offsets(b,p){
    const out=[];
    for(let k=b.indexOf(p);k>=0;k=b.indexOf(p,k+1))out.push(k);
    return out;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),hash=sha(raw);
    if(excluded.has(hash)||seen.has(hash))continue;
    seen.add(hash);
    const a=M.isOLE2(raw)?O.read(raw):null,entries=a?a.entries.filter(e=>e.type===2):M.readDirectory(raw);
    if(!entries)continue;
    const ht=entries.find(e=>/^(?:Contents\/)?History$/i.test(e.name));
    if(!ht)continue;
    const open=e=>{
        if(a)return Buffer.from(a.stream(e));
        const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);return b;
    };
    const h=H.saved([ht.name],n=>{assert.equal(ht.name,n);return open(ht);});
    const c=h.version??h.history.at(-1)?.version;
    if(!c||c>6000)continue;
    const forms=[],unjoined=[];
    for(const [i,e] of entries.entries()){
        const d=e.name.match(/^(?:Contents\/)?(Config-(\d+)|Definition)$/);
        if(!d)continue;
        const b=open(e);
        for(const o of offsets(b,density)){
            if(!b.subarray(o-material.length,o).equals(material))continue;
            const ds=o+density.length;
            if(ds+38>b.length||b.readUInt16LE(ds)!==0||b.readInt32LE(ds+10)!==-1)continue;
            const after=[[16,0],[20,0],[20,9],[24,0]].flatMap(([off,extra])=>{
                const q=ds+off, p=q+9+extra;
                if(!Number.isFinite(b.readDoubleLE(q))||b.readDoubleLE(q)<=0||b.readDoubleLE(q)>1e6||b[q+8]!==0)return [];
                const type=b.subarray(p,p+part.length).equals(part)?'uoPart':
                           b.subarray(p,p+model.length).equals(model)?'uoModelData':null;
                if(!type||extra&&type!=='uoPart')return [];
                if(type==='uoPart'&&(c===3400?off!==24||extra!==0:off!==20||extra!==9))return [];
                const n=p+(type==='uoPart'?part.length:model.length);
                return [{at:q,offset:off,extra,bodyPrefixDigest:sha(b.subarray(ds,q+9)),
                  valueWord:b.subarray(q,q+8).toString('hex'),shiftValueWords:[-4,-2,2,4].map(d=>b.subarray(q+d,q+d+8).toString('hex')),kind:type,atTag:p,end:n,remaining:b.length-n,value:b.readDoubleLE(q),
                  shifted:[-4,-2,2,4].filter(d=>b.subarray(p+d,n+d).equals(type==='uoPart'?part:model)),
                  payloadWord:n+38===b.length?b.readUInt32LE(n+34):null,allZeroTail:n+10===b.length&&b.subarray(n).equals(Buffer.alloc(10))}];
            });
            if(!after.length)unjoined.push({i,density:o,ds,c,partAt:offsets(b,part).filter(t=>t>ds).slice(0,2),
                modelAt:offsets(b,model).filter(t=>t>ds).slice(0,2),endsBeforeLaterDecl:ds+29,
                widerGuardValue:b.readDoubleLE(ds+20),legacyMaterialPrefix:sha(b.subarray(ds,ds+29)),earlierHatch:offsets(b,hatch).filter(t=>t<o).at(-1)??null});
            if(after.length)forms.push({i,config:d[2]===undefined?null:Number(d[2]),source:d[1]==='Definition'?'definition':'numbered',material:o-material.length,density:o,ds,
                lastHatch:offsets(b,hatch).filter(k=>k<o).at(-1)??null,results:after});
        }
    }
    const terminalBodies=[];
    if(c<=1950&&a){
        const old=entries.filter(e=>/^(?:Config-\d+-Body|Default)$/i.test(e.name));
        const found=P.legacyBody(Object.fromEntries(old.map(e=>[e.name,open(e)])));
        if(found){
            const g=X.parse(found.inner,true);
            assert(!g.error&&g.terminated&&g.consumed===g.total);
            terminalBodies.push({scope:found.name==='Default'?null:Number(found.name.match(/Config-(\d+)/)[1]),
                faces:g.nodes.filter(n=>n.name==='FACE').length,
                highest:g.nodes.filter(n=>n.name==='BODY').map(n=>n.values.highest_node_id??null),
                maxFaceId:Math.max(...g.nodes.filter(n=>n.name==='FACE').map(n=>n.values.node_id??0))});
        }
    }
    result.push({hash,c,forms,unjoined,body:terminalBodies,counts:entries.filter(e=>/^(?:Contents\/)?(?:Config-\d+-(?:Body|Partition)|Default)$/.test(e.name)).length});
}
console.log(JSON.stringify(result.sort((a,b)=>a.c-b.c||a.hash.localeCompare(b.hash))));
