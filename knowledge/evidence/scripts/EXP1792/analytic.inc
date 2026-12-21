function analyticInput(t,sp,pf,pr){
 if(sp.name!=='SP_CURVE')return null;
 const s=N.get(ptr(sp,'surface').i);
 if(!s||!['CYLINDER','CONE','TORUS'].includes(s.name))return null;
 const p={};
 const fs=s.name==='TORUS'?['centre','axis','x_axis','major_radius','minor_radius']:
    s.name==='CONE'?['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']:['pvec','axis','x_axis','radius'];
 for(const k of fs)p[k]=field(s,k,['centre','axis','x_axis','pvec'].includes(k)?3:1).raw.toString('hex');
 return {surface:s.index,kind:s.name,words:p,
         sourceTrim:['point_1','point_2'].map(k=>field(t,k,3).raw.toString('hex')),
         sourceFIN:[pr,pf].map(q=>q?q.f.raw.toString('hex'):null)};
}

