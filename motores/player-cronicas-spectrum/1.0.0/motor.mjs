function spectrum({rgb}){
 const l=rgb.map(([r,g,b])=>Math.round(.2126*r+.7152*g+.0722*b)).sort((a,b)=>a-b);
 const q=x=>l[Math.floor((l.length-1)*x)];
 return {low:q(.08),mid:q(.5),high:q(.92),clipped:l.filter(x=>x<5||x>250).length/l.length};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.rgb)||!d.rgb.length||d.rgb.length>65536||!d.rgb.every(v=>Array.isArray(v)&&v.length===3&&v.every(n=>Number.isFinite(n)&&n>=0&&n<=255)))throw Error();
  return spectrum(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
