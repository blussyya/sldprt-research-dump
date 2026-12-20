'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ROOT,PROOF,MODE]=process.argv.slice(2);
const L=require(path.resolve(S,'EXP1284/native_selection.cjs')).library(path.resolve(R),path.resolve(S));
const P=require(path.resolve(R,'src/parasolid/partition')),X=require(path.resolve(R,'src/parasolid/xt'));
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.group===MODE&&r.sel?.selected!==null&&
    (r.localKeptFaces>0||r.excluded?.length||r.explicit&&r.native?.faces!==r.explicit.faces)).map(r=>[r.h,r]));
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const sha=b=>createHash('sha256').update(b).digest('hex'),G=Buffer.from(P.GUID),codec={inflate:inflateSync,inflateRaw:inflateRawSync};
function frame(b,kind){
    if(kind==='primary'){
        const v=P.sections(b,0,codec);
        return v.out[0]?.kind==='partition'?[{idx:0,s:v.out[0],tag:0,end:b.readUInt32LE(0)+4,sectionError:!!v.error}]:[];
    }
    const out=[];
    for(let p=b.indexOf(G);p>=4;p=b.indexOf(G,p+1)){
        const z=p+b.readUInt32LE(p-4);
        if(z>b.length)continue;
        const q=P.sections(b.subarray(0,z),p-4,codec);
        if(q.error||q.out.length!==1||!['partition','plain'].includes(q.out[0].kind))continue;
        out.push({idx:out.length,s:q.out[0],tag:p-4,end:z,flag:p>=14?b.readUInt32LE(p-14):null});
    }
    return out;
}
function describe(parsed,rows,body){
    const g=L.graphSections({primary:[{parsed,rows:rows.map(r=>({...r,member:r.ptr===body.ptr?1:0}))}],local:[]},'explicit');
    if(!g)return null;
    const M=g.M;
    if(M.bodies.length!==1||M.faces.length!==body.faces)return null;
    const edgeids=new Set(M.faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(x=>x.edge))));
    const vertices=new Set([...edgeids].flatMap(id=>M.edges.get(id)?.v??[]).filter(i=>i!==null));
    const tokens=[];
    for(const id of vertices){
        const v=M.vertices.get(id)?.p;
        if(!v)return null;
        const b=Buffer.alloc(24);
        v.forEach((x,i)=>b.writeDoubleLE(x,8*i));
        tokens.push(b.toString('hex'));
    }
    const pointDigest=tokens.length?sha(tokens.sort().join('')):null;
    const group=vals=>Object.fromEntries([...new Set(vals)].sort().map(x=>[x,vals.filter(y=>x===y).length]));
    return {pointDigest,vertices:vertices.size,edges:edgeids.size,
            faces:group(M.faces.map(f=>f.surface?.type??'unknown')),
            curves:group([...edgeids].map(i=>M.edges.get(i)?.curve?.type??'unknown'))};
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),m=W.get(h);
    if(!m)continue;W.delete(h);
    const base=L.archive(raw), A={...base,names:base.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return base.read(n);}};
    const ids=m.sel.ids,src=L.sourceRows(A,{ids},false), scopes=[], paired=new Map();
    for(const cfg of ids){
        const ns=src.get(cfg), rows=[];
        for(const [kind,ss] of [['primary',ns.primary.slice(0,1)],['local',ns.local]]){
            if(!ss.length)continue;
            const names=A.names.filter(n=>kind==='local'?
                new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n):
                new RegExp('^(?:Contents/)?(?:Config-'+cfg+'-Partition'+(cfg===0?'|Partition':'')+')$','i').test(n));
            assert.equal(names.length,1);
            const packed=A.read(names[0]), frames=frame(packed,kind);
            assert.equal(frames.length,ss.length);
            for(const [j,q] of frames.entries()){
                const curr=ss[j], raw=Buffer.from(q.s.body), independent=X.parse(raw,true);
                const checked=!independent.error&&independent.terminated&&independent.consumed===independent.total;
                assert.equal(checked,!!(curr.parsed?.terminated&&curr.parsed.consumed===curr.parsed.total));
                if(checked)assert.deepEqual(L.bodies(independent),curr.rows);
                if(checked&&h.startsWith('d0d61cde')&&kind==='local'&&curr.rows.some(r=>r.atom===107)){
                    const body=curr.rows.find(r=>r.atom===107);
                    const by=new Map(independent.nodes.map(x=>[x.index,x]));
                    const a=independent.nodes.filter(x=>x.type===81&&x.values.owner===body.ptr&&
                        by.get(by.get(x.values.definition)?.values.identifier)?.values.string==='BODY_IN_LIGHTWEIGHT_PERM');
                    assert.equal(a.length,1);
                    const fields=a[0].values.fields.filter(i=>by.get(i)?.type===82); assert.equal(fields.length,1); const [field]=fields;
                    const typed=by.get(field);
                    assert.equal(typed.type,82);
                    assert.deepEqual(typed.values.values,[body.member]);
                    const span=independent.spans.find(x=>x.node===field&&x.label==='INT_VALUES.values')??
                        independent.spans.find(x=>x.node===field&&x.label.endsWith('.values'));
                    assert.ok(span);
                    paired.set(cfg,{raw,span,parsed:independent,attr:a[0].index,field,member:body.member,little:independent.header.littleEndian});
                }
                rows.push({kind,j,size:packed.length,start:q.tag,end:q.end??null,expanded:raw.length,
                    checked,errorsAfterHead:q.sectionError??null,flag:q.flag??null,payloadDigest:sha(raw),
                    bodies:checked?curr.rows.filter(b=>b.faces>0).map(b=>({...b,shape:describe(independent,curr.rows,b)})):[]});
            }
        }
        scopes.push({cfg,rows});
    }
    let exactPair=null;
    if(paired.size){
        assert.equal(paired.size,2);
        const a=paired.get(0), b=paired.get(1);
        assert.equal(a.raw.length,b.raw.length);
        assert.equal(a.span.start,b.span.start);
        assert.equal(a.span.end,b.span.end);
        const diff=[];
        for(let i=0;i<a.raw.length;i++)if(a.raw[i]!==b.raw[i])diff.push(i);
        const norm=Buffer.from(a.raw);
        b.raw.copy(norm,a.span.start,b.span.start,b.span.end);
        const s=a.span.start, z=a.span.end;
        const shifted=[-4,-2,2,4].map(d=>a.raw.subarray(s+d,z+d).every((v,i)=>v===b.raw[s+d+i]));
        const types={},attrChanges={};
        const idx=new Map(a.parsed.nodes.map(x=>[x.index,x]));
        const owners=new Map();
        for(const n of a.parsed.nodes.filter(x=>x.type===81)){
            for(const f of n.values.fields.filter(f=>idx.get(f)?.type===82)){
                const label=idx.get(idx.get(n.values.definition)?.values.identifier)?.values.string;
                const prior=owners.get(f)??[];
                prior.push(label);
                owners.set(f,prior);
            }
        }
        const known=new Set(['BODY_IN_LIGHTWEIGHT_PERM','ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID',
                            'FACE_ID_2001','EDGE_ID_2001','VERTEX_ID_2001']);
        for(const i of diff){
            const x=a.parsed.spans.find(q=>q.start<=i&&i<q.end), y=b.parsed.spans.find(q=>q.start<=i&&i<q.end);
            const label=x?.label===y?.label?(x?.label??'unclassified'):'differentFraming';
            types[label]=(types[label]??0)+1;
            if(label==='INT_VALUES.values'){
                const os=owners.get(x.node)??[];
                const k=os.length===1&&known.has(os[0])?os[0]:'otherIntegerAttribute';
                attrChanges[k]=(attrChanges[k]??0)+1;
            }
        }
        exactPair={diff,types,attrChanges,onlyTypedMember:diff.every(i=>i>=s&&i<z),otherBytesEqual:norm.equals(b.raw),
                   offsets:[s,z],values:[a.member,b.member],attr:[a.attr,b.attr],field:[a.field,b.field],little:a.little,
                   shiftsEqualAcrossFiles:shifted};
    }
    out.push({exactPair,h,code:m.code,selected:m.sel.selected,seen:m.native.faces,ifIgnoreZero:m.all.faces,
        ifOnlyExplicit:m.explicit.faces,scopes});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
