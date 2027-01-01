function lipArc({side}){
 const taper=(1-side*side)**.82;
 return {upper:taper*(7.6+1.9*Math.exp(-(((side-.29)/.17)**2))),lower:10.3*taper};
}
function syllable({opening,phase}){
 return {gap:11*opening*Math.sin(Math.PI*phase)**2};
}
function mouthAction({side,opening,phase}){
 const {upper,lower}=lipArc({side});
 const {gap}=syllable({opening,phase});
 return {upper,lower,space:gap*(1-side*side)**1.4};
}
function strideCurve({phase}){
 return {distance:phase*phase*(3-2*phase)};
}
function swordCurve({strike}){
 return {swing:Math.sin(Math.PI*strike)**2};
}
function fieldAction({phase,strike}){
 return {...strideCurve({phase}),...swordCurve({strike})};
}
if(typeof module==='object')module.exports={mouthAction,fieldAction};
