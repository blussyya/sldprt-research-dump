'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto');
const [R,fixture,scope]=process.argv.slice(2).map(x=>path.resolve(x));
const q=JSON.parse(fs.readFileSync(scope)), raw=fs.readFileSync(fixture);
const digest=b=>createHash('sha256').update(b).digest('hex');
assert.equal(raw.length,q.size);assert.equal(digest(raw),q.file);
const ole=require(R+'/src/container/ole').read(raw);
const picked=q.streams.map(([i,name,size])=>{
    const m=ole.entries.filter(e=>e.type===2&&e.name===name);
    assert.equal(m.length,1);
    const buf=Buffer.from(ole.stream(m[0]));
    let end=0;
    const pieces=q.spans.filter(s=>s[3]===i).sort((a,b)=>a[4]-b[4]).map(([a,b,k,i,p])=>{
        assert.equal(p,end);end+=b-a;return raw.subarray(a,b);
    });
    assert.equal(end,size);assert(buf.equals(Buffer.concat(pieces)));
    return {data:buf,proof:[i,size,digest(buf)]};
});
const [config,native]=picked, b=config.data;
const p=require(R+'/src/parasolid/partition').legacyBody({'Config-0-Body':native.data});
assert.equal(p.kind,'body (PKWARE implode)');
const X=require(R+'/src/parasolid/xt').parse(Buffer.from(p.inner),true);
assert(!X.error&&X.terminated&&X.consumed===X.total);
const M=require(R+'/src/brep/native').build(X), G=require(R+'/src/geom/eval');
const {interval,inside,samples}=require(R+'/src/brep/compare');
assert.equal(M.bodies.length,1);
const u=k=>b.readUInt32LE(k), w=k=>b.readUInt16LE(k), d=k=>b.readDoubleLE(k);
const vec=k=>[d(k),d(k+8),d(k+16)];
const lit=name=>Buffer.concat([Buffer.from([255,255,1,0,name.length,0]),Buffer.from(name)]);
function item(name,lo=0,hi=b.length){
    const tok=lit(name),x=b.indexOf(tok,lo);
    assert(x>=lo&&x+tok.length<=hi);
    const repeat=b.indexOf(tok,x+1);
    assert(repeat<0||repeat>=hi);
    return [x,x+tok.length];
}
function textEnd(p,s){
    assert(b.subarray(p,p+3).equals(Buffer.from([255,254,255])));
    const n=b[p+3],e=p+4+2*n;
    assert(n<255&&e<=b.length);
    if(s)assert.equal(s,b.toString('utf16le',p+4,e));
    return e;
}
function named(name){
    const [x,p]=item(name),e=textEnd(p+2);
    assert(w(p)>=0x8000&&w(p)<65535);
    return [x,u(e+8)];
}
const [axisClass,axisId]=named('moRefAxis_c'),[patternClass,patternId]=named('moCirPattern_c');
const [axisData,axisBody]=item('moPlaneInterAxisData_c',axisClass,patternClass);
const [planeRef,plo]=item('moPlaneRef_w',axisBody,patternClass);
const [line,lb]=item('moLineRef_w',patternClass);
const [axisRef,ar]=item('moCompRefAxis_c',lb,lb+30);
assert.equal(axisRef,lb);
const pp=plo+121;assert(w(pp)>=0x8000&&w(pp)<65535);
assert.equal(w(plo),w(pp+2));assert.equal(w(plo+2),w(pp+4));
function owner(at){
    assert.equal(u(at),2);assert(b.subarray(at+4,at+19).equals(Buffer.alloc(15)));
    return [at+19,u(at+19)];
}
const axisWord=owner(ar+2);assert.equal(axisWord[1],axisId);
const slots=[owner(plo+4),owner(pp+6)];
const planes=new Map(q.planes.map(([,e,id,,s])=>{
    assert.equal(u(e-4),id);
    return [id,[vec(s),vec(s+24)]];
}));
const [[p0,n0],[p1,n1]]=slots.map(([,id])=>planes.get(id));
assert.deepEqual(p0,[0,0,0]);assert.deepEqual(p1,[0,0,0]);
assert.equal(G.norm(n0),1);assert.equal(G.norm(n1),1);assert.equal(G.dot(n0,n1),0);
const n=G.unit(G.cross(n0,n1));assert.deepEqual(n,[0,0,1]);
const [,number]=item('moNumberDim_c',patternClass,line);
const [integer,body]=item('moIntegerParameter_c',number,line);
assert.equal(integer,number+4);
function param(p,s){
    const z=textEnd(p,s);
    assert.equal(u(z+8),0xffffffff);assert(b.subarray(z+12,z+18).equals(Buffer.alloc(6)));
    return z+18;
}
const cAt=param(body+2,'D1'),count=u(cAt);
const k=Buffer.from([255,254,255,2,68,0,50,0]),m=b.indexOf(k,patternClass);
assert(m>=patternClass&&m+8<line);
assert(b.indexOf(k,m+1)<0||b.indexOf(k,m+1)>=line);
const aAt=param(m,'D2'),angle=d(aAt), turn=Math.abs(count*angle-2*Math.PI);
assert.equal(count,15);assert(turn<=1e-12);
const shifts=[-4,-2,2,4];assert(shifts.every(j=>u(cAt+j)!==count&&Math.abs(d(aAt+j)-angle)>1e-10));
assert(slots.every(([at,id])=>shifts.every(j=>u(at+j)!==id)));

