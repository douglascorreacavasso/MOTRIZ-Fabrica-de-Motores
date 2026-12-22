'use strict';
const path=require('node:path'),fs=require('node:fs');
const G=require(path.join(__dirname,'upstream','js','popup180.js'));
const x=JSON.parse(fs.readFileSync(0,'utf8'));
const g=G.poligonos3D(x.pecas,x.angulo);
if(g.cena.erros.length){
 const r=g.cena.erros[0];
 process.stdout.write(JSON.stringify({erro:r.motivo,classe:'entrada_rejeitada',camada:'upstream'}));
}else{
 const c=G.cruzamentos(x.pecas,{angulos:[x.angulo],folga:.005,zonaCola:0,poligonos:()=>g});
 const pairs=[...new Set(c.map(z=>[z.id,z.outro].sort((a,b)=>a-b).join(',')))].sort().map(k=>k.split(',').map(Number));
 process.stdout.write(JSON.stringify({resultado:{poligonos:g.polis.length,pares:pairs,erros:g.cena.erros}}));
}

