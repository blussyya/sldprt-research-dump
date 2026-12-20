function maps(parsed,N){
 const H=new Set(parsed.hidden??[]);
 let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const M=[];
 for(const t of [14,16,18]){
  const owner=n=>t===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set(),F=new Map();
  for(const n of parsed.nodes.filter(n=>n.type===t).sort((a,b)=>H.has(owner(a))-H.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!H.has(owner(n))) F.set(id,n);
  }
  M.push(F);
 }
 return M;
}
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const subtract=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=a=>a.every(x=>x===0n);
const bandMap=new Map(JSON.parse(fs.readFileSync(process.env.BANDS)).map(p=>[p.h,p]));
const rowsOut=[];
function sameSet(a,b){
 return a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(x=>b.includes(x));
}
function chain(N,start,type,next,prev,guard){
 const out=[],seen=new Set();
 for(let k=start,last=0;k;){
   const a=N.get(k);
   if(a?.name!==type||seen.has(k)||a.values[prev]!==last||!guard(a))return null;
   seen.add(k);out.push(k);last=k;k=a.values[next];
 }
 return out;
}
function gcd(a,b){while(b){const t=a%b;a=b;b=t;}return a;}
function reduceSquare(a,b){
 const t=gcd(a,b);return [(a/t).toString(),(b/t).toString()];
}
function positiveD(x){
 let n=x,e=-1074;while(n>0n&&n%2n===0n){n/=2n;e++;}
 return [n.toString(),e];
}
function certify(M,P,N,F,E,cy,pl,old){
 const bad=(status,face=null)=>({status,face});
 const hidden=new Set(P.hidden??[]);
 const body=P.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index));
 if(body.length!==1||M.bodies.length!==1||body[0].values.body_type!==1||M.bodies[0].type!=='solid'||
    body[0].values.highest_node_id!==M.bodies[0].id)return bad('not one selected raw solid BODY');
 const B=body[0],k=B.index;
 const rs=chain(N,B.values.region,'REGION','next','previous',a=>a.values.body===k);
 if(rs?.length!==2||!sameSet(rs,P.nodes.filter(x=>x.name==='REGION'&&x.values.body===k).map(x=>x.index)))
      return bad('not exactly two complete BODY regions');
 const [solid,empty]=['S','V'].map(c=>rs.map(x=>N.get(x)).find(n=>n.values.type===c));
 if(!solid||!empty)return bad('not a solid with one void region');
 const sh=N.get(solid.values.shell),vo=N.get(empty.values.shell);
 if(sh?.name!=='SHELL'||vo?.name!=='SHELL'||sh.values.next||vo.values.next||
    sh.values.region!==solid.index||vo.values.region!==empty.index||
    sh.values.body!==k||![0,k].includes(vo.values.body)||B.values.shell!==sh.index||
    sh.values.front_face||vo.values.face||sh.values.edge||vo.values.edge||sh.values.vertex||vo.values.vertex)
      return bad('native solid/void shell binding');
 const mr=M.bodies[0].regions;
 if(mr.length!==2||!mr.some(x=>x.type==='solid'&&x.shells.length===1&&x.shells[0].index===sh.index&&!x.shells[0].reversed.length)||
    !mr.some(x=>x.type==='void'&&x.shells.length===1&&x.shells[0].index===vo.index&&!x.shells[0].faces.length))
      return bad('reader solid/void orientation mismatch');
 const a0=M.faces.map(f=>F.get(f.id).index);
 const sb=chain(N,sh.values.face,'FACE','next','previous',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 const sv=chain(N,vo.values.front_face,'FACE','next_front','previous_front',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 if(!sb||!sv||!sameSet(sb,a0)||!sameSet(sv,a0)||!M.faces.every(x=>x.body===k))
      return bad('raw solid and reversed void do not share all faces');
 if(M.vertices.size||B.values.vertex||P.nodes.some(x=>x.name==='VERTEX'&&x.values.owner===k))
      return bad('native vertex or seam needs separate proof');
 if(M.edges.size!==cy.length*2||[...M.edges.values()].some(e=>e.tolerant||e.curve.type!=='circle'||e.v!==null||e.pcurves.length))
      return bad('not exactly the required direct vertexless ring edges');
 const ro=chain(N,B.values.edge,'EDGE','next','previous',e=>e.values.owner===k);
 if(!ro||!sameSet(ro,[...M.edges.keys()].map(k=>E.get(k)?.index))||
    !sameSet(ro,P.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===k).map(x=>x.index)))
      return bad('BODY edge chain differs from selected rings');
 const bands=cy.map(f=>old.find(a=>a.face===f.id));
 if(bands.some(x=>x?.status!=='strict exact annular band'))return bad('EXP1522 exact band refused',cy[bands.findIndex(x=>x?.status!=='strict exact annular band')].id);
 const wall=cy.map(f=>{
    const a=F.get(f.id),s=N.get(a.values.surface),v=s.values;
    return {face:f.id,surface:s.values.node_id,A:vec(v.axis),u:vec(v.x_axis),C:vec(v.pvec),R:exact(v.radius),
            sign:sense(v.sense)*sense(a.values.sense)};
 }).sort((a,b)=>sign(a.R-b.R));
 const outer=wall.at(-1),inner=wall.length===2?wall[0]:null,A=outer.A,C=outer.C;
 const wallGate=W=>W.length===1?W[0].sign===1:W[0].R<W[1].R&&W[0].sign===-1&&W[1].sign===1;
 if(!wallGate(wall))return bad('radial outward or inward orientation');
 if(inner)assert(!wallGate([outer,inner]));
 if(inner&&!(0n<inner.R&&inner.R<outer.R&&zero(cross(inner.A,A))&&zero(cross(subtract(inner.C,C),A))))
      return bad('walls not strictly nested on one raw axis');
 const capSig=(f)=>{
    const rf=F.get(f.id),s=N.get(rf.values.surface),q=s.values;
    if(s?.name!=='PLANE'||s.values.node_id!==f.surface.node)return null;
    const d=vec(q.normal),w=vec(q.x_axis),o=vec(q.pvec);
    if(zero(d)||zero(w)||dot(d,w)!==0n||!zero(cross(d,A)))return null;
    const sg=sign(dot(d,A))*sense(q.sense)*sense(rf.values.sense);
    return {face:f.id,o,d,sg,level:dot(subtract(o,C),A)};
 };
 const ends=pl.map(capSig);
 if(ends.some(x=>!x))return bad('literal cap plane not normal to common axis');
 ends.sort((a,b)=>sign(a.level-b.level));
 if(ends[0].level===ends[1].level)return bad('empty axial span');
 const capGate=signs=>signs[0]===-1&&signs[1]===1;
 const signs=ends.map(x=>x.sg);
 if(!capGate(signs))return bad('cap normals are not outward');
 assert(!capGate(signs.slice().reverse())&&signs.every((_,i)=>!capGate(signs.map((s,j)=>i===j?-s:s))));
 const uses=new Map(),seenLoop=new Set(),seenFin=new Set(),grouped=new Map();
 const faceMap=new Map(M.faces.map(f=>[f.id,f]));
 for(const f of M.faces){
   const rawF=F.get(f.id),w=wall.find(x=>x.face===f.id),end=ends.find(x=>x.face===f.id);
   const L=[];let ptr=rawF.values.loop;
   for(const dl of f.loops){
     const l=N.get(ptr);
     if(l?.name!=='LOOP'||l.values.face!==rawF.index||seenLoop.has(ptr)||dl.coedges.length!==1)
        return bad('not a unique raw one-ring LOOP on each face',f.id);
     seenLoop.add(ptr);
     const e=E.get(dl.coedges[0].edge),rc=N.get(e?.values.curve),fin=N.get(l.values.fin),other=N.get(fin?.values.other);
     if(fin?.name!=='FIN'||seenFin.has(fin.index)||fin.values.loop!==ptr||fin.values.forward!==fin.index||
        fin.values.backward!==fin.index||fin.values.vertex||fin.values.curve||other?.name!=='FIN'||
        other.values.other!==fin.index||other.values.vertex||other.values.curve||other.values.edge!==e?.index||
        fin.values.edge!==e?.index||sense(other.values.sense)!==-sense(fin.values.sense)||
        e.values.fin!==(fin.values.sense==='+'?fin.index:other.index)||rc?.name!=='CIRCLE'||
        dl.coedges[0].sense!==(fin.values.sense==='+'))
         return bad('raw reciprocal cap/wall FIN mismatch',f.id);
     seenFin.add(fin.index);
     const r=exact(rc.values.radius),n=vec(rc.values.normal),p=vec(rc.values.centre),cw=vec(rc.values.x_axis);
     if(r<=0n||zero(n)||zero(cw)||dot(n,cw)!==0n||!zero(cross(n,A))||!zero(cross(subtract(p,C),A)))
         return bad('ring not exactly placed on common raw axis',f.id);
     const l0=dot(subtract(p,C),A),lev=ends.findIndex(q=>q.level===l0);
     if(lev<0)return bad('ring not at either literal cap level',f.id);
     const near=wall.find(w=>w.R===r);
     if(!near)return bad('ring lacks a unique wall radius',f.id);
     if(w&&(r!==w.R||!bands.find(x=>x.face===f.id).rings.some(y=>y.ring===e.values.node_id&&!y.hasNativeSeamVertex)))
         return bad('whole-shell ring differs from the certified band',f.id);
     if(end&&(end.level!==l0||dot(end.d,subtract(p,end.o))!==0n))
         return bad('ring does not lie in its owned literal cap plane',f.id);
     const winding=sign(dot(n,A))*sense(rc.values.sense)*sense(fin.values.sense)*(end?.sg??1);
     if(end&&winding!==(near===outer?1:-1))return bad('cap outer/inner ring winding',f.id);
     const m={edge:dl.coedges[0].edge,fin:fin.index,opposite:other.index,face:f.id,level:lev,wall:near.face,
              orientation:fin.values.sense,capWinding:end?winding:null,chainDigest:hash(Buffer.from(JSON.stringify([e.index,fin.index,other.index,l.index,rc.index])))};
     if(!uses.has(e.index))uses.set(e.index,[]);
     uses.get(e.index).push(m);
     L.push(m);ptr=l.values.next;
   }
   if(ptr||w&&(L.length!==2||!sameSet(L.map(a=>a.level),[0,1]))||
      end&&(L.length!==wall.length||!sameSet(L.map(a=>a.wall),wall.map(w=>w.face))))
       return bad('ring inventory does not bound exactly one shell face',f.id);
   grouped.set(f.id,L);
 }
 if(uses.size!==ro.length||seenFin.size!==2*ro.length)return bad('unused EDGE or FIN outside shell');
 if(P.nodes.some(x=>x.name==='FIN'&&ro.includes(x.values.edge)&&!seenFin.has(x.index)))
     return bad('additional raw FIN attached to selected EDGE');
 for(const l of uses.values()){
    if(l.length!==2)return bad('EDGE not used twice');
    const [a,b]=l;if(a.face===b.face||a.opposite!==b.fin||b.opposite!==a.fin||a.orientation===b.orientation||a.level!==b.level||a.wall!==b.wall)
      return bad('EDGE uses not paired as one opposite cap/wall ring');
    if(![a.face,b.face].includes(a.wall)||![a.face,b.face].includes(ends[a.level].face))
      return bad('EDGE not shared by its wall and axial cap');
 }
 assert(seenLoop.size===2*ro.length);
 const dz=ends[1].level-ends[0].level;
 const metric={heightSquaredDyadicMetreScale:reduceSquare(dz*dz,dot(A,A)),heightSquaredBinaryExponent:-2148,
   radiiDyadicMetres:wall.map(w=>positiveD(w.R))};
 const vcount=0,edgecount=ro.length,fcount=M.faces.length;
 // A cylindrical band or annulus has Euler characteristic zero, a disc one, and a ring zero.
 const chi=inner?0:2;
 assert(chi===ends.reduce((sum,p)=>sum+(grouped.get(p.face).length===1?1:0),0));
 return {status:inner?'exact whole coaxial tube':'exact whole right circular cylinder',rawBody:k,solidRegion:solid.index,voidRegion:empty.index,
         solidShell:sh.index,voidShell:vo.index,solidFaceChain:sb,voidReversedFaceChain:sv,bodyEdgeChain:ro,
         faceCount:fcount,edgeCount:edgecount,vertexCount:vcount,boundaryEuler:chi,
         walls:wall.map(x=>({face:x.face,surface:x.surface,radialNormalSign:x.sign})),
         caps:ends.map(x=>({face:x.face,axialOutwardSign:x.sg,rings:grouped.get(x.face)})),
         radialGapDyadicMetres:inner?positiveD(outer.R-inner.R):null,
         dimensionDigest:hash(Buffer.from(JSON.stringify(metric))),exactHeightPositive:dz>0n,
         controlSingleReversedCapWouldFail:signs.every((_,i)=>!capGate(signs.map((s,j)=>i===j?-s:s))),
         controlSwappedCapsWouldFail:!capGate(signs.slice().reverse()),
         controlSwappedWallsWouldFail:inner?!wallGate([outer,inner]):null};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.faces!==3&&q.native.faces!==4)continue;
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 const cy=M.faces.filter(f=>f.surface.type==='cylinder'),pl=M.faces.filter(f=>f.surface.type==='plane');
 const good=pl.length===2&&(cy.length===1||cy.length===2)&&pl.length+cy.length===M.faces.length;
 if(!good)continue;
 const [F,E,V]=maps(P,N);
 const anchor=bandMap.get(h);assert(anchor&&anchor.group===group&&anchor.config===q.sel.selected);
 rowsOut.push({h,group,code:q.code,config:q.sel.selected,candidate:cy.length===1?'cylinder':'tube',
      ...certify(M,P,N,F,E,cy,pl,anchor.rows)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(rowsOut.sort((a,b)=>a.h.localeCompare(b.h))));


