function eyelid({blink,strain}){
 return {close:blink+(1-blink)*strain*.29,crease:strain*1.8};
}
function zygoma({smile,strain}){
 return {lift:smile*4-strain*2,cheek:smile*2+strain};
}
function faceField(d){
 const a=eyelid(d),b=zygoma(d);
 return {...a,...b,arch:2*b.lift/4-a.crease};
}
function textile({warp,weft}){
 return {height:.65*warp+.35*weft,rough:.74+.16*weft};
}
function seam({edge,tension}){
 return {ridge:edge*(1-.3*tension),fold:tension*.7};
}
function tailoring(d){
 const a=textile(d),b=seam(d);
 return {...a,...b,relief:a.height*.6+b.ridge*.4};
}
if(typeof module==='object')module.exports={eyelid,zygoma,faceField,textile,seam,tailoring};
