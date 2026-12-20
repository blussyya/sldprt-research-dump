'use strict';
const path=require('node:path'),assert=require('node:assert/strict'),readline=require('node:readline');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [READER,MODE]=process.argv.slice(2);
const R=path.resolve(READER);
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const sha=b=>createHash('sha256').update(b).digest('hex'),key=Buffer.from(P.GUID);
const codecs={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const fields={
  POINT:'pvec',
  LINE:'pvec direction sense', CIRCLE:'centre normal x_axis radius sense',
  ELLIPSE:'centre normal x_axis major_radius minor_radius sense',
  PLANE:'pvec normal x_axis sense', CYLINDER:'pvec axis radius x_axis sense', CONE:'pvec axis radius sin_half_angle cos_half_angle x_axis sense',
  SPHERE:'centre radius axis x_axis sense', TORUS:'centre axis major_radius minor_radius x_axis sense',
  TRIMMED_CURVE:'basis_curve point_1 point_2 parm_1 parm_2 sense',
  INTERSECTION:'surface chart start end sense', SP_CURVE:'surface b_curve original tolerance_to_original sense',
  OFFSET_SURF:'surface offset scale sense', SWEPT_SURF:'section sweep scale sense', SPUN_SURF:'profile base axis start end start_param end_param x_axis scale sense',
  B_CURVE:'nurbs sense', B_SURFACE:'nurbs sense',
  NURBS_CURVE:'degree n_vertices vertex_dim n_knots knot_type periodic closed rational bspline_vertices knot_mult knots',
  NURBS_SURF:'u_periodic v_periodic u_degree v_degree n_u_vertices n_v_vertices u_knot_type v_knot_type n_u_knots n_v_knots rational u_closed v_closed vertex_dim bspline_vertices u_knot_mult v_knot_mult u_knots v_knots',
  BSPLINE_VERTICES:'vertices', KNOT_MULT:'mult', KNOT_SET:'knots',
  EDGE:'tolerance', VERTEX:'tolerance', FACE:'tolerance', BODY:'res_linear'
};
const allowed=new Set(Object.entries(fields).flatMap(([kind,list])=>list.split(' ').map(k=>kind+'.'+k)));
const counts={}, shapeBytes={}, rows=[];
const words=v=>Array.isArray(v)?v.flat(Infinity):[v];
function bump(values,k,n=1){values[k]=(values[k]??0)+n;}
function measure(g,raw){
    const d=new DataView(raw.buffer,raw.byteOffset,raw.length),le=g.header.littleEndian;
    const used=[];
    for(const span of g.spans){
        if(!allowed.has(span.label))continue;
        const v=words(span.value),p=span.start,end=span.end,kind=span.kind;
        if(p===end){bump(counts,'omitted');continue;}
        assert(0<=p&&p<end&&end<=raw.length);
            if(kind==='p'){
                let j=p;
                for(const source of v){
                    const a=d.getInt16(j,le); j+=2;
                    assert.notEqual(a,0);
                    const k=a>0?a-1:d.getInt16(j,le)*32767-a-1;
                    if(a<0)j+=2;
                    assert.equal(k,source);
                }
                assert.equal(j,end);
            }else{
                const width=({u:1,l:1,c:1,n:2,w:2,d:4,f:8,v:8,h:8,i:8,b:8})[kind];
                assert(width&&p+width*v.length===end);
                for(const [j,x]of v.entries()){
                    const a=p+j*width;
                    const on=width===8?d.getFloat64(a,le):width===4?d.getInt32(a,le):width===2?d.getInt16(a,le):d.getUint8(a);
                    const decoded=width===8&&on===-3.14158e13||width<8&&on===-32764?null:kind==='c'?String.fromCharCode(on):kind==='l'?Boolean(on):on;
                    assert(Object.is(decoded,x));
                }
            }

        used.push([p,end,'nativeGeom.'+span.label,kind,span.node,v.filter(x=>x===null).length]);
        bump(shapeBytes,span.label,end-p);
    }
    assert(used.every((s,j)=>!j||used[j-1][1]<=s[0]));
    return used;
}
async function main(){
 for await(const l of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
    bump(counts,'RFStreams');
    const [h,i,c,data]=JSON.parse(l),b=Buffer.from(data,'base64');
    let rf=null;
    for(let q=b.indexOf(key);q>=0;q=b.indexOf(key,q+1)){
        bump(counts,'GUID');
        if(q<4)continue;
        const a=q-4,end=q+b.readUInt32LE(a);
        if(end>b.length||end-q>8388608){bump(counts,'envelope refuse');continue;}
        const p=P.sections(b.subarray(0,end),a,codecs);
        if(p.error||p.out.length!==1){bump(counts,'section refuse');continue;}
        const [s]=p.out;
        if(s.kind!=='plain'&&s.kind!=='partition'){bump(counts,'nonbody');continue;}
        const t=Buffer.from(s.body),g=X.parse(t,true);
        if(g.error||!g.terminated||g.consumed!==g.total){bump(counts,'transmit refuse');continue;}
        bump(counts,'complete native frames');
        const fields=measure(g,t);
        const bytes=fields.reduce((n,x)=>n+x[1]-x[0],0);
        bump(counts,'independently read field bytes',bytes);
        if(!rf)rf=sha(b);
        const r={h,i,c,a,end,rf,width:t.length,inner:sha(t),schema:g.header.schema,le:g.header.littleEndian,bytes,spans:fields.length};
        if(MODE==='orig')r.fields=fields;
        rows.push(r);
    }
 }
 console.log(JSON.stringify({counts,shapeBytes,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)}));
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
