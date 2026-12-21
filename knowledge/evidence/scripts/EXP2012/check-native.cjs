'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const P=require(path.resolve(process.argv[2],'src/parasolid/partition'));
const {inflateSync,inflateRawSync}=require('node:zlib');
const codec={inflate:inflateSync,inflateRaw:inflateRawSync};
const sha=b=>createHash('sha256').update(b).digest('hex');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(p=>path.resolve(p));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const I=JSON.parse(fs.readFileSync(INPUT)).rows;
const byFile=new Map();
for(const q of I){const a=byFile.get(q.h)??[];a.push(q);byFile.set(q.h,a);}
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const out=[];
function sourceDigests(A,cfg,kind){
    const name=A.names.find(n=>kind==='primary'?
        new RegExp('^(?:Contents/)?(?:Config-'+cfg+'-Partition'+(cfg===0?'|Partition':'')+')$','i').test(n):
        new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
    if(!name)return [];
    const b=A.read(name);
    if(kind==='primary')return P.sections(b,0,codec).out.map(q=>sha(q.body));
    const dig=[];
    const G=Buffer.from(P.GUID);
    for(let p=b.indexOf(G);p>=4;p=b.indexOf(G,p+1)){
        const z=p+b.readUInt32LE(p-4);
        if(z>b.length)continue;
        const chain=P.sections(b.subarray(0,z),p-4,codec);
        if(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind))dig.push(sha(chain.out[0].body));
    }
    return dig;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex'),scope=byFile.get(h);
    if(!scope)continue;
    byFile.delete(h);
    const base=L.archive(raw);
    const A={...base,names:base.names.filter(n=>safe.test(n)),read(n){assert.ok(safe.test(n));return base.read(n);}};
    const ids=[...new Set(A.names.map(n=>Number(n.match(/Config-(\d+)/)?.[1]??0)))].sort((a,b)=>a-b);
    const graphs=L.sourceRows(A,{ids},false), index=new Map();
    for(const cfg of ids){
        const g=graphs.get(cfg);
        const parts=[...g.primary.slice(0,1).map(x=>['primary',x]),...g.local.map(x=>['local',x])];
        const use=[];
        const digest={primary:g.primary.length?sourceDigests(A,cfg,'primary'):[],
                      local:g.local.length?sourceDigests(A,cfg,'local'):[]};
        for(const [kind,p]of parts){
            const x=p.parsed;
            if(!x?.terminated||x.error||x.consumed!==x.total)continue;
            const N=new Map(x.nodes.map(t=>[t.index,t]));
            const attrs=new Map();
            for(const a of x.nodes){
                if(a.type!==81||N.get(N.get(a.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
                const f=N.get(a.values.owner);
                if(f?.type!==14)continue;
                const w=a.values.fields.flatMap(j=>N.get(j)?.type===82?N.get(j).values.values:[]);
                if(w.length<5)continue;
                const v=attrs.get(f.index)??[];
                v.push([w[1],w[2]>>>0,w[0],...w.slice(4)]);attrs.set(f.index,v);
            }
            const face=x.nodes.filter(f=>f.type===14);
            for(const b of p.rows){
                if(b.atom===null||b.faces===0)continue;
                const Fs=face.filter(f=>(N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body)===b.ptr);
                assert.ok(digest[kind][p.idx]);
                use.push({kind,p:p.idx,digest:digest[kind][p.idx],atom:b.atom,ptr:b.ptr,member:b.member,faces:b.faces,
                          fs:Fs.map(f=>[f.index,f.values.node_id??null,attrs.get(f.index)??[]])});
            }
        }
        index.set(cfg,use);
    }
    for(const q of scope){
      const own=index.get(q.cfg)??[];
      const body=own.filter(b=>b.atom===q.atom&&b.member===1);
      const faces=body.flatMap(b=>b.fs.filter(f=>f[1]===q.face).map(f=>[b,f]));
      const tests=[...q.triples,...q.near].map((trip)=>{
        const rs={fieldNonzero:trip[0]!==0,footerExact:0,bodySameStampExact:0,bodyOtherStampExact:0,
          footerType77First:0,bodyStampType77First:0,seenType77:0,firstType77PositiveOnFooter:0,
          footerExactShapes:{},bodyStampExactShapes:{},allKinds:{}};
        function add(O,k){O[k]=(O[k]??0)+1;}
        function equals(X,Y){return X.length===Y.length&&X.every((x,i)=>x===Y[i]);}
        for(const [b,f]of faces)for(const [fid,stamp,type,...rest]of f[2]){
          if(fid!==q.fid||stamp!==q.stamp)continue;
          const kind=type+':'+rest.length;
          add(rs.allKinds,kind);
          if(type===77){rs.seenType77++; if(rest[0]===trip[0])rs.footerType77First++;
             if(rest[0]===trip[0]&&trip[0]!==0)rs.firstType77PositiveOnFooter++;}
          if(equals(rest,trip)){rs.footerExact++;add(rs.footerExactShapes,kind);}
        }
        for(const b of body)for(const f of b.fs)for(const [fid,stamp,type,...rest]of f[2]){
          if(fid===q.fid&&stamp===q.stamp){
            if(type===77&&rest[0]===trip[0])rs.bodyStampType77First++;
            if(equals(rest,trip)){rs.bodySameStampExact++;add(rs.bodyStampExactShapes,type+':'+rest.length);}
          }else if(equals(rest,trip))rs.bodyOtherStampExact++;
        }
        return rs;
      });
      out.push({h,c:q.c,i:q.i,cfg:q.cfg,a:q.a,z:q.z,bodies:body.length,footer:faces.length,tests});
    }
}
assert.equal(byFile.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
