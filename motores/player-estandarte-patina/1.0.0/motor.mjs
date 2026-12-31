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
function grain({pixels,width,base}){
 const n=pixels.length,rough=new Uint8Array(n*4);
 let sum=0;
 for(let i=0;i<n;i++){
  const x=i%width,l=x?i-1:i,r=x===width-1?i:i+1,u=i<width?i:i-width,d=i+width<n?i+width:i;
  const h=pixels[i],avg=(pixels[l]+pixels[r]+pixels[u]+pixels[d])*.25;
  const v=Math.min(255,Math.max(16,Math.round(base*255+(128-h)*.26+Math.abs(h-avg)*.7)));
  sum+=v;rough.fill(v,i*4,i*4+3);rough[i*4+3]=255;
 }
 return {rough,mean:sum/n};
}
function patina(d){
 const {normal}=slope(d),{rough,mean}=grain(d);
 let relief=0;
 for(let i=2;i<normal.length;i+=4)if(normal[i]<254)relief++;
 return {normal,rough,mean,relief};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;
  if(!Array.isArray(d.pixels)||!d.pixels.length||d.pixels.length>524288||!Number.isInteger(d.width)||d.width<2||d.pixels.length%d.width||!d.pixels.every(n=>num(n)&&n<=255))throw Error();
  if(!num(d.strength)||d.strength>8)throw Error();
  if(!num(d.base)||d.base>1)throw Error();
  return patina(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
