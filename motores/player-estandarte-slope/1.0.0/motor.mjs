function slope({pixels,width,strength}){
 const n=pixels.length,normal=new Uint8Array(n*4);
 for(let i=0;i<n;i++){
  const x=i%width,l=x?i-1:i,r=x===width-1?i:i+1,u=i<width?i:i-width,d=i+width<n?i+width:i;
  const a=(pixels[l]-pixels[r])*strength/255,b=(pixels[d]-pixels[u])*strength/255;
  const f=127/Math.sqrt(1+a*a+b*b);
  normal[4*i]=Math.round(128+a*f);normal[4*i+1]=Math.round(128+b*f);
  normal[4*i+2]=Math.round(128+f);normal[4*i+3]=255;
 }
 return {normal};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;
  if(!Array.isArray(d.pixels)||!d.pixels.length||d.pixels.length>524288||!Number.isInteger(d.width)||d.width<2||d.pixels.length%d.width||!d.pixels.every(n=>num(n)&&n<=255))throw Error();
  if(!num(d.strength)||d.strength>8)throw Error();
  return slope(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
