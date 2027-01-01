function orbital({blink,pain,focus}){
 return {open:(1-blink)*(1-.63*pain-.21*focus),slant:.4*focus-.27*pain};
}
function labial({pain,focus,joy}){
 return {gap:Math.min(1,.85*pain+.18*focus+.17*joy),corner:joy-.65*pain,flare:.2*focus+.5*pain};
}
function mask3d(d){
 const a=orbital(d),b=labial(d);
 return {...a,...b,chin:b.gap*.009,cheek:d.joy*.004+d.pain*.002};
}
function lunge({phase}){
 const wind=Math.sin(Math.PI*Math.min(1,phase/.34));
 const hit=Math.sin(Math.PI*Math.max(0,(phase-.34)/.66));
 return {reach:hit*hit,wind:wind*wind};
}
function recoil({pain,guard}){
 return {back:pain*(1-.8*guard),brace:guard*.45};
}
function duelPose(d){
 const a=lunge(d),b=recoil(d);
 return {...a,...b,twist:.48*a.wind-.84*a.reach+b.brace,offset:.46*a.reach-.11*a.wind-.24*b.back};
}
if(typeof module==='object')module.exports={orbital,labial,mask3d,lunge,recoil,duelPose};
