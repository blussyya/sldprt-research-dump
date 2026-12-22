 const B=b[0],own=(n,k)=>n&&N.get(pointer(n,k)[0]);
 assert(B?.name==='BODY'&&b.length===1);
 function collect(r,name,key,ok){
   const seen=new Set(),out=[];
   while(r){
      assert(r.name===name&&!seen.has(r.index)&&ok(r));
      seen.add(r.index);out.push(r);r=own(r,key);
   }
   return out;
 }
 const RR=collect(own(B,'region'),'REGION','next',r=>own(r,'body')===B);
 const shells=RR.flatMap(r=>collect(own(r,'shell'),'SHELL','next',j=>own(j,'region')===r));
 const countsBySide=['back','front'].map(side=>shells.flatMap(sh=>side==='back'
     ? collect(own(sh,'face'),'FACE','next',f=>own(f,'shell')===sh)
     : collect(own(sh,'front_face'),'FACE','next_front',f=>own(f,'front_shell')===sh)));
 const same=(xs,ys)=>xs.length===ys.length&&new Set(xs).size===xs.length&&xs.every(k=>ys.includes(k));
 function lineOwner(C,e){
   const first=own(C,'owner');
   if(first===e)return 'direct';
   let q=first,prior=null;const order=[];
   while(q){
     if(q.name!=='EDGE'||order.includes(q)||own(q,'curve')!==C||own(q,'owner')!==B||own(q,'previous_on_curve')!==(prior??undefined))return null;
     order.push(q);prior=q;
     const next=pointer(q,'next_on_curve');
     if(!['literalNull','EDGE'].includes(next[1]))return null;
     q=own(q,'next_on_curve');
   }
   return order.includes(e)&&same(order,E.filter(t=>own(t,'curve')===C))?'shared':null;
 }

 const completeShells=RR.some(j=>j.values.type==='S')&&RR.some(j=>j.values.type==='V')&&countsBySide.every(arr=>same(arr,F));
 assert(completeShells);
 const U=1n<<1074n,lit=g.header.littleEndian;
 function rational(offset){
   const w0=lit?w.xt.readBigUInt64LE(offset):w.xt.readBigUInt64BE(offset);
   const e=Number((w0>>52n)&2047n),f=w0&((1n<<52n)-1n);
   assert(e<2047&&w0!==0xc2bc928f996e0000n);
   return (w0>>63n?-1n:1n)*(e?((1n<<52n)+f)<<BigInt(e-1):f);
 }
 function precision(n,k){
   const base={id:n.index,field:n.name+'.'+k},a=spans.get(n.index+':'+base.field);
   if(!a){
      assert(!Object.hasOwn(n.values,k));
      return {...base,state:'omitted'};
   }
   assert(a.kind==='f'&&a.end===a.start+8&&a.start>=n.start&&a.end<=n.end);
   const bits=lit?w.xt.readBigUInt64LE(a.start):w.xt.readBigUInt64BE(a.start);
   const value=lit?w.xt.readDoubleLE(a.start):w.xt.readDoubleBE(a.start);
   const nil=bits===0xc2bc928f996e0000n;
   assert(nil?a.value===null&&n.values[k]===null:Object.is(value,a.value)&&Object.is(value,n.values[k]));
   const state=nil?'literalNull':!Number.isFinite(value)?'nonfinite':value>0?'positive':value===0?'zero':'negative';
   return {...base,state,start:a.start,end:a.end,bits:bits.toString(16).padStart(16,'0'),
      physical:w.xt.subarray(a.start,a.end).toString('hex')};
 }
 const precisionRows=[...F,...E,...V].map(n=>precision(n,'tolerance'));
 const bodyLinear=precision(B,'res_linear'),bodySize=precision(B,'res_size');
 const known=new Map(precisionRows.map(r=>[r.id,r]));
 function compare(record,num,norm2){
   const out={id:record.id,field:record.field,state:record.state};
   if(record.state==='positive')out.distanceVsStoredWord=sign(num-norm2*rational(record.start)**2n);
   return out;
 }
 const precisionUses=[];
 function associate(f,e,j,v,kind,num,norm2){
   const perUse=[known.get(v.index),known.get(kind==='PLANE'?f.index:e.index)];
   precisionUses.push({face:f.index,edge:e.index,fin:j.index,point:own(v,'point').index,kind,
      local:perUse.map(z=>compare(z,num,norm2)),bodyLinearSeparate:compare(bodyLinear,num,norm2)});
 }
 function vector(n,k){
   const a=spans.get(n.index+':'+n.name+'.'+k);
   assert(a&&a.kind==='v'&&a.end-a.start===24&&a.start>=n.start&&a.end<=n.end);
   return [a.start,a.start+8,a.start+16].map(rational);
 }
 const sign=x=>x>0n?1:x<0n?-1:0;
 const S0=n=>{
   const a=spans.get(n.index+':'+n.name+'.sense');
   assert(a&&a.end-a.start===1&&a.start>=n.start&&a.end<=n.end);
   const k=String.fromCharCode(w.xt[a.start]);
   assert(k===n.values.sense&&['+','-'].includes(k));return k==='+'?1:-1;
 };
 const dot=(x,y)=>x.reduce((a,b,i)=>a+b*y[i],0n);
 const cross=(x,y)=>[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];
 const sub=(x,y)=>x.map((a,i)=>a-y[i]);
 const norm=x=>dot(x,x);
 function bin2(a,b){
   let k=a.toString(2).length-b.toString(2).length;
   const inside=i=>i>=0?a>=b<<BigInt(i):a<<BigInt(-i)>=b;
   if(!inside(k))k--;
   assert(inside(k)&&!inside(k+1));return k;
 }
 const geo={},rows=[],bad=[],seenL=new Set(),seenF=new Set(),seenV=new Set(),seenE=new Map();
 const bumpGeo=k=>geo[k]=(geo[k]??0)+1;
 for(const f of F){
   const facePlane=own(f,'surface'),L0=collect(own(f,'loop'),'LOOP','next',l=>own(l,'face')===f);
   const row={face:f.index,surface:facePlane.index,surfaceType:facePlane.name,loops:L0.length,uses:0,
            allDirectLineGeometry:true,allLiteralPlanePoints:true,strictConvexOrientation:false};
   rows.push(row);
   const allPts=[];
   for(const l of L0){
     assert(!seenL.has(l.index));seenL.add(l.index);
     const root=own(l,'fin'),local=new Set();
     let j=root;
     do{
       assert(j?.name==='FIN'&&own(j,'loop')===l&&!seenF.has(j.index)&&!local.has(j));
       seenF.add(j.index);local.add(j);row.uses++;
       const e=own(j,'edge'),k=own(j,'other'),n=own(j,'forward');
       assert(e?.name==='EDGE'&&own(e,'owner')===B&&k?.name==='FIN'&&own(k,'edge')===e&&own(k,'other')===j);
       assert(S0(j)===-S0(k)&&[j,k].includes(own(e,'fin'))&&n?.name==='FIN'&&own(n,'backward')===j);
       const v=own(j,'vertex'),u=own(k,'vertex'),carrier=own(e,'curve');
       assert(own(own(n,'other'),'vertex')===v);
       const ownP=t=>{if(!t)return null;const p=own(t,'point');
         assert(t.name==='VERTEX'&&own(t,'owner')===B&&p?.name==='POINT'&&own(p,'owner')===t);
         return vector(p,'pvec');
       };
       if(v)seenV.add(v.index);
       if(u)seenV.add(u.index);
       seenE.set(e.index,(seenE.get(e.index)??0)+1);
       const Q=ownP(v),P0=ownP(u);
       if(facePlane.name==='PLANE'&&Q){
         const O0=vector(facePlane,'pvec'),A=vector(facePlane,'normal');
         const residue=dot(sub(Q,O0),A);
         assert(norm(A)>0n);
         bumpGeo(residue?'planeOff':'planeExact');
         if(residue){
           associate(f,e,j,v,'PLANE',residue*residue,norm(A));
           row.allLiteralPlanePoints=false;
           bad.push({face:f.index,edge:e.index,fin:j.index,kind:'PLANE',point:own(v,'point').index,
               distanceSquaredBase2BinMetresSquared:bin2(residue*residue,norm(A)*U*U)});
         }
       }
       const owner=carrier?.name==='LINE'?lineOwner(carrier,e):null;
       if(owner&&Q&&P0&&!own(j,'curve')&&!own(k,'curve')){
         bumpGeo('lineOwner:'+owner);
         const O=vector(carrier,'pvec'),D0=vector(carrier,'direction');
         assert(norm(D0)>0n);
         const residue=norm(cross(sub(Q,O),D0)),toward=sign(dot(sub(Q,P0),D0))*S0(carrier)*S0(j);
         bumpGeo(residue?'lineOff':'lineExact');bumpGeo(toward>0?'lineSenseAgrees':'lineSenseDoesNotAgree');
         if(residue||toward<=0){
           row.allDirectLineGeometry=false;
           if(residue){
              associate(f,e,j,v,'LINE',residue,norm(D0));
              bad.push({face:f.index,edge:e.index,fin:j.index,kind:'LINE',point:own(v,'point').index,
                      distanceSquaredBase2BinMetresSquared:bin2(residue,norm(D0)*U*U)});
           }
         }
       }else {
         row.allDirectLineGeometry=false;
         bumpGeo('lineOrFiniteOwnPointsWithheld');
         if(carrier?.name!=='LINE')bumpGeo('withheld:notDirectLine');
         if(carrier?.name==='LINE'&&!owner)bumpGeo('withheld:lineOwnRoster');
         if(!Q||!P0)bumpGeo('withheld:noTwoOwnFinitePoints');
         if(own(j,'curve')||own(k,'curve'))bumpGeo('withheld:alternateFinCurve');
       }
       allPts.push(Q);
       j=n;
     }while(j!==root);
   }
   if(facePlane.name==='PLANE'&&row.allDirectLineGeometry&&row.allLiteralPlanePoints&&L0.length===1&&allPts.length>=3){
     const A=vector(facePlane,'normal'),X=vector(facePlane,'x_axis'),K=S0(f)*S0(facePlane);
     const distinct=new Set(allPts.map(p=>p.join(','))).size===allPts.length;
     row.strictConvexOrientation=distinct&&norm(X)>0n&&dot(A,X)===0n&&allPts.every((p,i)=>{
       const n=(i+1)%allPts.length,D1=sub(allPts[n],p);
       return allPts.every((t,k)=>k===i||k===n||sign(dot(cross(D1,sub(t,p)),A))*K===1);
     });
   }
 }
 const loopRoster=g.nodes.filter(n=>n.name==='LOOP'),finRoster=g.nodes.filter(n=>n.name==='FIN');
 assert(same([...seenL],loopRoster.map(n=>n.index))&&same([...seenF],finRoster.map(n=>n.index)));
 assert(E.every(e=>seenE.get(e.index)===2)&&same([...seenV],V.map(v=>v.index)));
 const localGeometry={littleEndian:lit,completeShells,shells:shells.length,faceLoopFinCounts:[F.length,seenL.size,seenF.size],
    ownedEdges:seenE.size,ownedVertices:seenV.size,uses:geo,faces:rows,failures:bad,precisionRows,bodyLinear,bodySize,precisionUses};
