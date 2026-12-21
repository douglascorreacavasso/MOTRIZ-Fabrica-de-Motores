// Regra da cola (pedido do Douglas, 10/11): vale para TODO modelo que usa cola, no site inteiro.
//  1. Colar pede papel A MAIS: a aba de cola (a folga) é uma faixa além da forma, e é ela que vai ser colada. O tamanho do papel,
//     do molde e das outras dobras já tem de contar com essa faixa (senão a peça sai menor ou torta).
//  2. Cola só na aba, em camada fina, deixando uns 2 mm sem cola junto do vinco: cola no vinco endurece o papel e a dobra não fecha.
//  3. Esperar a cola SECAR antes de dobrar, fechar ou mexer na peça: dobrar com a cola úmida desloca a peça e enruga o papel.
// aplicarTextos(lista) põe esses avisos em qualquer passo a passo em texto; conferir(lista) diz o que falta (usado pelos testes).
(function(raiz){
"use strict";
var FOLGA_MM=2,ABA_MM=10;
var PREPARO="Antes de colar: a aba de cola é papel a mais, além da forma (o molde já conta com ela). Passe cola fina só na aba e deixe uns "+FOLGA_MM+" mm sem cola junto do vinco: cola no vinco endurece o papel e a dobra não fecha.";
// espessura (Douglas, 10/11, no papel de verdade): onde passou fita o papel ficou mais grosso e isso mudou a dobra
var ESPESSURA="A parte colada fica mais grossa: a fita dupla-face tem quase a espessura de outra folha e muda a dobra. Prefira cola em bastão ou cola branca bem fina; vinque ANTES de colar as dobras que passam pela parte colada; e onde uma dobra passa por cima dela, dobre com 1 mm de folga para fora.";
var SECAR="Espere a cola secar antes de dobrar ou fechar (cola branca: uns 15 minutos; cola em bastão: uns 5). Se dobrar com a cola úmida, a peça escorrega e o papel enruga.";
function temCola(t){return /(^|[^a-zà-ú])(cole|colem|passe cola|passar cola)([^a-zà-ú]|$)/i.test(t||"")&&!/\b(sem cola|não precisa de cola|nada é colado)\b/i.test(t||"");}
function falaSecar(t){return /\bsec(ar|a|ou|ando)\b/i.test(t||"");}
function falaPreparo(t){return /mm sem cola|sem cola junto (do|ao) vinco/i.test(t||"");}
// devolve uma cópia da lista com o preparo antes do primeiro passo de cola e "espere secar" depois de cada trecho de cola
var SECAR_CURTO="Espere a cola secar antes de continuar.";
function aplicarTextos(lista){if(!lista||!lista.length)return lista;var out=[],viuPreparo=lista.some(falaPreparo),viuSecar=false,i;
    for(i=0;i<lista.length;i++){var t=lista[i],c=temCola(t);if(c&&!viuPreparo){out.push(PREPARO);out.push(ESPESSURA);viuPreparo=true;}out.push(t);
        if(c&&!falaSecar(t)){var prox=lista[i+1];if(!(prox&&(temCola(prox)||falaSecar(prox)))){out.push(viuSecar?SECAR_CURTO:SECAR);viuSecar=true;}}}
    return out;}
// para receitas de dobra (passos-objeto): o mesmo, com passos sem movimento (o papel fica onde está)
function aplicarPassos(passos){var out=[],viu=passos.some(function(s){return falaPreparo(s.t);});
    passos.forEach(function(s,i){var c=temCola(s.t);if(c&&!viu){out.push({t:PREPARO});out.push({t:ESPESSURA});viu=true;}out.push(s);
        if(c&&!falaSecar(s.t)){var p=passos[i+1];if(!(p&&(temCola(p.t)||falaSecar(p.t))))out.push({t:SECAR});}});
    return out;}
// o que falta num passo a passo que usa cola
function conferir(lista){var txt=(lista||[]).map(function(x){return typeof x==="string"?x:(x&&x.t)||"";}),prob=[];if(!txt.some(temCola))return prob;
    if(!txt.some(falaPreparo))prob.push("não diz a folga de "+FOLGA_MM+" mm sem cola junto do vinco");
    if(!txt.some(function(t){return /mais grossa/i.test(t);}))prob.push("não avisa que a cola ou a fita deixam o papel mais grosso");
    if(!txt.some(function(t){return /\baba/i.test(t);}))prob.push("não diz qual aba (papel a mais) recebe a cola");
    txt.forEach(function(t,i){if(!temCola(t)||falaSecar(t))return;for(var j=i+1;j<txt.length;j++){if(falaSecar(txt[j]))return;if(!temCola(txt[j]))break;}prob.push("passo "+(i+1)+" cola e não manda esperar secar");});
    return prob;}
// montagem de papercraft (máscaras, formas, poliedros): peças com abas numeradas
function montagemPapercraft(nPecas,nAbas,abaCm){var a=(abaCm||.8)*10;return aplicarTextos([
    "Imprima o molde em papel de 180 g/m² e recorte cada peça pela linha cheia, junto com as abas cinza ("+a.toFixed(0)+" mm: é o papel a mais que vai ser colado).",
    "Vinque todas as linhas de dobra com uma régua e uma caneta sem tinta antes de colar: montanha para fora, vale para dentro.",
    "Passe cola na aba de número 1 e cole por baixo da borda que tem o mesmo número. Faça uma aba por vez, na ordem dos números ("+nAbas+" abas em "+nPecas+(nPecas>1?" peças":" peça")+").",
    "Segure cada aba até a cola pegar e só então dobre a próxima face."]);}
var API={ESPESSURA:ESPESSURA,SECAR_CURTO:SECAR_CURTO,FOLGA_MM:FOLGA_MM,ABA_MM:ABA_MM,PREPARO:PREPARO,SECAR:SECAR,temCola:temCola,aplicarTextos:aplicarTextos,aplicarPassos:aplicarPassos,conferir:conferir,montagemPapercraft:montagemPapercraft};
raiz.REGRAS_COLA=API;if(typeof module!=="undefined"&&module.exports)module.exports=API;
})(typeof window!=="undefined"?window:globalThis);
