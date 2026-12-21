 const presence=[];
 const bits=Buffer.alloc(8),mask=(1n<<52n)-1n,U=1n<<1074n;
 function exact(x){
  bits.writeDoubleBE(x);const a=bits.readBigUInt64BE(),e=Number((a>>52n)&2047n);
  assert(Number.isFinite(x));
  const v=e?((a&mask)|(1n<<52n))<<BigInt(e-1):a&mask;
  return a>>63n?-v:v;
 }
 const vec=x=>x.map(exact),dot=(a,b)=>a.reduce((v,w,i)=>v+w*b[i],0n);
 const sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const cross=(a,b)=>a.map((v,i)=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);
 function adjacent(x,up){
  if(x===0)return up?Number.MIN_VALUE:-Number.MIN_VALUE;
  bits.writeDoubleBE(x);
  let a=bits.readBigUInt64BE();
  a+=((x>0)===up)?1n:-1n;
  bits.writeBigUInt64BE(a);
  return bits.readDoubleBE();
 }
 const sign=x=>x<0n?-1:x>0n?1:0;
 function radicalCompare(a,b,d){
   if(sign(a)!==sign(b))return sign(a)-sign(b);
   if(!a)return 0;
   return sign(a)*sign(a*a-b*b*d);
 }
 function models(v,aa,x){
   const q=exact(x),lo=exact(adjacent(x,false))+q,hi=exact(adjacent(x,true))+q;
   return [
     2n*v>lo*U&&2n*v<hi*U,
     2n*v*U>lo*aa&&2n*v*U<hi*aa,
     radicalCompare(2n*v,lo,aa)>0&&radicalCompare(2n*v,hi,aa)<0
   ];
 }
 const f64=(n,k)=>{
    const z=S.get(n.index+':'+n.name+'.'+k),v=n.values[k];
    if(!z||!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))return null;
    assert(z.end-z.start===24&&v.every((x,i)=>Object.is(x,xt.readDoubleBE(z.start+8*i))));
    return vec(v);
 };
 function support(n){
    const z=S.get(n.index+':INTERSECTION.surface');
    if(!z||z.kind!=='p'||!Array.isArray(z.value)||z.value.length!==2)return null;
    assert.deepEqual(z.value,n.values.surface);
    let at=z.start;const out=[];
    for(const v of z.value){
      const r=p(at);assert(r?.[0]===v);at+=r[1];const s=N.get(v);if(!s)return null;
      node(s);out.push(s);
    }
    assert(at===z.end);return out;
 }
 function roles(n,own,chart,q,v){
    const ty=S.get(n.index+':INTERSECTION_DATA.uv_type'),c=S.get(chart.index+':CHART.chart_count'),
      xyz=S.get(chart.index+':CHART.hvec'),surfaces=support(own);
    if(!ty||!c||!xyz||!surfaces)return null;
    const code=xt.readUInt8(ty.start),count=xt.readInt32BE(c.start);
    assert(ty.kind==='u'&&ty.end-ty.start===1&&n.values.uv_type===code&&c.end-c.start===4&&
        count===chart.values.chart_count&&count===chart.length&&xyz.end-xyz.start===count*24);
    assert(q.end-q.start===n.length*8);
    const width=[3,4].includes(code)?code===3?2:4:null;
    const extra=width&&count>0&&v.length%width===0?v.length/width-count:null;
    const masks=[],plane=[],axial=[],partial=[],angular=[];
    if(width!==null&&(extra===0||extra===1))for(let j=0;j<count+extra;j++){
      const m=v.slice(j*width,(j+1)*width),pos=q.start+j*width*8;
      assert(m.every((x,k)=>x===null?xt.subarray(pos+8*k,pos+8*k+8).equals(mark):Object.is(x,xt.readDoubleBE(pos+8*k))));
      masks.push(m.map(x=>x===null?'N':x===0?'Z':Number.isFinite(x)?'V':'X').join(''));
      if(j===count)continue;
      const point=chart.values.hvec[j];
      assert(point?.length===3&&point.every((x,k)=>Object.is(x,xt.readDoubleBE(xyz.start+24*j+8*k))));
      if(!point.every(Number.isFinite))continue;
      if(width===4&&masks[j]==='NNVV'){
         assert(surfaces.every(s=>s.name==='CYLINDER'));
         const shapes=surfaces.map(t=>{
            const q=['pvec','axis','x_axis'].map(k=>{
                 const f=S.get(t.index+':'+t.name+'.'+k);
                 assert(f64(t,k)!==null);
                 return xt.subarray(f.start,f.end).toString('hex');
            });
            const r=S.get(t.index+':CYLINDER.radius');assert(r.end-r.start===8&&Object.is(t.values.radius,xt.readDoubleBE(r.start)));
            return [t.index,...q,xt.subarray(r.start,r.end).toString('hex')];
         });
         const offsets=[-4,-2,2,4].filter(w=>pos+16+w>=q.start&&pos+24+w<=q.end);
         angular.push([j,pos+16,xt.subarray(xyz.start+24*j,xyz.start+24*j+24).toString('hex'),
          xt.subarray(pos+16,pos+24).toString('hex'),xt.subarray(pos+24,pos+32).toString('hex'),
          shapes,offsets.map(w=>[w,xt.subarray(pos+16+w,pos+24+w).toString('hex')]),
          xt.subarray(pos,pos+32).toString('hex'),
          j+1<count?xt.subarray(pos,pos+64).toString('hex'):null])
         ;
      }
      for(const [slot,p0] of surfaces.entries()){
         if(['CONE','CYLINDER'].includes(p0.name)){
            const axis=f64(p0,'axis'),origin=f64(p0,'pvec');
            if(width===4&&axis&&origin&&dot(axis,axis)>0n&&masks[j]==='NNVV'){
               const v=dot(sub(vec(point),origin),axis),aa=dot(axis,axis);
               for(const k of [2,3])for(const sign of [1,-1]){
                  const comparisons=models(BigInt(sign)*v,aa,m[k]);
                  if(!comparisons.some(Boolean))continue;
                  const displaced=[-4,-2,2,4].flatMap(sh=>{
                    const p0=pos+8*k+sh;
                    if(p0<q.start||p0+8>q.end)return [];
                    const w=xt.readDoubleBE(p0);
                    return [[sh,Number.isFinite(w)&&Math.abs(w)<Number.MAX_VALUE&&models(BigInt(sign)*v,aa,w).some(Boolean)]];
                  });
                  partial.push([slot,j,k,sign,comparisons,displaced]);
               }
            }
            if(axis&&origin&&dot(axis,axis)===U*U){
               const value=dot(sub(vec(point),origin),axis);
               if(value!==0n)for(const sign of [1,-1]){
                  const found=m.flatMap((x,i)=>x!==null&&Number.isFinite(x)&&exact(x)*U===BigInt(sign)*value?[i]:[]);
                  if(found.length===1){
                     const k=found[0];
                     const shifted=[-4,-2,2,4].filter(sh=>pos+8*k+sh>=q.start&&pos+8*k+sh+8<=q.end&&
                        xt.subarray(pos+8*k+sh,pos+8*k+sh+8).equals(xt.subarray(pos+8*k,pos+8*k+8)));
                     axial.push([slot,j,k,sign,shifted]);
                  }
               }
            }
         }
         if(p0.name!=='PLANE')continue;
         const normal=f64(p0,'normal'),axis=f64(p0,'x_axis'),origin=f64(p0,'pvec');
         if(!normal||!axis||!origin||dot(normal,normal)!==U*U||dot(axis,axis)!==U*U||dot(normal,axis)!==0n)continue;
         const d=sub(vec(point),origin),other=cross(normal,axis);
         if(dot(d,normal)!==0n)continue;
         const u=dot(d,axis)*U,w=dot(d,other);
         const pp=m.map(x=>x===null||!Number.isFinite(x)?null:exact(x)*U*U);
         const uAt=pp.flatMap((x,k)=>x===u&&u!==0n?[k]:[]);
         const vAt=pp.flatMap((x,k)=>x===w&&w!==0n?[k]:[]);
         if(uAt.length===1&&vAt.length===1&&uAt[0]!==vAt[0]){
            const k=uAt[0],l=vAt[0];
            const shifted=[-4,-2,2,4].filter(sh=>[k,l].every(i=>pos+8*i+sh>=q.start&&pos+8*i+8+sh<=q.end&&
                xt.subarray(pos+8*i+sh,pos+8*i+8+sh).equals(xt.subarray(pos+8*i,pos+8*i+8))));
            plane.push([slot,j,k,l,shifted]);
         }
      }
    }
    return [n.index,own.index,chart.index,code,ty.start,count,n.length,width,extra,q.start,xyz.start,
            surfaces.map(s=>[s.index,s.name]),masks,plane,axial,partial,angular];
 }
