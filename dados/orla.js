function dermis({grain,flush}){
 return {tone:.91+.09*grain,red:.12*flush,rough:.53+.18*grain};
}
function weave9({grain,fiber}){
 return {relief:.3*grain+.7*fiber,sheen:.22*fiber};
}
function relief9(d){
 const a=dermis(d),b=weave9(d);
 return {...a,...b,height:b.relief*(1-d.flush)+d.flush*d.grain};
}
function gaze9({blink,worry,effort}){
 return {upper:(1-blink)*(1+.16*worry-.35*effort),inner:.24*worry-.31*effort};
}
function follow9({phase,worry}){
 const lead=Math.sin(Math.PI*phase);
 return {lean:lead*lead,trail:Math.sin(2*Math.PI*phase)*lead,tilt:worry*.1};
}
function acting9(d){
 const a=gaze9(d),b=follow9(d);
 return {...a,...b,brow:a.inner+.07*b.trail,sway:.16*b.trail+.05*b.lean};
}
if(typeof module==='object')module.exports={dermis,weave9,relief9,gaze9,follow9,acting9};
