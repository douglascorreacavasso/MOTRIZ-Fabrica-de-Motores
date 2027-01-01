function affect({mood,stress}){
 const cheek=Math.max(0,mood),pain=Math.max(0,-mood);
 return {cheek,brow:6*pain-4*stress,arch:5*stress+2*cheek,smile:6*mood,squint:.28*cheek+.16*stress};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.mood)||d.mood<-1||d.mood>1)throw Error();
  if(!Number.isFinite(d.stress)||d.stress<0||d.stress>1)throw Error();
  return affect(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
