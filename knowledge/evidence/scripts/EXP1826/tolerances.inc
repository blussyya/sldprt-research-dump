function toleranceRecord(raw,n,s,ctx){
 if(!n)return {kind:'unbound'};
 if(!s)return {id:n.index,...ctx,kind:'omitted slot'};
 assert(s.kind==='f'&&s.start>=n.start&&s.end<=n.end&&s.end===s.start+8);
 const bits=raw.subarray(s.start,s.end).toString('hex'),value=raw.readDoubleBE(s.start);
 const literalNull=bits==='c2bc928f996e0000';
 assert(literalNull?s.value===null&&n.values.tolerance===null:Object.is(value,s.value)&&Object.is(value,n.values.tolerance));
 let kind=literalNull?'literal-null':!Number.isFinite(value)?'nonfinite':value>0?'positive':value===0?'zero':'negative';
 return {id:n.index,...ctx,kind,offset:s.start,bits};
}
