const qabs=n=>n<0n?-n:n;
function gcd(a,b){a=qabs(a);b=qabs(b);while(b){const t=a%b;a=b;b=t;}return a;}
function ratio(n,d=1n){
    assert(d!==0n);
    if(!n)return [0n,1n];
    if(d<0n){n=-n;d=-d;}
    const v=gcd(n,d);return [n/v,d/v];
}
const qcmp=(a,b)=>sign(a[0]*b[1]-b[0]*a[1]);
const qplus=(a,b)=>ratio(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const qsub=(a,b)=>ratio(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
const qtimes=(a,m)=>ratio(a[0]*m,a[1]);
const qover=(a,m)=>ratio(a[0],a[1]*m);
const originZero=ratio(0n);
const empty=I=>I[0]!==null&&I[1]!==null&&(qcmp(I[0],I[1])>0||(qcmp(I[0],I[1])===0&&(I[2]||I[3])));
function bound(I,J){
    const K=I.slice();
    for(let k=0;k<2;k++){
        if(J[k]===null)continue;
        if(K[k]===null||(k===0?qcmp(J[k],K[k])>0:qcmp(J[k],K[k])<0)){K[k]=J[k];K[k+2]=J[k+2];}
        else if(qcmp(J[k],K[k])===0)K[k+2]=K[k+2]||J[k+2];
    }
    return K;
}
const diffI=(U,V)=>[qsub(U[0],V[1]),qsub(U[1],V[0]),U[2]||V[3],U[3]||V[2]];
function divI(U,v){
    assert(v!==0n);
    return v>0n?[qover(U[0],v),qover(U[1],v),U[2],U[3]]:[qover(U[1],v),qover(U[0],v),U[3],U[2]];
}
const contains=(I,v)=>{
    const l=qcmp(v,I[0]),u=qcmp(v,I[1]);
    return (l>0||(!l&&!I[2]))&&(u<0||(!u&&!I[3]));
};
function choose(I){
    assert(!empty(I)&&I[0]!==null&&I[1]!==null);
    return qover(qplus(I[0],I[1]),2n);
}
const translate=(I,q)=>[qplus(I[0],q),qplus(I[1],q),I[2],I[3]];
function strictCells(v){
    // Coordinates use units of 2^-1075. Zero is held at its literal exact value.
    return v.map(x=>x===0?[originZero,originZero,false,false]:cell(x).map(n=>ratio(n)).concat(true,true));
}
function fitLiteralDirection(P0,P1,O,D){
    const A=strictCells(P0),B=strictCells(P1),C=strictCells(O),dir=D.map(x=>2n*exact(x));
    assert(dir.some(x=>x!==0n));
    let t0=[null,null,false,false],t1=[null,null,false,false],u=[null,null,false,false];
    for(let j=0;j<3;j++){
        const [a,b,c]=[diffI(A[j],C[j]),diffI(B[j],C[j]),diffI(B[j],A[j])];
        if(dir[j]===0n){
            if(![a,b,c].every(k=>contains(k,originZero)))return 'fixed direction: zero-component cells disjoint';
        }else{
            t0=bound(t0,divI(a,dir[j]));t1=bound(t1,divI(b,dir[j]));u=bound(u,divI(c,dir[j]));
            if(empty(t0)||empty(t1)||empty(u))return 'fixed direction: parameter interval empty';
        }
    }
    const U=bound(u,diffI(t1,t0));
    if(empty(U))return 'fixed direction: shared origin infeasible';
    const shift=choose(U),T0=bound(t0,translate(t1,qsub(originZero,shift)));
    assert(!empty(T0));
    const q0=choose(T0),q1=qplus(q0,shift);
    assert(contains(t0,q0)&&contains(t1,q1)&&contains(u,shift));
    for(let j=0;j<3;j++){
        const da=qtimes(q0,dir[j]),db=qtimes(q1,dir[j]);
        const J=bound(bound(C[j],translate(A[j],qsub(originZero,da))),translate(B[j],qsub(originZero,db)));
        assert(!empty(J));
        const z=choose(J);
        assert(contains(C[j],z)&&contains(A[j],qplus(z,da))&&contains(B[j],qplus(z,db)));
    }
    return 'fixed direction: strict witness';
}
assert.equal(fitLiteralDirection([1,1/3,0],[2,2/3,0],[0,0,0],[3,1,0]),'fixed direction: strict witness');
assert.equal(fitLiteralDirection([0,adjacent(1,false),0],[1,adjacent(1,true),0],[0,1,0],[1,-0,0]),'fixed direction: zero-component cells disjoint');
assert.equal(fitLiteralDirection([1,0,0],[2,0,0],[0,0,0],[1,0,0]),'fixed direction: strict witness');

