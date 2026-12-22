 const to=(n,k)=>N.get(ptr(n,k));
 const cnt={},pairs=[];
 function sense(n){
    const s=suffix(n,'sense');if(!s||s.end-s.start!==1)return null;
    const token=String.fromCharCode(bytes[s.start]);assert(token===n.values.sense);
    return token==='+'?1:token==='-'?-1:null;
 }
 const b0=k=>add(cnt,k);
 const ownFace=(f,B)=>{
   const l=to(f,'loop'),a=to(l,'face');
   if(l?.name!=='LOOP'||a?.name!=='FACE')return;
   if(!['shell','front_shell'].some(k=>{const s=to(a,k);return s?.name==='SHELL'&&(to(s,'body')===B||to(to(s,'region'),'body')===B);}))return;
   const seed=to(l,'fin'),seen=new Set();
   let p=seed;
   while(p?.name==='FIN'&&!seen.has(p)&&to(p,'loop')===l&&to(to(p,'forward'),'backward')===p){
     seen.add(p);p=to(p,'forward');
   }
   if(p===seed&&seen.has(f))return a;
 };
 function ownPoint(f,B){
   const v=to(f,'vertex'),p=to(v,'point');
   return v?.name==='VERTEX'&&p?.name==='POINT'&&to(v,'owner')===B&&to(p,'owner')===v?[v,p]:null;
 }
 function real(n,k,kind,width){
   const s=suffix(n,k);
   if(!s||s.kind!==kind||s.end-s.start!==width||s.start<n.start||s.end>n.end)return null;
   const p=Buffer.from(bytes.subarray(s.start,s.end));
   if(g.header.littleEndian)for(let i=0;i<width;i+=8)p.subarray(i,i+8).reverse();
   return [s.start,s.end,p.toString('hex')];
 }
 function intSlot(n,k){
   const s=suffix(n,k);
   if(!s||s.start<n.start||s.end>n.end)return;
   const v=Array.isArray(s.value)?s.value:[s.value],w={'n':2,'d':4,'l':1}[s.kind];
   if(!w||s.end-s.start!==w*v.length)return;
   for(let j=0;j<v.length;j++){
      const p=s.start+w*j,x=w===2?read16(p):w===4?g.header.littleEndian?bytes.readInt32LE(p):bytes.readInt32BE(p):bytes[p];
      assert(w===1?(x===0||x===1)&&Boolean(x)===v[j]:x===v[j]);
   }
   return s.value;
 }
 for(const e of g.nodes){
   if(e.name!=='EDGE'||ptr(e,'curve')!==0)continue;
   b0('null');
   const B=to(e,'owner'),f=to(e,'fin'),o=to(f,'other');
   if(B?.name!=='BODY'||f?.name!=='FIN'||o?.name!=='FIN'||f===o||to(o,'other')!==f||
      to(o,'edge')!==e||to(f,'edge')!==e||!sense(f)||sense(f)!==-sense(o)){b0('reciprocityRefused');continue;}
   const uses=[];
   for(const j of [f,o]){
     const t=to(j,'curve'),sp=to(t,'basis_curve'),face=ownFace(j,B),plane=to(face,'surface'),host=to(sp,'surface');
     uses.push({j,t,sp,face,plane,host});
   }
   if(!uses.every(({j,t,sp})=>t?.name==='TRIMMED_CURVE'&&sp?.name==='SP_CURVE'&&to(t,'owner')===j)){b0('ownedTrimRefused');continue;}
   if(!uses.every(z=>z.face&&z.plane&&z.host===z.plane)){b0('ownFaceOrHostRefused');continue;}
   const key=uses.map(z=>z.host.name).sort().join('/');
   b0('host:'+key);
   if(key!=='PLANE/PLANE')continue;
   const packed=uses.map(({j,t,sp,face,host})=>{
      const bc=to(sp,'b_curve'),n=to(bc,'nurbs');
      if(bc?.name!=='B_CURVE'||n?.name!=='NURBS_CURVE')return null;
      const n0=['degree','vertex_dim','n_vertices','n_knots'].map(k=>intSlot(n,k)),flags=['periodic','rational'].map(k=>intSlot(n,k));
      if(n0.some(v=>v===undefined)||flags.some(v=>v===undefined))return null;
      const [degree,dim,nc,nk]=n0;
      if(n0.some(v=>!Number.isInteger(v)||v<0)||nc>100000||nk>100000)return null;
      const c=to(n,'bspline_vertices'),kn=to(n,'knots'),m=to(n,'knot_mult');
      if(c?.name!=='BSPLINE_VERTICES'||kn?.name!=='KNOT_SET'||m?.name!=='KNOT_MULT')return {fin:j.index,n0,flags,refused:'arrayOwnerShape'};
      const dimSpan=suffix(c,'vertices'),knSpan=suffix(kn,'knots');
      const Cp=real(c,'vertices','f',dimSpan.end-dimSpan.start),K=real(kn,'knots','f',knSpan.end-knSpan.start),M=intSlot(m,'mult');
      const rawPlane=['pvec','normal','x_axis'].map(k=>real(host,k,'v',24));
      const limits=['parm_1','parm_2'].map(k=>real(t,k,'f',8)),XYZ=['point_1','point_2'].map(k=>real(t,k,'v',24));
      const v=ownPoint(j,B),point=v&&real(v[1],'pvec','v',24);
      return {fin:j.index,finSense:sense(j),face:face.index,host:host.index,t:t.index,sp:sp.index,n0,flags,Cp,K,M,
              rawPlane,limits,XYZ,point,vertex:v?.[0].index??null,word:v?real(v[0],'tolerance','f',8):null};
   });
   pairs.push({edge:e.index,body:B.index,uses:packed,edgeWord:real(e,'tolerance','f',8)});
 }
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),primaryFaceCount:q.primaryFaces,
           rawFaceCount:g.nodes.filter(n=>n.name==='FACE').length,cnt,pairs});
