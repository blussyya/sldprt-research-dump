// EXP-123: time every blend face fit and every fitted edge in one resolve, to find where a converter
// spends its time. CONV picks the converter. Prints one JSON line per call, then the totals.
// The surface distance and foot calls are timed only where the resolve calls them itself (G is the
// shared module, but the fits' own calls go through it too, so those totals include them).
// usage: node profile.js <part>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),P=require(R+'/src/brep/procedural'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed);
const G=require(R+'/src/geom/eval'),tot={face:0,edge:0,distance:0,foot:0},n={face:0,edge:0,distance:0,foot:0},slow=[];
const wrap=(name,kind,idOf)=>{const f=F[name];F[name]=function(...a){const t=process.hrtime.bigint();const r=f.apply(this,a);const ms=Number(process.hrtime.bigint()-t)/1e6;
  tot[kind]+=ms;n[kind]++;console.log(JSON.stringify({kind,id:idOf(a),ms:+ms.toFixed(1),error:r.error,sections:r.surface&&r.surface.ctrl?r.surface.ctrl.length:undefined}));return r;};};
wrap('blendSurface','face',a=>a[1].id);
wrap('edgeCurve','edge',a=>a[0].id);
// the resolve's other surface calls: the tolerant-edge gaps and the blend face senses. Calls over 50 ms are listed.
const wrapG=(name,kind)=>{const f=G[name];G[name]=function(...a){const t=process.hrtime.bigint();const r=f.apply(this,a);const ms=Number(process.hrtime.bigint()-t)/1e6;
  tot[kind]+=ms;n[kind]++;if(ms>50)slow.push({kind,ms:+ms.toFixed(1),surface:a[0].type+(a[0].id!==undefined?' '+a[0].id:''),d:r.d});return r;};};
wrapG('surfaceDistance','distance');wrapG('surfaceFoot','foot');
const t0=Date.now(),out=P.resolve(M);for(const x of slow)console.log(JSON.stringify(x));
console.log(JSON.stringify({done:true,conv:R,ms:Date.now()-t0,faceMs:+tot.face.toFixed(0),faces:n.face,edgeMs:+tot.edge.toFixed(0),edges:n.edge,distanceMs:+tot.distance.toFixed(0),distances:n.distance,footMs:+tot.foot.toFixed(0),feet:n.foot,curve:out.report.errors.curve,surface:out.report.errors.surface}));
