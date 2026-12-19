'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zlib=require('node:zlib'),{createHash}=require('node:crypto');
const digest=b=>createHash('sha256').update(b).digest('hex');
const anchor=Buffer.from('303da383c527ce11bfd400400513bb57','hex');
const delta=(r,n)=>2*r*Math.sin(Math.PI/(2*n))**2;
const errors={
    radial:(r,k,n)=>delta(r,n),
    nativeNormal:(r,k,n)=>delta(r,n)/Math.hypot(1,k),
    chordPlane:(r,k,n)=>delta(r,n)/Math.hypot(1,k*Math.cos(Math.PI/n)),
};
function sectors(r,k,t,kind){
    if(!(r>0&&t>0&&Number.isFinite(k)))return null;
    const f=n=>errors[kind](r,k,n)<=t;
    if(f(3))return 3;
    let lo=3,hi=4;
    while(!f(hi)){if(hi>=1048576)return null;lo=hi;hi*=2;}
    while(hi-lo>1){
        const m=Math.floor((lo+hi)/2);
        if(f(m))hi=m;else lo=m;
    }
    return hi;
}
function readerAt(reader){
    const get=n=>require(path.resolve(reader,'src',n));
    const P=get('parasolid/partition'),N=get('brep/native'),M=get('container/modern'),O=get('container/ole'),
        H=get('container/history'),G=get('geom/eval'),{edgePath}=get('brep/volume');
    const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
    const picks=/^(?:Contents\/)?(?:Header2|Config-\d+-(?:Partition|ModelHeader|GhostPartition|FeatureBodies\/LocalBodies))$/;
    function extract(raw){
        const ole=M.isOLE2(raw)?O.read(raw):null;
        const list=ole?ole.entries:M.readDirectory(raw);
        if(!list)return {status:'noDirectory'};
        const es=new Map(list.map(e=>[e.name,e])),names=[...es.keys()];
        function stream(name){
            const e=es.get(name);
            if(!e)return null;
            if(ole)return Buffer.from(ole.stream(e));
            assert(e.size<=128*1024*1024);
            const q=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),
                {maxOutputLength:Math.max(1,e.size)});
            assert.equal(q.length,e.size);assert.equal(M.crc32(q),e.crc);
            return q;
        }
        const selected=Object.fromEntries(names.filter(n=>picks.test(n)).map(n=>[n,stream(n)]));
        let primary,b;
        try {
            primary=P.extractPrimary(raw,selected,codec);
            if(primary.candidates.length!==1&&primary.chosenBy!=='Header2')return {status:'ambiguousConfiguration'};
            const parsed=P.assemble(selected,primary.name,codec,{}).parsed;
            if(parsed.error)return {status:'invalidNativePartition'};
            b=N.build(parsed);
        } catch {return {status:'noNativePartition'};}
        const coneCount=b.faces.filter(f=>f.surface.type==='cone').length;
        if(!coneCount)return {status:'noCone',b};
        const n=names.find(v=>/^(?:Contents\/)?Definition$/.test(v)),def=n?stream(n):null;
        const root=def?.indexOf(anchor),header=root===16||root===20?[0,4,8,12].map(o=>def.readUInt32LE(o)):null;
        const saved=H.saved(names,stream);
        return {status:'cone',b,header,root:header?root:null,coneCount,
            saveCode:saved.version??saved.history.at(-1)?.version??null,
            writer:M.displayListsVersion(Object.fromEntries(names.map(n=>[n,null])))};
    }
    const fullCircle=e=>{
        const c=e?.curve?.type==='trimmed'?e.curve.basis:e?.curve;
        if(c?.type!=='circle'||e.v?.length&&e.v[0]!==e.v[1])return null;
        return c;
    };
    function conesAndCylinders(b){
        const out=[];
        for(const f of b.faces){
            const s=f.surface;
            if(!['cone','cylinder'].includes(s.type))continue;
            const edges=[...new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))];
            const rings=edges.map(id=>fullCircle(b.edges.get(id)));
            if(rings.length<1||rings.length>2||rings.some(c=>!c||!(c.r>0)||Math.abs(Math.abs(G.dot(c.n,s.a))-1)>1e-12))continue;
            if(s.type==='cylinder'&&rings.length!==2)continue;
            if(rings.some(c=>G.norm(G.cross(G.sub(c.c,s.p),s.a))>1e-8))continue;
            const k=s.type==='cone'?Math.tan(s.angle):0;
            if(s.type==='cone'&&(!Number.isFinite(k)||k===0))continue;
            const signed=rings.map(c=>s.r+G.dot(G.sub(c.c,s.p),s.a)*k);
            if(signed.some((v,i)=>Math.abs(Math.abs(v)-rings[i].r)>1e-8))continue;
            if(signed.length===2&&Math.sign(signed[0])!==Math.sign(signed[1]))continue;
            const apex=s.type==='cone'&&rings.length===1?G.add(s.p,G.mul(s.a,-s.r/k)):null;
            const box=[0,1,2].map(i=>{
                const supports=rings.map(c=>{
                    const a=c.r*Math.sqrt(Math.max(0,1-c.n[i]**2));
                    return [c.c[i]-a,c.c[i]+a];
                });
                if(apex)supports.push([apex[i],apex[i]]);
                return [Math.min(...supports.map(a=>a[0])),Math.max(...supports.map(a=>a[1]))];
            });
            out.push({f,s,rings,edges,k,apex,box,r:Math.max(...rings.map(c=>c.r)),small:Math.min(...rings.map(c=>c.r))});
        }
        return out;
    }
    const merger=bs=>bs.length?[0,1,2].map(i=>[Math.min(...bs.map(b=>b[i][0])),Math.max(...bs.map(b=>b[i][1]))]):null;
    const dims=b=>b?.map(([a,z])=>z-a)??null;
    function analyticFaceBox(b,f){
        if(!['plane','cone','cylinder'].includes(f.surface.type)||!f.loops.length)return null;
        const ids=[...new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))];
        if(!ids.length)return null;
        const out=[];
        for(const id of ids){
            const e=b.edges.get(id);
            if(!e)return null;
            const basis=e.curve.type==='trimmed'?e.curve.basis:e.curve;
            for(const key of e.v??[]){
                const vertex=b.vertices.get(key);
                if(vertex)out.push(vertex.p);
            }
            if(basis.type==='line'&&(e.v?.length??0)>=2)continue;
            if(basis.type!=='circle'&&basis.type!=='ellipse')return null;
            let q;
            try{q=edgePath(e,b.vertices);}catch{return null;}
            const {c,t0,t1}=q,[a,z]=[t0,t1].sort((x,y)=>x-y);
            if(!Number.isFinite(a+z)||z-a>4*Math.PI)return null;
            const v=c.type==='circle'?[c.r,c.r]:[c.r1,c.r2],Y=G.cross(c.n,c.x);
            out.push(G.curvePoint(c,a),G.curvePoint(c,z));
            for(let j=0;j<3;j++){
                const t=Math.atan2(Y[j]*v[1],c.x[j]*v[0]);
                for(let m=Math.ceil((a-t)/Math.PI);m<=Math.floor((z-t)/Math.PI);m++)out.push(G.curvePoint(c,t+m*Math.PI));
            }
        }
        return out.length?[0,1,2].map(i=>[Math.min(...out.map(x=>x[i])),Math.max(...out.map(x=>x[i]))]):null;
    }
    function envelope(b,faces){
        const byId=new Map(faces.map(x=>[x.f.id,x])),bodies=new Map();
        for(const f of b.faces){
            if(!bodies.has(f.body))bodies.set(f.body,[]);
            bodies.get(f.body).push(byId.get(f.id)?.box??analyticFaceBox(b,f));
        }
        const boxes=new Map([...bodies].map(([id,v])=>[id,v.every(Boolean)?merger(v):null]));
        const all=[...boxes.values()];
        return {body:id=>dims(boxes.get(id)),part:dims(all.every(Boolean)?merger(all):null)};
    }
    function connected(list){
        const byEdge=new Map(),byFace=new Map(list.map(x=>[x.f.id,x])),cache=new Map();
        for(const x of list)for(const id of x.edges){
            if(!byEdge.has(id))byEdge.set(id,[]);
            byEdge.get(id).push(x.f.id);
        }
        function component(first){
            if(cache.has(first))return cache.get(first);
            const seen=new Set(),queue=[first];
            while(queue.length){
                const id=queue.pop();
                if(seen.has(id))continue;
                seen.add(id);
                const x=byFace.get(id);
                for(const edge of x.edges)for(const j of byEdge.get(edge)){
                    const v=byFace.get(j);
                    if(x.f.body===v.f.body&&G.norm(G.cross(x.s.a,v.s.a))<=1e-12&&
                        G.norm(G.cross(G.sub(v.s.p,x.s.p),x.s.a))<=1e-9)queue.push(j);
                }
            }
            const group=[...seen].sort((a,b)=>a-b).map(id=>byFace.get(id));
            for(const id of seen)cache.set(id,group);
            return group;
        }
        return component;
    }
    const diameter=d=>d?Math.hypot(...d):null,maxExtent=d=>d?Math.max(...d):null;
    function predict(raw){
        const data=extract(raw);
        if(data.status!=='cone'||!data.header)return {status:data.header===null?'noDefinition':data.status,faces:[]};
        const {b,header,root,coneCount,saveCode,writer}=data;
        const list=conesAndCylinders(b),envelopes=envelope(b,list),group=connected(list);
        const d=(x,type='diag')=>{
            const q=x&&x.length?(type==='diag'?diameter:maxExtent)(x):null;
            return q>0?q:null;
        };
        const tolerance=(length,word=header[0],factor=.05)=>length>0&&word>0?factor*length/word:null;
        const score=(dom,lim,method,r=dom.r)=>sectors(r,dom.k,lim,method);
        const faces=[];
        for(const x of list.filter(y=>y.s.type==='cone')){
            const nativeBody=envelopes.body(x.f.body),nativeFace=dims(x.box),nativePart=envelopes.part;
            const bodyL=d(nativeBody),faceL=d(nativeFace),partL=d(nativePart),
                bodyMax=d(nativeBody,'max'),faceMax=d(nativeFace,'max');
            const all=group(x.f.id),bodyT=tolerance(bodyL),faceT=tolerance(faceL);
            const trial={
                bodyRadial:score(x,bodyT,'radial'),
                bodyNativeNormal:score(x,bodyT,'nativeNormal'),
                bodyChordPlane:score(x,bodyT,'chordPlane'),
                faceRadial:score(x,faceT,'radial'),
                faceChordPlane:score(x,faceT,'chordPlane'),
                partRadial:score(x,tolerance(partL),'radial'),
                bodyMaxExtentRadial:score(x,tolerance(bodyMax),'radial'),
                faceMaxExtentRadial:score(x,tolerance(faceMax),'radial'),
                bodyWord4:score(x,tolerance(bodyL,header[1]),'radial'),
                bodyWord8:score(x,tolerance(bodyL,header[2]),'radial'),
                bodyHalfBudget:score(x,tolerance(bodyL,header[0],.025),'radial'),
                bodySmallRadius:x.rings.length===2?score(x,bodyT,'radial',x.small):null,
                componentBodyRadial:bodyT?Math.max(...all.map(y=>score(y,bodyT,'radial'))):null,
                componentBodyChordPlane:bodyT?Math.max(...all.map(y=>score(y,bodyT,'chordPlane'))):null,
            };
            faces.push({face:x.f.id,body:x.f.body,mode:x.rings.length===1?'apex':'band',
                halfAngleRadians:x.s.angle,trimRadiiMetres:x.rings.map(c=>c.r),angularExtentRadians:2*Math.PI,
                faceBoxLengthsMetres:nativeFace,bodyBoxLengthsMetres:nativeBody,partBoxLengthsMetres:nativePart,
                bodyToleranceMetres:bodyT,faceToleranceMetres:faceT,component:all.map(y=>y.f.id),trial});
        }
        return {status:data.status,root,header,coneCount,saveCode,writer,faces:faces.sort((a,b)=>a.face-b.face)};
    }
    return {extract,conesAndCylinders,predict,G};
}
module.exports={readerAt,digest};
if(require.main===module){
    const [reader,...roots]=process.argv.slice(2),api=readerAt(reader);
    const seen=new Set(),scope={},files=[];
    for(const root of roots){
        const paths=fs.statSync(root).isDirectory()?fs.readdirSync(root,{recursive:true}).sort()
            .filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part')).map(x=>path.join(root,x)):[root];
        for(const f of paths){
            const raw=fs.readFileSync(f),sha=digest(raw);
            if(seen.has(sha))continue;
            seen.add(sha);
            const row=api.predict(raw);
            scope[row.status]=(scope[row.status]??0)+1;
            if(row.status==='cone'&&row.faces.length)files.push({sha,...row});
        }
    }
    console.log(JSON.stringify({scope,files:files.sort((a,b)=>a.sha.localeCompare(b.sha))},null,2));
}
