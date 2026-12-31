function twill({x,y}){
 const a=x*Math.PI/4,b=y*Math.PI/4;
 const over=((Math.floor(x/8)+Math.floor(y/8))%4)<2;
 const fiber=Math.sin((over?x:y)*Math.PI*.75);
 return {height:.5+.32*Math.cos(over?a:b)+.08*fiber+.065*Math.cos((a-b)*.25)};
}
export function executar({dados:d}={}){
 try{
  if(!["x", "y"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.x<0||d.x>99999)throw Error();
  if(d.y<0||d.y>99999)throw Error();
  return twill(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
