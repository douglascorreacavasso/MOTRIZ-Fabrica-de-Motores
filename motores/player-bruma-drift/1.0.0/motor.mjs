function side({bank}){
 return {v:36*(bank-.5)};
}
function gust({wind}){
 return {g:12*(wind-.5)};
}
function drift(d){
 return {vx:side(d).v+gust(d).g};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.bank)||d.bank<0||d.bank>1)throw Error();
  if(!Number.isFinite(d.wind)||d.wind<0||d.wind>1)throw Error();
  return drift(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
