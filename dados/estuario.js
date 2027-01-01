function neckFit({build}){
 return {rx:76+6*build,rz:84+6*build};
}
function throatDrop({front}){
 return {drop:40*front*front+12*front**12};
}
function collarFit(d){
 const a=neckFit(d),b=throatDrop(d);
 return {...a,...b,y:-136-b.drop};
}
function chinShade({depth}){
 return {occlusion:.38*depth};
}
function softLight({ratio,contrast}){
 return {fill:ratio*1.4,key:1.4+contrast};
}
function portraitLight(d){
 const a=chinShade(d),b=softLight(d);
 return {...a,...b,gain:1-a.occlusion};
}
if(typeof module==='object')module.exports={neckFit,throatDrop,collarFit,chinShade,softLight,portraitLight};
