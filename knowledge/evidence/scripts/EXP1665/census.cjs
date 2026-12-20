'use strict';
const fs=require('node:fs'),path=require('node:path'),readline=require('node:readline');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const R=path.resolve(process.argv[2]);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex'),G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const scopes=new Map(),counts={},rows=[];
const add=k=>{counts[k]=(counts[k]??0)+1};
async function main(){
    for await(const line of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
        const [h,i,c,data]=JSON.parse(line),b=Buffer.from(data,'base64');
        add('ordinaryRFStreams');
        if(b.includes(G))add('RFStreamsWithGUID');
        for(let q=b.indexOf(G);q>=0;q=b.indexOf(G,q+1)){
            add('guid');
            if(q<4)continue;
            const a=q-4,end=q+b.readUInt32LE(a);
            if(end>b.length||end-q>8388608){add('outsideBoundedFrameGuard');continue;}
            const p=P.sections(b.subarray(0,end),a,codec);
            if(p.error||p.out.length!==1){add('sectionRefused');continue;}
            const [s]=p.out;
            add(s.kind);
            if(s.kind!=='plain'&&s.kind!=='partition')continue;
            const inner=Buffer.from(s.body),g=X.parse(inner,true);
            if(g.error||!g.terminated||g.consumed!==g.total){add('nativeParseRefused');continue;}
            add('nativeComplete');
            const body=g.nodes.filter(n=>n.name==='BODY'),face=g.nodes.filter(n=>n.name==='FACE');
            if(face.length||!body.length||body.some(n=>n.values.body_type!==2))continue;
            add('zeroFaceWireFrames');
            const N=new Map(g.nodes.map(n=>[n.index,n]));
            const edges=g.nodes.filter(n=>n.name==='EDGE');
            const curves=edges.map(e=>[e.index,N.get(e.values.curve)?.name??'null']);
            const fins=g.nodes.filter(n=>n.name==='FIN'),verts=g.nodes.filter(n=>n.name==='VERTEX');
            rows.push({h,i,c,a,end,innerLength:inner.length,inner:sha(inner),rf:sha(b),
                kind:s.kind,bodies:body.map(x=>x.index),curves,fins:fins.length,verts:verts.length,
                unresolved:g.unresolved??[]});
            if(!scopes.has(h))scopes.set(h,new Set());scopes.get(h).add(i);
        }
    }
    counts.filesWithWireFrames=scopes.size;
    counts.RFStreamsWithWireFrames=[...scopes.values()].reduce((n,x)=>n+x.size,0);
    console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)}));
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
