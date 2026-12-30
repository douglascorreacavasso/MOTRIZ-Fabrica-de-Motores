function tempo({count,life,phase}){
 const load=(17-count)/17;
 const delay=Math.max(.32,.7+.48*load+(life===1?.22:0)-phase*.11);
 return {delay,thin:count<4,speed:Math.round((135+phase*28)*(1-.25*load))};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=1e6;
  const body=b=>[b.x,b.y,b.dx,b.dy,b.r].every(num)&&b.r>=0;
  if(!d||typeof d!=='object')throw Error();
  if(![0,1,2].includes(d.phase)||!num(d.life)||d.life<1)throw Error();
  if(!Number.isInteger(d.count)||d.count<0||d.count>17)throw Error();
  return tempo(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