const T=1e-9,U=1e-10;
const V=[...M.vertices.values()],E=[...M.edges.values()],F=M.faces;
function spin(p,n,t){
    const c=Math.cos(t),s=Math.sin(t);
    return G.add(G.add(G.mul(p,c),G.mul(G.cross(n,p),s)),G.mul(n,G.dot(n,p)*(1-c)));
}
function vertices(n,t){
    const m=new Map();let high=0,ambiguous=0;
    for(const v of V){
        const p=spin(v.p,n,t),hits=V.filter(w=>G.dist(p,w.p)<=T);
        if(hits.length>1)ambiguous++;
        if(hits.length!==1)continue;
        const [w]=hits;m.set(v.id,w.id);high=Math.max(high,G.dist(p,w.p));
    }
    return {m,high,ambiguous};
}
const v=vertices(n,angle);assert.equal(v.m.size,V.length);assert.equal(v.ambiguous,0);
const rot=p=>spin(p,n,angle);
const parallel=(p,q)=>G.norm(G.cross(rot(p),q))<=U;
function support(s,t){
    if(s.type!==t.type)return false;
    if(s.type==='plane')return parallel(s.n,t.n)&&Math.abs(G.dot(G.sub(rot(s.p),t.p),t.n))<=T;
    if(s.type==='cylinder')return parallel(s.a,t.a)&&G.norm(G.cross(G.sub(rot(s.p),t.p),t.a))<=T&&Math.abs(s.r-t.r)<=T;
    if(s.type==='torus')return parallel(s.a,t.a)&&G.dist(rot(s.c),t.c)<=T&&Math.abs(s.r-t.r)<=T&&Math.abs(s.R-t.R)<=T;
    return false;
}
function curve(e,f){
    const a=e.curve,b=f.curve;
    if(a.type!==b.type)return false;
    if(a.type==='intersection')return a.surfaces.every(s=>b.surfaces.some(t=>support(s,t)));
    if(a.type==='line'){
        if(!parallel(a.d,b.d)||G.norm(G.cross(G.sub(rot(a.p),b.p),b.d))>T)return false;
    }else if(a.type==='circle'){
        if(!parallel(a.n,b.n)||G.dist(rot(a.c),b.c)>T||Math.abs(a.r-b.r)>T)return false;
    }else return false;
    const u=interval(e,M.vertices),v=interval(f,M.vertices);
    return samples(u,4).every(q=>{
        const p=rot(q), t=G.curveProject(v.c,p).t;
        return G.dist(G.curvePoint(v.c,t),p)<=T&&inside(v,t,T/(v.c.r??1));
    });
}
const em=new Map(),chart=[];
for(const e of E){
    const ends=e.v?.map(id=>v.m.get(id));
    const hit=E.filter(f=>!!ends===!!f.v&&(!ends||ends.every(i=>f.v.includes(i)))&&curve(e,f));
    assert.equal(hit.length,1);const [f]=hit;em.set(e.id,f.id);
    if(e.curve.type!=='intersection')continue;
    const A=e.curve.chart.map(rot),B=f.curve.chart;
    if(A.length!==B.length){chart.push(null);continue;}
    const a=Math.max(...A.map((p,i)=>G.dist(p,B[i])));
    const b=Math.max(...A.map((p,i)=>G.dist(p,B[B.length-1-i])));
    chart.push(Math.min(a,b));
}
const cycle=(p,q)=>p.length===q.length&&p.some((_,i)=>p.every((x,j)=>x===q[(i+j)%q.length]));
const fm=new Map();
for(const f of F){
    const loops=f.loops.map(l=>l.coedges.map(e=>em.get(e.edge)));
    const hit=F.filter(g=>{
        if(!support(f.surface,g.surface)||loops.length!==g.loops.length)return false;
        const available=new Set(g.loops);
        for(const l of loops){
            const m=[...available].filter(v=>cycle(l,v.coedges.map(e=>e.edge)));
            if(m.length!==1)return false;available.delete(m[0]);
        }
        return true;
    });
    assert.equal(hit.length,1);fm.set(f.id,hit[0].id);
}
function orbits(m){
    const seen=new Set(),counts={};
    assert.equal(new Set(m.values()).size,m.size);
    for(const i of m.keys()){
        if(seen.has(i))continue;
        let j=i,n=0;
        do{assert(!seen.has(j)&&m.has(j));seen.add(j);j=m.get(j);n++;}while(j!==i);
        assert.equal(count%n,0);counts[n]=(counts[n]??0)+1;
    }
    return counts;
}
const no=[vertices(n,angle+1e-6),vertices(n,angle/2),vertices(n0,angle),vertices(n1,angle)].map(r=>r.m.size);
assert(no.every(x=>x===0));
const same=chart.filter(x=>x!==null);
const out={file:q.file,config:config.proof,native:native.proof,axisClass,axisData,axisId,slots,planeRef,
    patternClass,patternId,axisRef,axisWord,countAt:cAt,count,angleAt:aAt,angle,turn,
    vertexOrbits:orbits(v.m),edgeOrbits:orbits(em),faceOrbits:orbits(fm),maxVertexErrorMetres:v.high,
    vertexControls:no,intersectionCharts:chart.length,unequalChartLengths:chart.length-same.length,
    chartMatchesAtOneNm:same.filter(x=>x<=T).length,lowestChartMismatchMetres:Math.min(...same),
    highestChartMismatchMetres:Math.max(...same)};
process.stdout.write(JSON.stringify(out,null,2)+'\n');
