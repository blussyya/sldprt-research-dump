function analyticInput(t,sp,pf,pr,l,r,b,e){
 if(sp.name!=='SP_CURVE')return null;
 const s=N.get(ptr(sp,'surface').i);
 if(!s||!['CYLINDER','CONE','TORUS'].includes(s.name))return null;
 const p={};
 const fs=s.name==='TORUS'?['centre','axis','x_axis','major_radius','minor_radius']:
    s.name==='CONE'?['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']:['pvec','axis','x_axis','radius'];
 for(const k of fs)p[k]=field(s,k,['centre','axis','x_axis','pvec'].includes(k)?3:1).raw.toString('hex');
 let cylinderExtra=null;
 if(s.name==='CYLINDER'){
   const faces=[l,r].map(a=>{
     const q=N.get(ptr(a,'loop').i),f=q&&N.get(ptr(q,'face').i),v=f&&N.get(ptr(f,'surface').i);
     return [q,f,v];
   });
   assert(faces[0][2]===s&&faces[0][0]?.name==='LOOP'&&faces[0][1]?.name==='FACE');
   assert(ptr(t,'owner').i===l.index&&ptr(e,'owner').i===b.index&&ptr(e,'curve').i===0);
   const peer=faces[1][2], pp={};
   for(const k of (peer?.name==='CYLINDER'?fs:peer?.name==='PLANE'?['pvec','normal']:[]))
     pp[k]=field(peer,k,k==='radius'?1:3).raw.toString('hex');
   cylinderExtra={faces:faces.map(([,f])=>f?.index??null),peer:[peer?.index??null,peer?.name??null],peerWords:pp,
     vertexIds:[ptr(r,'vertex').i,ptr(l,'vertex').i]};
 }
 return {cylinderExtra,surface:s.index,kind:s.name,words:p,
         sourceTrim:['point_1','point_2'].map(k=>field(t,k,3).raw.toString('hex')),
         sourceFIN:[pr,pf].map(q=>q?q.f.raw.toString('hex'):null)};
}

