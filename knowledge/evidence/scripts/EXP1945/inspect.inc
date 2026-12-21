const bytes=Buffer.alloc(8);
function adjacent(x,up){
 if(x===0)return up?Number.MIN_VALUE:-Number.MIN_VALUE;
 bytes.writeDoubleBE(x);
 const w=bytes.readBigUInt64BE();
 bytes.writeBigUInt64BE(w+(((x>0)===up)?1n:-1n));
 return bytes.readDoubleBE();
}
function cell(x){
 const q=exact(x),a=exact(adjacent(x,false))+q,b=exact(adjacent(x,true))+q;
 assert(a<=2n*q&&2n*q<=b);
 return [a,b];
}
const subI=(a,b)=>[a[0]-b[1],a[1]-b[0]];
function mult(a,b){
 const v=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];
 return [v.reduce((x,y)=>x<y?x:y),v.reduce((x,y)=>x>y?x:y)];
}
function signedBox(point,origin,normal){
 let a=0n,b=0n;
 for(let j=0;j<3;j++){
  const t=mult(subI(point[j],origin[j]),normal[j]);
  a+=t[0];b+=t[1];
 }
 assert(a<=b);
 return[a,b];
}
const good=v=>Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<Number.MAX_VALUE);
function faceLoops(face,N){
 let id=face.values.loop;
 const seen=new Set();
 while(id&&!seen.has(id)){
    const l=N.get(id);
    if(l?.name!=='LOOP'||l.values.face!==face.index)return null;
    seen.add(id);id=l.values.next;
 }
 return id===0&&seen.size?seen:null;
}
function orderFor(l,N,fid){
 if(l?.name!=='LOOP'||l.values.face!==fid)return null;
 let id=l.values.fin;
 const out=new Set();
 while(id&&!out.has(id)){
  const f=N.get(id),n=N.get(f?.values.forward),b=N.get(f?.values.backward);
  if(f?.name!=='FIN'||f.values.loop!==l.index||n?.name!=='FIN'||b?.name!=='FIN'||
     n.values.loop!==l.index||b.values.loop!==l.index||n.values.backward!==id||b.values.forward!==id)return null;
  out.add(id);id=n.index;
 }
 return id===l.values.fin&&out.size?out:null;
}
function powerLower(N,D){
 assert(N>0n&&D>0n);
 let e=Math.floor((N.toString(2).length-D.toString(2).length-2150)/2);
 const le=k=>{const a=2*k+2150; return a>=0?N>=D<<BigInt(a):N<<BigInt(-a)>=D;};
 while(!le(e))e--;
 while(le(e+1))e++;
 return e;
}
const records=[];
const zeroOnly=process.env.EXP1945_ZERO_ONLY==='1';
const expectedFiles=proof.size;
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),[F,E,V]=maps(p,N);
 const hidden=new Set(p.hidden??[]),owners=new Set();let ambiguousBodies=0;
 for(const b of M.bodies.filter(b=>b.type==='solid')){
    const a=p.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index)&&x.values.highest_node_id===b.id&&x.values.body_type===1);
    const shells=new Set(b.regions.flatMap(r=>r.shells.map(s=>s.index)));
    const match=a.filter(x=>shells.has(x.values.shell));
    const y=match.length===1?match:a;
    if(y.length!==1){ambiguousBodies++;continue;}
    owners.add(y[0].index);
 }
 const ownerFace=f=>N.get(f?.values.shell)?.values.body||N.get(f?.values.front_shell)?.values.body;
 const count={},distinct={},result=new Map(),loopCache=new Map(),faceCache=new Map(),tested=new Set(),planes=new Set(),points=new Set(),witness={},bins={};
 const digest=createHash('sha256');
 for(const [id,e]of M.edges){
   const a=E.get(id),bd=N.get(a?.values.owner);
   if(!owners.has(bd?.index))continue;
   const o=N.get(a.values.fin),u=N.get(o?.values.other);
   if(o?.name!=='FIN'||u?.name!=='FIN'||o===u||o.values.edge!==a.index||u.values.edge!==a.index||
      u.values.other!==o.index||o.values.sense!=='+'||u.values.sense!=='-'){
     add(count,'unbound reciprocal FIN pair');continue;
   }
   for(const f of [o,u]){
     assert(!tested.has(f.index));tested.add(f.index);
     const l=N.get(f.values.loop),face=N.get(l?.values.face);
     if(l?.name!=='LOOP'||face?.name!=='FACE'||ownerFace(face)!==bd.index||hidden.has(face.index)){
       add(count,'own selected LOOP or FACE unproved');continue;
     }
     if(!faceCache.has(face.index))faceCache.set(face.index,faceLoops(face,N));
     if(!faceCache.get(face.index)?.has(l.index)){add(count,'LOOP not in owned FACE chain');continue;}
     if(!loopCache.has(l.index))loopCache.set(l.index,orderFor(l,N,face.index));
     if(!loopCache.get(l.index)?.has(f.index)){add(count,'incomplete own LOOP chain');continue;}
     const carrier=N.get(face.values.surface);
     if(carrier?.name!=='PLANE'){add(count,'no direct literal PLANE');continue;}
     const vertex=N.get(f.values.vertex),pt=N.get(vertex?.values.point);
     if(vertex?.name!=='VERTEX'||vertex.values.owner!==bd.index||pt?.name!=='POINT'||
        !e.v?.some(k=>V.get(k)?.index===vertex.index)){
       add(count,'own referenced POINT unproved');continue;
     }
     const P=pt.values.pvec,O=carrier.values.pvec,A=carrier.values.normal;
     if(![P,O,A].every(good)){add(count,'nonfinite extreme or absent vector');continue;}
     const zeroOrigin=!O.some(Boolean);
     if(!zeroOnly&&zeroOrigin){add(count,'zero plane point withheld');continue;}
     if(zeroOnly&&!zeroOrigin)continue;
     if(!A.some(Boolean)){add(count,'zero plane normal withheld');continue;}
     if(zeroOrigin)add(count,'zero plane origin admitted');
     const role=pt.index+':'+carrier.index;
     if(pt.values.owner===vertex.index)add(count,'point owner reciprocal');
     else add(count,'point owner not reciprocal');
     let r=result.get(role);
     if(!r){
        const num=dot(subtract(vec(P),vec(O)),vec(A)),normal=A.map(cell);
        const B=signedBox(P.map(cell),O.map(cell),normal);
        const effect=B[0]>0n?1:B[1]<0n?-1:0;
        assert(!effect||num!==0n&&sign(num)===effect);
        if(!num)assert(!effect);
        const k=!num?'literal exact control':effect?'literal mismatch excludes':'literal mismatch overlaps';
        let lo=null;
        if(effect){
          const w=effect>0?B[0]:-B[1];
          const d=normal.reduce((s,[a,b])=>s+(a*a>b*b?a*a:b*b),0n);
          lo=powerLower(w*w,d);add(bins,lo);
        }
        r={k,effect,lo};result.set(role,r);add(distinct,k);
        planes.add(carrier.index);points.add(pt.index);
        if (!witness[k])witness[k]=[a.index,f.index,face.index,vertex.index,pt.index,carrier.index,sign(num),effect,lo];
     }
     add(count,r.k);
     digest.update(JSON.stringify([a.index,f.index,face.index,pt.index,carrier.index,r.k,r.effect,r.lo])+'\n');
   }
 }
 records.push({h,group,config:q.sel.selected,code:q.code,solidBodies:owners.size,ambiguousBodies,
               count,distinct,planes:planes.size,points:points.size,witness,lowerDistancePowerBins:bins,digest:digest.digest('hex')});
}
assert(proof.size===0&&records.length===expectedFiles);
if(!zeroOnly)assert(expectedFiles===1214);
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));
}
