const report=JSON.parse(fs.readFileSync(process.env.INVENTORY));
const old=report.filter(x=>x.h.startsWith('3c4752f1')&&[5246,6739,6835].includes(x.body));
assert.equal(old.length,3);
const unit2=unit*unit, pos=x=>x>0n,sgn=x=>x>0n?1:x<0n?-1:0;
const aligned=(a,b)=>zero(cross(a,b));
const times=(x,k)=>x.map(z=>z*k);
const eq=(a,b)=>a.every((z,i)=>z===b[i]);
function sumRadicalSign(a,b,n){
  if(!a||!b||sgn(a)===sgn(b))return sgn(a||b);
  return sgn(a)*sgn(a*a-b*b*n);
}
function frame(n,w){
 const n2=dot(n,n),w2=dot(w,w);
 return {unitAxis:n2===unit2,unitReference:w2===unit2,orthogonal:dot(n,w)===0n,nonzero:n2>0n&&w2>0n};
}
const valid=x=>Object.values(x).every(Boolean);
const sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
function ringOn(s,center,axis,R,reference){
 const z=s.values,p=vec(z.centre??z.pvec),n=vec(z.axis??z.normal);
 const v=vec(z.x_axis),dis=sub(center,p),norm=dot(n,n);
 const own=frame(n,v),circleFrame=frame(axis,reference),parallel=norm>0n&&aligned(n,axis);
 const data={kind:s.name,support:s.index,frame:own,parallelNormals:parallel,circleFrame};
 if(!circleFrame.nonzero||!own.nonzero)return {...data,status:'invalid zero frame'};
 const along=dot(dis,n);
 if(s.name==='PLANE'){
    const vals=[dot(reference,n),dot(cross(axis,reference),n)];
    if(!valid(circleFrame))return {...data,status:'unverified circle frame'};
    return {...data,centrePlaneDistancePow2M:ratioBin(along*along,norm*unit2),
       status:along===0n&&vals.every(x=>x===0n)?'exact full plane support':'strict entire circle inclusion failure',
       everyPointOff:parallel&&along!==0n};
 }
 const radius=exact(z.radius),r2=radius*radius,rR=R*R;
 if(s.name==='SPHERE'){
    const axial=aligned(dis,axis),delta=dot(dis,dis)+rR-r2;
    if(!valid(circleFrame)||!valid(own))return {...data,status:'unverified circle or sphere frame',nominalCircleCentreOnAxis:axial,
      nominalCircleSquaredSphereEquationSign:axial?sgn(delta):null};
    return {...data,centreAxisOfRing:axial,squaredSphereEquationSignAtAxial:axial?sgn(delta):null,
       status:!valid(own)?'unverified sphere frame':axial&&delta===0n?'exact full sphere support':
          'strict entire circle inclusion failure',everyPointOff:valid(own)&&axial&&delta!==0n};
 }
 const coaxial=parallel&&aligned(dis,n);
 if(!valid(circleFrame)||!valid(own)||!coaxial)return {...data,status:'unverified coaxial exact surface frame',
   nominalCentreOnStoredAxis:aligned(dis,n),nominalRadiusWordEqual:R===radius};
 if(s.name==='CYLINDER'){
    const d=R-radius;
    return {...data,coaxial,radialSign:sgn(d),radialDistancePow2M:ratioBin(d*d,unit2),
       status:d===0n?'exact full cylinder support':'strict entire circle inclusion failure',everyPointOff:d!==0n};
 }
 assert(s.name==='CONE');
 const S=exact(z.sin_half_angle),C=exact(z.cos_half_angle);
 if(C<=0n||!S)return {...data,coaxial,status:'unverified cone sine or cosine'};
 // For nonunit n, the cone radial term needs the exact square root of n·n.
 const a=(R-radius)*C,b=S*along;
 const a0=radius*C;
 const plus=sumRadicalSign(-b,a,norm),minus=sumRadicalSign(b,a,norm);
 const plusPos=sumRadicalSign(b,a0,norm)>0,minusPos=sumRadicalSign(-b,a0,norm)>0;
 return {...data,coaxial,axisLevelSign:sgn(along),radiusDifferenceByStoredAxisSign:[plus,minus],
         positiveRadiiByStoredAxisSign:[plusPos,minusPos],
         radialGapsPow2MByStoredAxisSign:[a*unit-b,a*unit+b].map(d=>ratioBin(d*d,C*C*unit2*unit2)),
         status:plus===0&&minus===0&&plusPos&&minusPos?'exact full cone support under both signs':
           plus!==0&&minus!==0&&plusPos&&minusPos?'strict entire circle inclusion failure':'sign-dependent cone support',
         everyPointOff:plus!==0&&minus!==0&&plusPos&&minusPos};
}
function differenceBin(R,Q){
 const sign=sgn(Q-R*R);
 if(!sign)return null;
 function atLeast(k){
  const z=k+1074,divider=z>=0?1n:1n<<BigInt(-z),offset=z>=0?1n<<BigInt(z):1n;
  const g=R*divider+BigInt(sign)*offset;
  return g>=0n&&(sign>0?Q*divider*divider>=g*g:Q*divider*divider<=g*g);
 }
 let k=-60;
 while(!atLeast(k))k--;
 while(atLeast(k+1))k++;
 return [k,k+1];
}
function isolated(N,b,face,loop,expectedVertex){
 const f=N.get(face),l=N.get(loop),s=N.get(f.values.surface),a=N.get(l?.values.fin);
 assert(l?.name==='LOOP'&&l.values.face===f.index&&s?.name==='SPHERE');
 assert([f.values.shell,f.values.front_shell].some(i=>N.get(i)?.values.body===b.index));
 const chain=new Set();
 for(let j=f.values.loop;j;){
  const k=N.get(j);
  assert(k?.name==='LOOP'&&k.values.face===f.index&&!chain.has(j));
  chain.add(j);j=k.values.next;
 }
 assert(chain.has(loop));
 const direct=l.values.vertex===expectedVertex;
 const solitaryFin=a?.name==='FIN'&&a.values.loop===loop&&a.values.vertex===expectedVertex&&
   a.values.forward===a.index&&a.values.backward===a.index&&!a.values.edge&&!a.values.curve;
 assert(direct||solitaryFin);
 const v=N.get(expectedVertex),p=N.get(v?.values.point);
 assert(v?.name==='VERTEX'&&v.values.owner===b.index&&p?.name==='POINT'&&p.values.owner===v.index);
 const O=vec(s.values.centre),P=vec(p.values.pvec),d=sub(P,O),n=vec(s.values.axis),r=exact(s.values.radius),Q=dot(d,d);
 assert(r>0n);
 const x=vec(s.values.x_axis),C=[times(x,unit),cross(n,x),times(n,unit)];
 const det=(a,b,c)=>dot(a,cross(b,c)),D=det(...C);
 let rawParametricEllipsoidResidualSign=null;
 if(D!==0n){
   const norms=C.map((_,i)=>det(...C.map((v,j)=>j===i?times(d,unit2):v)));
   rawParametricEllipsoidResidualSign=sgn(dot(norms,norms)-(D*r)**2n);
 }
 return {face,loop,vertex:expectedVertex,point:p.index,sphere:s.index,loopIsOnFaceChain:true,
   vertexFieldInLoop:direct,isolatedFin:solitaryFin?a.index:null,pointOnStoredAxis:aligned(d,n),
   centreDistanceVsLiteralRadiusSign:sgn(Q-r*r),radialDistancePow2M:differenceBin(r,Q),
   rawParametricEllipsoidResidualSign};
}
const out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw);
 if(h!==old[0].h)continue;
 const q=proof.get(h);assert(q?.sel?.selected===0&&q.code===15000);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),[F]=maps(p,N);
 for(const scope of old){
   const b=N.get(scope.body),visible=M.faces.filter(f=>f.body===b.index);
   assert(!(p.hidden??[]).includes(b.index)&&b?.name==='BODY'&&b.values.body_type===3&&visible.length===scope.nativeFaceCount);
   assert(L.bodies(p).find(x=>x.ptr===b.index)?.member===1);
   assert.deepEqual(visible.map(f=>F.get(f.id).index).sort((a,b)=>a-b),scope.faces.map(f=>f.face).sort((a,b)=>a-b));
   const own=p.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===scope.body);
   assert.equal(own.length,scope.edgeCount);
   const rows=[];
   for(const e of own){
    const c=N.get(e.values.curve),a=N.get(e.values.fin),z=N.get(a?.values.other);
    assert(c?.name==='CIRCLE'&&c.values.owner===e.index&&a?.name==='FIN'&&z?.name==='FIN'&&a.values.edge===e.index&&z.values.edge===e.index&&
      a.values.sense==='+'&&z.values.sense==='-'&&z.values.other===a.index&&
      !a.values.vertex&&!z.values.vertex&&!a.values.curve&&!z.values.curve);
    const O=vec(c.values.centre),A=vec(c.values.normal),X=vec(c.values.x_axis),R=exact(c.values.radius);
    assert(R>0n);
    const faces=[a,z].flatMap(f=>{
      if(!f.values.loop){assert(!f.values.forward&&!f.values.backward);return [];}
      const l=N.get(f.values.loop),v=N.get(l?.values.face),s=N.get(v?.values.surface);
      assert(l?.name==='LOOP'&&v?.name==='FACE'&&l.values.fin===f.index&&f.values.forward===f.index&&f.values.backward===f.index);
      assert(scope.faces.some(x=>x.face===v.index&&x.kind===s.name&&x.support===s.index&&x.loops.some(y=>y[0]===l.index&&y[2][0][0]===e.index)));
      assert([v.values.shell,v.values.front_shell].some(i=>N.get(i)?.values.body===b.index));
      const result=ringOn(s,O,A,R,X),normal=vec(s.values.axis??s.values.normal);
      const winding=sgn(dot(A,normal))*sense(c.values.sense)*sense(f.values.sense)*sense(v.values.sense)*sense(s.values.sense);
      return [{...result,face:v.index,loop:l.index,fin:f.index,winding,axialLevelSign:sgn(dot(sub(O,vec(s.values.pvec??s.values.centre)),normal))}];
    });
    assert(faces.length>0);
    rows.push({edge:e.index,circle:c.index,positiveFin:a.index,negativeFin:z.index,faces});
   }
   out.push({h,config:0,code:q.code,body:b.index,rows,pointLoops:scope.faces.flatMap(x=>x.loops.filter(y=>y[2][0][0]===null).map(y=>isolated(N,b,x.face,y[0],y[2][0][5])))});
 }
 break;
}
assert.equal(out.length,3);
console.log(JSON.stringify(out));
