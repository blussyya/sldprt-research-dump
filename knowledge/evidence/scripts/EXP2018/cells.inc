const d64=Buffer.alloc(8);
const FMAX=0x7fefffffffffffffn,SIGN=1n<<63n;
function cell2(f,signedZero=false){
 d64.writeDoubleBE(f);
 const bits=d64.readBigUInt64BE(),mag=bits&(SIGN-1n);
 assert(mag<FMAX);
 const fromBits=w=>{d64.writeBigUInt64BE(w);return exact(d64.readDoubleBE());};
 const lowBits=mag===0n?SIGN+1n:bits&SIGN?bits+1n:bits-1n;
 const highBits=mag===0n?1n:bits&SIGN?bits-1n:bits+1n;
 const n=exact(f),lo=fromBits(lowBits)+n,hi=fromBits(highBits)+n;
 assert(lo<2n*n&&2n*n<hi);
 if(!mag&&signedZero)return bits&SIGN?[lo,0n]:[0n,hi];
 return [lo,hi];
}
const sameInterval=(x,y)=>x[0]===y[0]&&x[1]===y[1];
const lower=(x,y)=>x<y?x:y,upper=(x,y)=>x>y?x:y;
const abs=x=>x<0n?-x:x;
const square=x=>x*x;
function squaredBounds(box,centre){
 const axes=box.map(([a,b],j)=>{
   const l=a-centre[j],u=b-centre[j],lo=lower(abs(l),abs(u)),hi=upper(abs(l),abs(u));
   return [l<=0n&&u>=0n?0n:square(lo),square(hi)];
 });
 return axes.reduce(([a,b],[c,d])=>[a+c,b+d],[0n,0n]);
}
function floorRoot(x){
 assert(x>=0n);
 if(!x)return 0n;
 let u=1n<<BigInt(Math.ceil(x.toString(2).length/2));
 for(;;){const v=(u+x/u)/2n;if(v>=u)break;u=v;}
 assert(u*u<=x&&(u+1n)*(u+1n)>x);
 return u;
}
function strictClass(lo,hi,rr){
 return lo<rr&&rr<hi?'strictInterior':rr<lo?'outsideBelow':hi<rr?'outsideAbove':'boundaryOnly';
}
function cellJoin(A,O,R,r,a,b){
 const axial=A.findIndex(x=>abs(x)===unit);
 assert(axial>=0&&A.every((x,j)=>j===axial||!x));
 const uv=[0,1,2].filter(j=>j!==axial),coords=r.raw.map(x=>uv.map(j=>cell2(x[j],true)));
 const box=uv.map((_,j)=>coords.map(x=>x[j]).reduce(([x,y],[s,t])=>[upper(x,s),lower(y,t)]));
 const same=coords.every(q=>q.every((x,j)=>sameInterval(x,coords[0][j])));
 assert(same&&box.every(([l,u])=>l<u));
 const caps=[r.pointA,r.pointB].map((v,j)=>{
   const z=exact(r.raw[j][axial]);
   const matches=[a,b].filter(k=>k.C[axial]===z&&(k.a===v||k.b===v));
   const t=cell2(r.raw[j][axial]);
   return matches.length===1&&t[0]<2n*z&&2n*z<t[1];
 });
 assert(caps.every(Boolean));
 const centre=uv.map(j=>2n*O[j]);
 assert([a,b].every(k=>uv.every(j=>k.C[j]===O[j])));
 const rr=4n*R*R,[lo,hi]=squaredBounds(box,centre);
 const rootLo=floorRoot(lo),rootHi=floorRoot(hi),radius=2n*R;
 const ceil=(q,s)=>q*q===s?q:q+1n;
 const rationalWitness=ceil(rootLo,lo)<radius&&radius<rootHi;
 const status=strictClass(lo,hi,rr);
 assert(status!=='strictInterior'||rationalWitness);
 const saved=uv.map(j=>2n*exact(r.raw[2][j])),signed=dot(sub(saved,centre),sub(saved,centre))-rr;
 assert(sign(signed)===r.wholeGenerator.side);
 const outside=box.map((x,j)=>j?x:[centre[j]+2n*radius+1n,centre[j]+2n*radius+3n]);
 const shiftedControl=strictClass(...squaredBounds(outside,centre),rr);
 assert(shiftedControl==='outsideBelow');
 return {box,summary:{edge:r.edge,literalSide:sign(signed),joint:same,capLevels:caps,range:status,
   rationalInterior:rationalWitness,shiftedControl}};
}
