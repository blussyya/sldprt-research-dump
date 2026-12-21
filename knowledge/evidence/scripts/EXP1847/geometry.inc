   assert.equal(b.atom,101);
   assert.equal(b.ptr,1);
   assert.equal(r[2],0);
   assert(!Object.keys(top.failures).length);
   const raw=Buffer.from(local(lb).find(s=>s.start===f.at).body);
   assert.equal(sha(raw),f.digest);
   const S=new Map(f.g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
   function dyad(at,value) {
     assert.equal(raw.readDoubleBE(at),value);
     const bits=raw.readBigUInt64BE(at), E=(bits>>52n)&2047n;
     assert(E!==2047n && bits!==0xc2bc928f996e0000n);
     return (bits>>63n?-1n:1n)*(((bits&0xfffffffffffffn)+(E?1n<<52n:0n))<<(E?E-1n:0n));
   }
   function words(n,k,width) {
     const s=S.get(n.index+':'+n.name+'.'+k);
     assert(s&&s.end-s.start===8*width);
     const v=width===1?[n.values[k]]:n.values[k];
     assert(v.length===width);
     return v.map((x,i)=>dyad(s.start+8*i,x));
   }
   const v=(n,k)=>words(n,k,3), f64=(n,k)=>words(n,k,1)[0];
   const diff=(a,b)=>a.map((x,i)=>x-b[i]);
   const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
   const cross=(a,b)=>a.map((_,i)=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);
   const norm=a=>dot(a,a),unit=1n<<1074n;
   function floorLogRatio(n,d){
     assert(n>0n&&d>0n);
     let k=n.toString(2).length-d.toString(2).length;
     if(k>=0?n<d<<BigInt(k):n<<BigInt(-k)<d)k--;
     return k;
   }
   const stats={},largest={};
   const record=k=>stats[k]=(stats[k]??0)+1;
   function tested(k,ids,num,den,sign=null){
     assert(num>=0n&&den>0n);
     if(!num){record(k+':exact');return;}
     record(k+':miss');
     const prior=largest[k];
     if(!prior||num*prior.den>prior.num*den)largest[k]={ids,num,den,sign};
   }
   function endpoint(fin){
     if(!fin.values.vertex)return null;
     const vx=N.get(fin.values.vertex), pt=N.get(vx.values.point);
     assert(vx.type===18&&vx.values.owner===b.ptr&&pt?.type===29&&pt.values.owner===vx.index);
     return {pt,vx,p:v(pt,'pvec')};
   }
   for(const e of edges){
     const a=N.get(e.values.fin),bb=N.get(a.values.other);
     assert(a.type===17&&bb.type===17&&bb.values.other===a.index&&a.values.edge===e.index&&bb.values.edge===e.index);
     const cv=N.get(e.values.curve);
     record('EDGE carrier '+(cv?.name??(e.values.curve?'unresolved':'null')));
     if(cv?.type===30&&cv.values.owner===e.index){
       const dir=v(cv,'direction'),loc=v(cv,'pvec');
       assert(norm(dir)>0n);
       let exact=0, present=0;
       for(const fin of [a,bb]){
         const cut=endpoint(fin);
         if(!cut){record('LINE:null vertex');continue;}
         present++;
         const delta=diff(cut.p,loc), num=norm(cross(delta,dir));
         assert.equal(num,norm(delta)*norm(dir)-dot(delta,dir)**2n);
         exact+=num===0n;
         tested('LINE endpoint perpendicular',[e.index,cv.index,fin.index,cut.vx.index,cut.pt.index],num,norm(dir)*unit**2n);
       }
       record('LINE pair '+present+' present '+exact+' exact');
     } else if(cv?.type===30)record('LINE owner refused');
     for(const fin of [a,bb]){
       const face=N.get(N.get(fin.values.loop).values.face), surface=N.get(face.values.surface);
       assert(face.type===14&&root(face)===b.ptr);
       record('FIN surface '+(surface?.name??'unresolved'));
       const tr=N.get(fin.values.curve);
       if(tr?.type===133&&tr.values.owner===fin.index){
         const basis=N.get(tr.values.basis_curve);
         record('FIN trim basis '+(basis?.name??'unresolved'));
         if(basis?.type===137)record(basis.values.surface===surface?.index?'SP_CURVE same literal face carrier':'SP_CURVE other literal face carrier');
       }
       if(![50,51,53].includes(surface?.type))continue;
       for(const [source,cut] of [['POINT',endpoint(fin)],['trim1',tr?.type===133&&tr.values.owner===fin.index?{p:v(tr,'point_1')}:null],['trim2',tr?.type===133&&tr.values.owner===fin.index?{p:v(tr,'point_2')}:null]]){
         if(!cut){record(surface.name+' '+source+':unavailable');continue;}
         const ids=[e.index,face.index,fin.index,surface.index,cut.pt?.index??tr.index];
         if(surface.type===50){
           const n=v(surface,'normal'),a=dot(n,diff(cut.p,v(surface,'pvec')));
           tested('PLANE '+source,ids,a*a,norm(n)*unit**2n,a<0n?-1:1);
         }else{
           const d=diff(cut.p,v(surface,surface.type===51?'pvec':'centre')),r=f64(surface,'radius');
           assert(r>0n);
           const a=surface.type===51?v(surface,'axis'):null;
           if(a)assert(norm(a)>0n);
           const dif=a?norm(cross(d,a))-r*r*norm(a):norm(d)-r*r;
           const k=surface.name+' '+source;
           record(k+(dif<0n?':inside':dif>0n?':outside':':exact'));
         }
       }
     }
   }
   const geom={stats,maximumSquaredDistanceBin:Object.fromEntries(Object.entries(largest).map(([k,t])=>[k,{ids:t.ids,sign:t.sign,exponent:floorLogRatio(t.num,t.den)}]))};
