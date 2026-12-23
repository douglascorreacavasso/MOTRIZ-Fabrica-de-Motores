const c=require('./collision-core.cjs');
const bounds={min:[0,0,0],max:[20,20,20]};
const obstacle={min:[8,8,8],max:[12,12,12]};
const hit=c.check([[0,10,10],[20,10,10]],bounds,[obstacle]);
const clear=c.check([[2,2,2],[18,2,2]],bounds,[obstacle]);
const outside=c.check([[2,2,2],[21,2,2]],bounds,[obstacle]);
const tangent=c.check([[2,7.5,10],[18,7.5,10]],bounds,[obstacle],0.5);
let rejects=false;try{c.check([[0,0,0],[NaN,2,2]],bounds,[])}catch(e){rejects=true}
console.log(JSON.stringify({checks:{virtual_collision:hit.count===1&&Math.abs(hit.issues[0].t-.4)<1e-9,clear:clear.valid===true,outside:outside.count===1&&outside.issues[0].type==='limite',margin:tangent.count===1,nonfinite_rejected:rejects},hit,clear,outside,tangent}));
