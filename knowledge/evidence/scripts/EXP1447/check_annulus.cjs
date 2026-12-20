'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,F]=process.argv.slice(2).map(x=>path.resolve(x));
const q=JSON.parse(fs.readFileSync(0,'utf8'));
const digest=b=>createHash('sha256').update(b).digest('hex');
const raw=fs.readFileSync(F);assert.equal(digest(raw),q.file);
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const X=require(R+'/src/parasolid/xt'), P=require(R+'/src/parasolid/partition');
const B=require(R+'/src/brep/native'), G=require(R+'/src/geom/eval');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const A=L.archive(raw),partition=A.read(A.exact('Config-'+q.config+'-Partition'));
assert.equal(A.code,3400);
assert.deepEqual(A.names.filter(n=>/^Config-[0-9]+-Partition$/.test(n)),['Config-0-Partition']);
const {out,error}=P.sections(partition,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
assert(!error);
const states=new Map();
for(const [i,e]of out.entries()){
    if(e.kind!=='partition')continue;
    assert.equal(i,0);
    const bytes=Buffer.from(e.body),p=X.parse(bytes,true);
    assert(!p.error&&p.terminated&&p.consumed===p.total);
    states.set('primary',p);
    if(out[i+1]?.kind==='deltas'){
        const r=delta(Buffer.from(out[i+1].body),{bytes,parsed:p},X,(g,N)=>states.set(g.id,{...p,nodes:[...N.values()]}));
        assert(!r.error&&Object.keys(r.mismatch??{}).length===0);
    }
}
const tol=1e-9,U=1e-12,Z=[0,0,1],abs=Math.abs;
const circles=q.circles.slice().sort((a,b)=>a[1]-b[1]),levels=q.signedLevels;
const source=levels.flatMap((z,i)=>circles.map(([p,r],j)=>({c:[...p,z],r,i,j,z})));

function graph(p){
    const N=new Map(p.nodes.map(n=>[n.index,n])), names=new Map(), model=B.build(p);
    assert.equal(model.bodies.length,1);assert.equal(model.vertices.size,0);
    for(const n of p.nodes){
        if(n.type!==81)continue;
        const s=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
        if((Array.isArray(s)?s.join(''):s)!=='FACE_ID_2001')continue;
        const k=N.get(n.values.fields[2])?.values.values;
        if(k?.length>=5)names.set(n.values.owner,k);
    }
    const faces=new Map(model.faces.map(f=>[f.id,f]));
    const rows=new Map();
    for(const f of model.faces)
        for(const l of f.loops)
            for(const e of l.coedges){
                if(!rows.has(e.edge))rows.set(e.edge,new Set());
                rows.get(e.edge).add(f.id);
            }
    assert.equal(rows.size,model.edges.size);
    assert([...rows.values()].every(x=>x.size===2));
    return {N,names,model,faces,rows};
}
const high=(v,c)=>G.norm(G.cross(v,c));
function supports(m){
    const f=m.model.faces, centres=circles.map(x=>x[0]), max=tol;
    const caps=levels.map(z=>{
        const rows=f.filter(x=>x.surface.type==='plane'&&high(x.surface.n,Z)<=U&&abs(x.surface.p[2]-z)<=max);
        assert.equal(rows.length,1);return rows[0].id;
    });
    const sides=circles.map(([c,r])=>{
        const rows=f.filter(x=>x.surface.type==='cylinder'&&high(x.surface.a,Z)<=U&&
            Math.hypot(x.surface.p[0]-c[0],x.surface.p[1]-c[1])<=max&&abs(x.surface.r-r)<=max);
        assert.equal(rows.length,1);return rows[0].id;
    });
    return [caps,sides];
}
function rim(e,w){
    const c=e.curve;
    return c.type==='circle'&&e.v===null&&high(c.n,Z)<=U?Math.max(G.dist(c.c,w.c),abs(c.r-w.r)):Infinity;
}
function earlier(m){
    assert.equal(m.faces.size,4);assert.equal(m.model.edges.size,4);
    const [caps,sides]=supports(m);
    const full=new Map();
    for(const w of source){
        const hit=[...m.model.edges.values()].filter(e=>rim(e,w)<=tol&&m.rows.get(e.id).has(caps[w.i])&&m.rows.get(e.id).has(sides[w.j]));
        assert.equal(hit.length,1);const [e]=hit;
        full.set(e.id,w);
    }
    assert.equal(full.size,4);
    const row=[];
    for(const r of q.refs){
        const match=[...m.N.values()].flatMap(e=>{
            if(e.type!==16)return [];
            const a=m.N.get(e.values.fin),b=m.N.get(a?.values.other);
            if(a?.values.sense!=='+'||b?.values.sense!=='-')return [];
            const ids=[a,b].map(f=>m.N.get(f.values.loop)?.values.face);
            const w=ids.map(i=>m.names.get(i));
            return w.every((x,i)=>x&&x[1]===r.owner&&x[2]===r.second&&x[4]===r.words[i])?
                [[e.values.node_id,ids.map(i=>m.N.get(i).values.node_id),w.map(x=>x[0])]]:[];
        });
        assert.equal(match.length,1);const [[id,faces,types]]=match;
        const expected=types.map(x=>x===74?24:x===40?28:0);
        assert.deepEqual(expected,r.widths.slice(0,2));
        assert(full.has(id));
        row.push({edge:id,faces,types,selected:full.get(id),sourceOffset:r.starts[0]});
    }
    assert.equal(new Set(row.map(x=>x.edge)).size,full.size);
    return row;
}

const head=graph(states.get('primary'));
assert.equal(head.model.faces.length,8);assert.equal(head.model.edges.size,8);
const [caps,sides]=supports(head);
const bevel=new Set();
for(const [id,words]of head.names){
    const tag=head.N.get(id);
    const face=head.faces.get(tag?.values.node_id);
    if(words[1]===q.chamfer&&face?.surface?.type==='cone')bevel.add(face.id);
}
assert.equal(bevel.size,4);
function headCheck(row,dis,radial=1,axial=1){
    const {c,i,j,r}=row.selected;
    const t=q.angle[1],r0={c,r:r+radial*(j===0?dis:-dis)};
    const rz={c:[c[0],c[1],c[2]+axial*(i===0?dis:-dis)*Math.tan(t)],r};
    return [...bevel].flatMap(id=>{
        const face=head.faces.get(id),surface=face.surface;
        if(high(surface.a,Z)>U||abs(abs(surface.angle)-t)>1e-10)return [];
        const ids=new Set(face.loops.flatMap(x=>x.coedges.map(y=>y.edge)));
        if(ids.size!==2||face.loops.length!==2)return [];
        const want=[[r0,caps[i]],[rz,sides[j]]];
        const pairs=want.map(([target,other])=>[...ids].flatMap(k=>{
            const gap=rim(head.model.edges.get(k),target);
            return gap<=tol&&head.rows.get(k).has(other)?[[k,gap]]:[];
        }));
        if(pairs.some(x=>x.length!==1)||pairs[0][0][0]===pairs[1][0][0])return [];
        return [{face:id,angleErrorRadians:abs(abs(surface.angle)-t),rims:pairs.map(([x])=>x)}];
    });
}
const stages=[156,158].map(stage=>{
    assert(states.has(stage));
    const before=earlier(graph(states.get(stage)));
    const compare=before.map(row=>{
        const d=q.near[1],matched=headCheck(row,d);
        assert.equal(matched.length,1);
        const controls=[headCheck(row,d,-1,1),headCheck(row,d,1,-1),headCheck(row,d+1e-6)].map(r=>r.length);
        assert(controls.every(x=>x===0));
        const {selected,...redacted}=row;
        return {...redacted,matched:matched[0],controls};
    });
    assert.equal(new Set(compare.map(r=>r.matched.face)).size,4);
    assert.equal(new Set(compare.flatMap(r=>r.matched.rims.map(s=>s[0]))).size,8);
    return [stage,compare];
});
assert.deepEqual(stages[0][1],stages[1][1]);
const {circles:coordinates,refs,...rest}=q;
const out0={...rest,profileArcCount:coordinates.length,referenceOffsets:refs.map(x=>[x.marker,x.starts,x.widths]),
    partitionSHA256:digest(partition),faceCount:head.faces.size,nativeEdges:head.model.edges.size,
    nativeVertices:head.model.vertices.size,stages:stages.map(r=>r[0]),matched:stages[0][1]};
process.stdout.write(JSON.stringify(out0,null,2)+'\n');
