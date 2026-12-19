'use strict';
const assert=require('node:assert/strict');
const mod=(a,n)=>(a%n+n)%n;

function seeds(U,V) {
    assert(Number.isInteger(U)&&Number.isInteger(V)&&U===2*V&&V>=16);
    const t=(u,v)=>[v===0||v===V?-1:mod(u,U),v];
    const up=(u,v)=>[t(u,v),t(u+1,v),t(u,v+1)];
    const nw=(u,v)=>[t(u,v),t(u,v+1),t(u-1,v+1)];
    const down=(u,v)=>[t(u,v),t(u-1,v),t(u,v-1)];
    const se=(u,v)=>[t(u,v),t(u,v-1),t(u+1,v-1)];
    const top=u=>[t(u,V-1),t(u,V),t(u-1,V-1)];
    const bottom=u=>[t(u,0),t(u,1),t(u-1,1)];
    const midS=u=>[t(u,1),t(u,0),t(u+1,1)];
    const startN=u=>[t(u,V),t(u,V-1),t(u+1,V-1)];
    const endN=u=>[t(u,V-1),t(u+1,V-1),t(u,V)];
    const endS=u=>[t(u,1),t(u-1,1),t(u,0)];
    // The boundary choices are fitted on SW2022 C14. The archive does not supply these offsets.
    const rev=[up(U-4,7),nw(U-4,7),top(V+4),down(V+3,V-1),nw(V+2,1),
        se(V+3,V-3),midS(U-1),bottom(V+1),se(V+3,V-1),
        down(4,V-3),down(2,V-1),down(3,V-2)];
    for(let u=5;u<=V-1;u++)rev.push(down(u,V+1-u));
    rev.push(up(V-1,1),bottom(V+2));
    for(let u=V+4;u<=U-3;u++)rev.push(down(u,U-1-u));
    rev.push(up(U-3,1),se(V+3,V-2));
    const pair=u=>[top(u),down(u-1,V-1)];
    rev.push(...pair(2));
    for(let v=3;v<V;v++){
        rev.push(se(V+1-v,v));
        if(v>=4)rev.push(...pair(V+7-v));
        if(v<=V-4)rev.push(se(U-1-v,v));
        if(v>=4&&v<=6)rev.push(...pair(5-v));
        if(v===7)rev.push(nw(U-3,5));
        if(v===10)rev.push(down(U-4,V-1));
        if(v>=11)rev.push(...pair(U+7-v));
    }
    rev.push(startN(U-3),top(V+7),endN(V+5),top(7),endN(5),
        nw(V+6,V-2),nw(6,V-2),nw(U-3,6),endS(U-2),endS(V));
    assert.equal(rev.length,8*V-14);
    return rev.reverse();
}
module.exports={seeds};
