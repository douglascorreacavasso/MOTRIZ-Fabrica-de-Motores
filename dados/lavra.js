function rendimento({tool}){
 return {yield:[1,3,6][Math.round(tool*2)]};
}
function espaco({stock}){
 return {free:16-Math.round(stock*16)};
}
function extracao(d){
 return {amount:Math.min(rendimento(d).yield,espaco(d).free)};
}
if(typeof module==='object')module.exports={extracao};
