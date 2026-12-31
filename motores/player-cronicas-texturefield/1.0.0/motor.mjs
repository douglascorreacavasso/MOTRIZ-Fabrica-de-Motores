function textureField({rgb,width}){
 let energy=0,count=0;
 for(let i=0;i<rgb.length;i++){
  for(const j of [i%width?i-1:-1,i-width]){
   if(j<0)continue;
   const a=rgb[i],b=rgb[j];
   energy+=Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);count++;
  }
 }
 return {detail:Math.round(energy/Math.max(1,count)/Math.sqrt(3))};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.rgb)||!d.rgb.length||d.rgb.length>65536||!d.rgb.every(v=>Array.isArray(v)&&v.length===3&&v.every(n=>Number.isFinite(n)&&n>=0&&n<=255)))throw Error();
  if(!Number.isInteger(d.width)||d.width<1||d.rgb.length%d.width)throw Error();
  return textureField(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
