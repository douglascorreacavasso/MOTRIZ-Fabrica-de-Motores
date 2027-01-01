function watchRange({distance,reach}){
 return {inside:distance<=reach};
}
function danger({progress,armor}){
 return {priority:progress+.01*armor};
}
function sentry(d){
 return {score:watchRange(d).inside?danger(d).priority:-1};
}
function parabola({phase}){
 return {height:4*phase*(1-phase)};
}
function blast({radius}){
 return {power:1-radius*radius};
}
function mortar(d){
 return {...parabola(d),...blast(d)};
}
if(typeof module==='object')module.exports={sentry,mortar};
