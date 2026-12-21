
// Dobraduras básicas (Claude, 08/11): balão, barquinho, come-come, chapéu de jornal, sanfona e as bases padrão.
// Coordenadas do papel aberto: lado da folha = 1 (o barquinho e o chapéu usam folha A4 em pé: 0,707 x 1).
// Todos os passos planos são conferidos no Node (testar_dobras.js): área do papel, papel sem esticar e camadas.
// As formas 3D finais do balão e do barquinho são aproximações visuais (o ar e a mão deformam o papel de verdade);
// o come-come e a sanfona abrem de forma rígida, com as distâncias do papel preservadas.
(function(raiz){
"use strict";
var A=Math.SQRT1_2,s=.5-A/2; // folha A4 em pé e altura da aba do chapéu
var O=[.5,.5],cA=[0,0],cB=[1,0],cC=[1,1],cD=[0,1],mAB=[.5,0],mBC=[1,.5],mCD=[.5,1],mDA=[0,.5];
// base bomba d'água: 8 triângulos do papel levados ao triângulo final (camada 3 = frente)
var BOMBA={t:"Empurre as laterais para dentro pelos vincos e achate: é a base bomba d'água (um triângulo com duas abas de cada lado).",sinais:[-1,-1,1,1,1,1,-1,-1],grupos:[
 {r:[O,cA,mAB],para:[[.5,.5],[0,0],[.5,0]],c:3},{r:[O,cA,mDA],para:[[.5,.5],[0,0],[.5,0]],c:2},{r:[O,cD,mDA],para:[[.5,.5],[0,0],[.5,0]],c:1},{r:[O,cD,mCD],para:[[.5,.5],[0,0],[.5,0]],c:0},
 {r:[O,cC,mCD],para:[[.5,.5],[1,0],[.5,0]],c:0},{r:[O,cC,mBC],para:[[.5,.5],[1,0],[.5,0]],c:1},{r:[O,cB,mBC],para:[[.5,.5],[1,0],[.5,0]],c:2},{r:[O,cB,mAB],para:[[.5,.5],[1,0],[.5,0]],c:3}]};
var VINCOS_BOMBA=[
 {t:"Dobre na diagonal e desdobre, deixando só o vinco.",leva:[[1,1],[0,0]],vinco:true},
 {t:"Dobre na outra diagonal e desdobre.",leva:[[0,1],[1,0]],vinco:true},
 {t:"Dobre ao meio para trás (montanha) e desdobre.",p:[0,.5],q:[1,.5],mover:[.5,.9],tipo:"montanha",vinco:true},
 {t:"Dobre ao meio no outro sentido, para trás, e desdobre.",p:[.5,0],q:[.5,1],mover:[.9,.5],tipo:"montanha",vinco:true}];
// base preliminar (quadrada): o contrário da bomba d'água
var r2=Math.SQRT2/4,Ot=[.5,Math.SQRT1_2],Kb=[.5,0],Lp=[.5-r2,r2],Rp=[.5+r2,r2];
var PRELIM={t:"Junte as quatro pontas embaixo, empurrando os lados para dentro, e achate: é a base preliminar (um quadrado com abas).",sinais:[1,-1,1,-1,-1,-1,-1,-1],grupos:[
 {r:[O,mDA,cA],para:[Ot,Lp,Kb],c:3},{r:[O,cA,mAB],para:[Ot,Kb,Rp],c:3},{r:[O,mDA,cD],para:[Ot,Lp,Kb],c:2},{r:[O,cD,mCD],para:[Ot,Kb,Lp],c:1},
 {r:[O,mCD,cC],para:[Ot,Lp,Kb],c:0},{r:[O,cC,mBC],para:[Ot,Kb,Rp],c:0},{r:[O,mBC,cB],para:[Ot,Rp,Kb],c:1},{r:[O,cB,mAB],para:[Ot,Kb,Rp],c:2}]};
// lado do balão (repetido atrás depois de virar): a = camada limite das abas da frente; d = passo das pontas
function ladoBalao(a,ponta,frase){return [
 {t:"Leve a ponta de baixo à esquerda, só da aba da frente, até a ponta de cima."+frase,leva:[[0,0],[.5,.5]],acima:a},
 {t:"Faça o mesmo com a ponta da direita: forma um losango.",leva:[[1,0],[.5,.5]],acima:a},
 {t:"Leve a ponta da esquerda do losango até o centro.",leva:[[.25,.25],[.5,.25]],acima:a},
 {t:"Leve a ponta da direita até o centro.",leva:[[.75,.25],[.5,.25]],acima:a},
 {t:"Dobre para baixo as duas pontinhas soltas do alto.",p:[0,.375],q:[1,.375],mover:[.5,.49],acima:ponta}];}
function enfiar(k){return [
 {t:"Enfie a pontinha da esquerda no bolso do triângulo ao lado.",leva:[[.5,.375],[.375,.25]],de:k,xmax:.5,bolso:true},
 {t:"Enfie a pontinha da direita no outro bolso.",leva:[[.5,.375],[.625,.25]],de:k,xmin:.5,bolso:true}];}
var balao={nome:"Balão quadrado (bomba d'água)",w:1,h:1,passos:[].concat(VINCOS_BOMBA,[BOMBA],ladoBalao(1.5,3.5,""),enfiar(10),
 [{t:"Vire o modelo.",virar:true}],ladoBalao(-1.5,.5," (agora deste lado)"),enfiar(18),
 [{t:"Assopre no furinho da ponta de baixo: o balão enche. (Forma 3D aproximada, ainda não homologada: o ar abre as dobras; o papel não deve se alongar.)",inflar:{h:.125,borda:.2,encolhe:.42}}])};
// balão junino de dobradura (plano, com dois vincos de gomo que dão volume): forma tradicional de festa junina
function poseJunino(u){var a=u*55*Math.PI/180,t=1/3,c=Math.cos(a)*t,z=-Math.sin(a)*t;return {regioes:[
 {poli:[[-1,-1],[t,-1],[t,2],[-1,2]],de:[[t,0],[t,1],[0,0]],para:[[t,0,0],[t,1,0],[t-c,0,z]]},
 {poli:[[t,-1],[2*t,-1],[2*t,2],[t,2]],de:[[t,0],[2*t,0],[t,1]],para:[[t,0,0],[2*t,0,0],[t,1,0]]},
 {poli:[[2*t,-1],[2,-1],[2,2],[2*t,2]],de:[[2*t,0],[1,0],[2*t,1]],para:[[2*t,0,0],[2*t+c,0,z],[2*t,1,0]]}],meio:"baixo"};} // 30/11: gomos dobram para trás em volta da face de trás (antes a frente varria a faixinha de trás)
var junino={nome:"Balão junino",w:1,h:1,passos:[
 {t:"Com a cor para cima, dobre para trás o canto de baixo à esquerda, de meia altura até perto do meio da borda de baixo.",p:[0,.5],q:[.35,0],mover:[0,0],tipo:"montanha"},
 {t:"Faça o mesmo com o canto de baixo à direita: o balão afina embaixo.",p:[1,.5],q:[.65,0],mover:[1,0],tipo:"montanha"},
 {t:"Dobre para trás uma pontinha do canto de cima à esquerda, para arredondar.",p:[0,.86],q:[.14,1],mover:[0,1],tipo:"montanha"},
 {t:"Arredonde também o canto de cima à direita.",p:[1,.86],q:[.86,1],mover:[1,1],tipo:"montanha"},
 {t:"Dobre para trás a faixinha de baixo: é a boca do balão, onde ficava a bucha.",p:[0,.07],q:[1,.07],mover:[.5,.02],tipo:"montanha"},
 {t:"Marque o primeiro gomo: dobre na linha de um terço e desdobre.",p:[1/3,0],q:[1/3,1],mover:[.1,.5],tipo:"montanha",vinco:true},
 {t:"Marque o segundo gomo, na linha de dois terços.",p:[2/3,0],q:[2/3,1],mover:[.9,.5],tipo:"montanha",vinco:true},
 {t:"Dobre de leve os dois gomos para trás: o balão ganha volume e fica em pé. Pinte listras ou enfeite com tirinhas de papel de seda.",pose3d:poseJunino}]};
// come-come: 4 pontas ao centro, vira, 4 pontas ao centro de novo, abre em 3D (abertura rígida)
function poseComeCome(u){var th=(90-u*76)*Math.PI/180,a=.25*Math.sin(th),b=.25*Math.cos(th),k,z;
    if(b<1e-6){k=.25;z=0;}else{var AA=b*b+.0625,BB=-.125*a,CC=.00390625-.125*b*b;k=(-BB+Math.sqrt(Math.max(0,BB*BB-4*AA*CC)))/(2*AA);z=(.0625-a*k)/b;}
    var C=[.5,.5],e=[[0,-1],[1,0],[0,1],[-1,0]],reg=[],C3=[.5,.5,0];
    var M=function(i){return [.5+a*e[i][0],.5+a*e[i][1],b];},K=function(i){var j=(i+1)%4;return [.5+k*(e[i][0]+e[j][0]),.5+k*(e[i][1]+e[j][1]),z];};
    for(var i=0;i<4;i++){var j=(i+1)%4,m1=[.5+.25*e[i][0],.5+.25*e[i][1]],m2=[.5+.25*e[j][0],.5+.25*e[j][1]],kk=[.5+.25*(e[i][0]+e[j][0]),.5+.25*(e[i][1]+e[j][1])];
        reg.push({de:[C,m1,kk],para:[C3,M(i),K(i)]},{de:[C,kk,m2],para:[C3,K(i),M(j)]});}
    return {regioes:reg,alturaLocal:true,escalaGap:.6};} // 30/11: espessura pela altura local e 60% da folga: no fim do passo o papel atravessava até 66 vezes, agora até 20
var comecome={nome:"Come-come (quem-quem)",w:1,h:1,corParaBaixo:true,passos:[
 {t:"Dobre na diagonal e desdobre.",leva:[[1,1],[0,0]],vinco:true},{t:"Dobre na outra diagonal e desdobre: o centro fica marcado.",leva:[[0,1],[1,0]],vinco:true},
 {t:"Leve o canto de baixo à esquerda até o centro.",leva:[[0,0],[.5,.5]]},{t:"Leve o canto de baixo à direita até o centro.",leva:[[1,0],[.5,.5]]},
 {t:"Leve o canto de cima à direita até o centro.",leva:[[1,1],[.5,.5]]},{t:"Leve o último canto até o centro: formou um losango.",leva:[[0,1],[.5,.5]]},
 {t:"Vire o modelo.",virar:true},
 {t:"De novo: leve a ponta de baixo até o centro.",leva:[[.5,0],[.5,.5]]},{t:"Leve a ponta da direita até o centro.",leva:[[1,.5],[.5,.5]]},
 {t:"Leve a ponta de cima até o centro.",leva:[[.5,1],[.5,.5]]},{t:"Leve a ponta da esquerda até o centro: formou um quadrado.",leva:[[0,.5],[.5,.5]]},
 {t:"Dobre ao meio e desdobre (escreva números nos triângulos e cores nos quadrados).",p:[.25,.5],q:[.75,.5],mover:[.5,.7],vinco:true},
 {t:"Dobre ao meio no outro sentido e desdobre.",p:[.5,.25],q:[.5,.75],mover:[.7,.5],vinco:true},
 {t:"Enfie os dedos embaixo dos quatro quadrados e empurre as pontas para o meio: o come-come abre e fecha.",pose3d:poseComeCome}]};
// chapéu de jornal e barquinho: folha A4 em pé (largura A, altura 1)
var CHAPEU=[
 {t:"Dobre a folha ao meio, de cima para baixo.",p:[0,.5],q:[A,.5],mover:[A/2,.9]},
 {t:"Leve o canto de cima à esquerda até a linha do meio.",leva:[[0,.5],[A/2,s]]},
 {t:"Leve o canto de cima à direita até a linha do meio.",leva:[[A,.5],[A/2,s]]},
 {t:"Dobre para cima a faixa de baixo, só a camada da frente.",p:[0,s],q:[A,s],mover:[A/2,s/2],acima:.5},
 {t:"Dobre para trás a pontinha da faixa que sobrou à esquerda.",p:[0,s],q:[A/2,.5],mover:[.02,2*s-.02],tipo:"montanha",de:4},
 {t:"Dobre para trás a pontinha da direita.",p:[A,s],q:[A/2,.5],mover:[A-.02,2*s-.02],tipo:"montanha",de:4},
 {t:"Vire o modelo.",virar:true},
 {t:"Dobre para cima a outra faixa.",p:[0,s],q:[A,s],mover:[A/2,s/2],acima:-.5},
 {t:"Dobre para trás a pontinha da esquerda.",p:[0,s],q:[A/2,.5],mover:[.02,2*s-.02],tipo:"montanha",de:8},
 {t:"Dobre para trás a pontinha da direita. O chapéu está pronto.",p:[A,s],q:[A/2,.5],mover:[A-.02,2*s-.02],tipo:"montanha",de:8}];
var cx=A/2,T=[cx,.5],B=[cx,0],L=[cx-.25,.25],R=[cx+.25,.25],M2=[cx,.25],T2=[cx,.5],B2=[cx,.5-r2],L2=[cx-r2/2,.5-r2/2],R2=[cx+r2/2,.5-r2/2];
function abrirChapeu(t,ap,mid,ce,cd,top,bot,esq,dir,lim){return {t:t,limite:lim,rombo:{ap:ap,mid:mid,ce:ce,cd:cd,top:top,esq:esq,dir:dir,bot:bot},grupos:[
 {lado:"frente",r:[ap,mid,ce],para:[top,esq,bot]},{lado:"frente",r:[ap,mid,cd],para:[top,esq,bot]},
 {lado:"tras",r:[ap,mid,ce],para:[top,dir,bot]},{lado:"tras",r:[ap,mid,cd],para:[top,dir,bot]}]};}
// forma final do barquinho (refeita 10/11 pela foto do diagrama 123RF que o Douglas mandou: casco comprido, proa e popa altas nas
// pontas, fundo reto, borda do casco descendo até o meio e a vela pequena em pé no centro, com o vinco do meio).
// Cada metade do losango pequeno (frente e trás) vira um lado do barco; as camadas ficam juntas (escalaGap).
// Forma final do barquinho, refeita (10/11) pelas fotos "Origami Boot" 14 a 18 que o Douglas mandou. ERRO que achei comparando com
// as fotos: antes eu levava as pontas do losango para o lugar errado (lado esquerdo → proa, ponta de cima → vela). Nas fotos:
//  14: o losango tem uma fenda no meio, da ponta de cima até o centro; puxam-se as duas partes de cima, uma para cada lado
//  15/16: cada metade do losango (esquerda e direita) gira na ponta de baixo: a ponta de cima de cada metade vira a PROA e a POPA,
//         o canto do lado desce até a linha do fundo, e no meio aparece o miolo (as camadas de dentro), que é a VELA
//  17: o barco achatado: borda descendo da proa até o meio, vela em pé no centro, fundo reto
//  18: abre-se o casco: as camadas de fora da frente vão para um lado e as de trás para o outro
// Tudo é giro rígido de pedaços inteiros (nenhum pedaço estica): (1) o losango levanta em pé; (2) as metades de fora giram 50° na
// ponta de baixo; (3) o casco abre 35°. As camadas de dentro (miolo) ficam em pé no meio: é a vela.
function sstep(x){x=Math.min(1,Math.max(0,x));return x*x*(3-2*x);}
// Forma final do barquinho, versão 3 (10/11, depois do print do Douglas: "no 20 não saiu o barco real"). Medida contra a silhueta do
// barco pronto da foto (123RF) e das fotos Origami Boot 17-18:
//   - comprimento ≈ 2,4 × a altura; proa e popa altas nas pontas; borda reta descendo da proa até o pé da vela
//   - vela estreita no meio (≈ 1/4 do comprimento na base), ponta só um pouco acima da proa
//   - fundo reto e fechado; paredes quase em pé (boca estreita)
// Pedaços (no losango do passo 19, com o centro M): metade esquerda das camadas de fora → parede da proa; metade direita → da popa;
// camadas de fora da frente vão para um lado do casco, as de trás para o outro; o miolo (camadas de dentro) vira a vela (a parte de
// cima) e o painel do meio dentro do casco (a parte de baixo). A ponta da vela é o centro da folha; a proa e a popa são as pontas das
// faixas do chapéu — como na foto. (A mão curva o papel: a forma é aproximada; o texto do passo avisa.)
var BARCO={proaX:.25,proaZ:.20,velaZ:.215,bordaX:.06,bordaZ:.145,fundoX:.145,meioZ:.08,yFundo:.025,yBorda:.068,yPonta:.006};
// versão 4 (10/11, prints do Douglas de outros ângulos: o barco rasgava — o mesmo ponto da folha ia para dois lugares, com buraco
// no meio): depois de ficar em pé, o barco vem dos quadros do motor físico (js/barco_malha.js), em que cada ponto da folha tem UMA
// posição. Proa e popa fechadas, fundo fechado, papel sem esticar.
var MALHA=(typeof BARCO_MALHA!=="undefined"&&BARCO_MALHA)||(typeof require!=="undefined"?(function(){try{return require("./barco_malha.js");}catch(e){return null;}})():null);
// 19/11: passo 20 para no quadro que o doug marcou e o passo 21 parte dali (js/barco_malha_abre.js)
if(MALHA&&!MALHA._abre19nov&&typeof require!=="undefined"){try{require("./barco_malha_abre.js")(MALHA);}catch(e){}}
// 22/11: o mecanismo de paineis rigidos foi uma tentativa para os passos 20 e
// 21. A auditoria de 04/12 mostrou que ele tem 42 componentes separados, 8
// triangulos degenerados, salto de 105,1 mm e fundo 74% tampado. Portanto nao
// pode substituir silenciosamente a folha continua. Fica disponivel apenas
// para experimento explicito (window.BARCO_USAR_MECANISMO_FRAGMENTADO=true ou
// BARCO_USAR_MECANISMO_FRAGMENTADO=1 no Node); o site volta por padrao para
// barco_malha.js + barco_malha_abre.js.
var MALHA_FISICA=MALHA;
(function(){var usar=(typeof window!=="undefined"&&window.BARCO_USAR_MECANISMO_FRAGMENTADO===true)||(typeof process!=="undefined"&&process.env&&process.env.BARCO_USAR_MECANISMO_FRAGMENTADO==="1");if(!usar)return;var mec=(typeof BARCO_MECANISMO!=="undefined"&&BARCO_MECANISMO)||(typeof require!=="undefined"?(function(){try{return require("./barco_mecanismo.js");}catch(e){return null;}})():null);if(mec&&mec.quadros&&mec.quadros2)MALHA=mec;})();
function poseBarcoMalha(u){var Q=MALHA.quadros,B0=.5-r2,cyF=.3;
    if(u<.25){var ua=sstep(u/.25),fi=ua*Math.PI/2,ty=(cyF-B0)*ua,reg=[];
        function emPe(p){var dx=p[0]-cx,dz=p[1]-B0;return [cx+dx,B0+ty+dz*Math.cos(fi),dz*Math.sin(fi)];}
        [[T2,L2,B2],[T2,R2,B2]].forEach(function(t){reg.push({de:t,para:t.map(emPe)});});return {regioes:reg,meio:0,escalaGap:1,alturaLocal:true};} /* 06/12: altura local, igual ao desenho do passo 19 (sem salto no começo) */
    if(BMIOLO&&BMIOLO.q20){var BM=BMIOLO,ate=BM.refeito.passo20.ate,xf=sstep((u-.25)/.75)*ate,n=BM.q20.length-1,xi=xf<=n-1?xf:(n-1)+(xf-(n-1))/Math.max(1e-6,ate-(n-1)),PF=mioloAfastar(mioloQuadro(BM.q20,Math.min(n,xi))); /* 07/12: passo 20 refeito quadro a quadro na malha 4x (js/barco_miolo.js) */
        return {em:"uv",meio:0,escalaGap:0,alturaLocal:false,desempate:0 /* V05: malha compartilhada, sem afastar cada triangulo novamente. 07/12: malha 4x: afastamento de desenho .6 (com .2 o lado branco de dentro aparecia em manchas; testei .2, .6 e 1,5) */,regioes:BM.tri.map(function(t){var uv=t.map(function(i){return BM.uv[i];});return {poli:uv,de:uv,sub:true,para:t.map(function(i){return PF[i];})};})};}
    var x=sstep((u-.25)/.75)*(MALHA.fim20||Q.length-1),k=Math.min(Q.length-2,Math.floor(x)),w=x-k,A=Q[k],B=Q[k+1];
    var P=A.map(function(p,i){return [p[0]+(B[i][0]-p[0])*w,p[1]+(B[i][1]-p[1])*w,p[2]+(B[i][2]-p[2])*w];});
    return {em:"uv",meio:0,escalaGap:1,alturaLocal:true,desempate:(typeof BARCO_DESEMPATE!=="undefined"?BARCO_DESEMPATE:.2) /* 06/12 (manchas vermelho/branco dos passos 20 e 21): com escalaGap 0 as camadas ficavam no MESMO lugar e a placa de vídeo escolhia ao acaso qual cor aparecia; agora cada camada fica afastada pela altura local dela */,regioes:MALHA.tri.map(function(t){var uv=t.map(function(i){return MALHA.uv[i];});return {poli:uv,de:uv,sub:true,para:t.map(function(i){return P[i];})};})};}
function poseBarco(u){if(MALHA)return poseBarcoMalha(u);return poseBarcoV3(u);}
// passo 21 (11/11): abrir o casco por baixo — começa exatamente no barco achatado do fim do passo 20
function poseBarcoAbre(u){var Q=MALHA.quadros2,x=sstep(u)*(Q.length-1),k=Math.min(Q.length-2,Math.floor(x)),w=x-k,A=Q[k],B=Q[k+1];
    var P=A.map(function(p,i){return [p[0]+(B[i][0]-p[0])*w,p[1]+(B[i][1]-p[1])*w,p[2]+(B[i][2]-p[2])*w];});
    return {em:"uv",meio:0,escalaGap:1,alturaLocal:true,desempate:(typeof BARCO_DESEMPATE!=="undefined"?BARCO_DESEMPATE:.2) /* 06/12 (manchas vermelho/branco dos passos 20 e 21): com escalaGap 0 as camadas ficavam no MESMO lugar e a placa de vídeo escolhia ao acaso qual cor aparecia; agora cada camada fica afastada pela altura local dela */,regioes:MALHA.tri.map(function(t){var uv=t.map(function(i){return MALHA.uv[i];});return {poli:uv,de:uv,sub:true,para:t.map(function(i){return P[i];})};})};}
// 07/12 (pedido do doug, receita INTERNAL_POCKET_EXPANSION do GPT): o passo 21 continua do mesmo jeito até o barco aberto e, na segunda parte,
// abre o miolo (21A localizar e soltar camadas presas, 21B dedos, 21C estufar, 21D vincar, 21E soltar) na malha 4× maior de js/barco_miolo.js.
// "Abertura do miolo" (0–100 %, 100 % = limite que o papel aguenta sem esticar nem atravessar): window.BARCO_ABERTURA (0–1).
var BMIOLO=(typeof BARCO_MIOLO!=="undefined"&&BARCO_MIOLO)||(typeof require!=="undefined"?(function(){try{return require("./barco_miolo.js");}catch(e){return null;}})():null);
// 07/12: afastamento CONTÍNUO entre camadas na malha 4x: cada ponto anda pela média das normais dos triângulos em volta, na medida da camada (c) dele.
// O afastamento do motor (por região) abria rachaduras entre os triângulos pequenos (o lado branco aparecia pelas frestas e a malha do tecido esticava).
function mioloAfastar(P){if(typeof window!=="undefined"&&window.BARCO_V04_USAR_CANDIDATO===true)return P;var BM=BMIOLO;if(!BM||!BM.cam)return P;if(typeof window!=="undefined"&&window.BARCO_ISOMETRIA_EXPERIMENTAL===true&&window.origamiV02){var K=window.origamiV02,E=BM._v02rest||(BM._v02rest=K.paperConstraints(BM.uv,BM.tri));P=K.relaxPaper(P,E,32);}var k=(typeof BARCO_AFASTAR!=="undefined"?BARCO_AFASTAR:.2)*.004,acc=P.map(function(){return [0,0,0,0];});
    BM.tri.forEach(function(t,i){var a=P[t[0]],b=P[t[1]],c=P[t[2]],e1=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],e2=[c[0]-a[0],c[1]-a[1],c[2]-a[2]],n=[e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]],L=Math.hypot(n[0],n[1],n[2])||1,
        ua=BM.uv[t[0]],ub=BM.uv[t[1]],uc=BM.uv[t[2]],o=((ub[0]-ua[0])*(uc[1]-ua[1])-(uc[0]-ua[0])*(ub[1]-ua[1]))>0?1:-1,cm=BM.cam[i],sc=o*(cm[1]?-1:1)*cm[0]*k/L;
        t.forEach(function(v){acc[v][0]+=n[0]*sc;acc[v][1]+=n[1]*sc;acc[v][2]+=n[2]*sc;acc[v][3]++;});});
    return P.map(function(p,i){var A=acc[i];return A[3]?[p[0]+A[0]/A[3],p[1]+A[1]/A[3],p[2]+A[2]/A[3]]:p;});}
function mioloFino(P){var BM=BMIOLO,F=P.slice();BM.pais.forEach(function(pq,k){var a=F[pq[0]],b=F[pq[1]];F[BM.n0+k]=[(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2];});return F;}
function mioloCandidato(){return typeof window!=="undefined"&&window.BARCO_V04_USAR_CANDIDATO===true&&window.BARCO_V04_CANDIDATO;}
function mioloQuadro(QQ,x){var cand=mioloCandidato(),extra=typeof window!=="undefined"&&window.BARCO_V06_INTERMEDIARIOS,mid=null;if(cand&&BMIOLO){for(var chave4 of ["q20","q21","quadros"]){if(QQ===BMIOLO[chave4]){QQ=cand[chave4];mid=extra&&extra.midpoints[chave4];break;}}}var k=Math.min(QQ.length-2,Math.max(0,Math.floor(x))),w=Math.max(0,Math.min(1,x-k)),A=QQ[k],B=QQ[k+1];if(mid&&mid[k]){if(w<=.5){B=mid[k];w*=2;}else{A=mid[k];w=2*w-1;}}return A.map(function(p,i){return [p[0]+(B[i][0]-p[0])*w,p[1]+(B[i][1]-p[1])*w,p[2]+(B[i][2]-p[2])*w];});}
function mioloNivel(L){var BM=BMIOLO,ks=[0,25,50,75,100],v=Math.max(0,Math.min(100,L*100)),i=Math.min(3,Math.floor(v/25)),w=(v-ks[i])/25,cand=mioloCandidato(),extra=typeof window!=="undefined"&&window.BARCO_V06_INTERMEDIARIOS;function nq(k){if(cand&&extra&&extra.levels[String(k)])return extra.levels[String(k)];return k===100?(cand?cand.quadros:BM.quadros).slice(-1)[0]:BM.niveis[String(k)];}return mioloQuadro([nq(ks[i]),nq(ks[i+1])],w);}
function poseBarcoMiolo(u){var BM=BMIOLO,corte=.4,P;
    if(u<corte){if(BM.q21)P=mioloQuadro(BM.q21,sstep(u/corte)*(BM.q21.length-1));else{var Q=MALHA.quadros2;P=mioloFino(mioloQuadro(Q,sstep(u/corte)*(Q.length-1)));}}
    else{var t=(u-corte)/(1-corte),F=BM.quadros;P=mioloQuadro(F,t*(F.length-1));var L=(typeof window!=="undefined"&&window.BARCO_ABERTURA!=null)?+window.BARCO_ABERTURA:1;
        L=Number.isFinite(L)?Math.max(0,Math.min(1,L)):1;if(L<1){var FL=mioloNivel(L),C=mioloCandidato(),FF=C?C.quadros:F,Ff=FF[FF.length-1],s=sstep(Math.min(1,t/.85));P=P.map(function(p,i){return [p[0]+(FL[i][0]-Ff[i][0])*s,p[1]+(FL[i][1]-Ff[i][1])*s,p[2]+(FL[i][2]-Ff[i][2])*s];});}}
    var eg=u<corte?1:1-(1-(typeof window!=="undefined"&&window.BARCO_EG!=null?window.BARCO_EG:1))*sstep((u-corte)/(1-corte)/.12); /* 07/12: afastamento de desenho entre camadas mantido (1); com menos, o lado branco de dentro aparecia por fora (teste com 0,15/0,35/0,6) */
    P=mioloAfastar(P);
    return {em:"uv",meio:0,escalaGap:0,alturaLocal:false,miolo:true,desempate:0,regioes:BM.tri.map(function(t){var uv=t.map(function(i){return BM.uv[i];});return {poli:uv,de:uv,sub:true,para:t.map(function(i){return P[i];})};})};}
function poseBarcoV3(u){var reg=[],B0=.5-r2,cyF=.3,ua=sstep(u/.3),ub=sstep((u-.3)/.7),fi=ua*Math.PI/2,ty=(cyF-B0)*ua,K=BARCO,M=[cx,.5-r2/2];
    // fase 1: o losango levanta inteiro (giro rígido); fase 2: puxando, cada ponto vai para o lugar dele no barco
    function emPe(p){var dx=p[0]-cx,dz=p[1]-B0;return [cx+dx,B0+ty+dz*Math.cos(fi),dz*Math.sin(fi)];}
    function alvo(nome,s){var y=function(v){return cyF+s*v;};switch(nome){
        case "proa":return [cx-K.proaX,y(K.yPonta),K.proaZ];case "popa":return [cx+K.proaX,y(K.yPonta),K.proaZ];
        case "fundoE":return [cx-K.fundoX,y(K.yFundo),0];case "fundoD":return [cx+K.fundoX,y(K.yFundo),0];
        case "bordaE":return [cx-K.bordaX,y(K.yBorda),K.bordaZ];case "bordaD":return [cx+K.bordaX,y(K.yBorda),K.bordaZ];
        case "fundoC":return [cx,y(K.yFundo),0];
        case "vela":return [cx,y(.004),K.velaZ];case "velaE":return [cx-K.bordaX,y(.008),K.bordaZ];case "velaD":return [cx+K.bordaX,y(.008),K.bordaZ];
        case "meio":return [cx,y(.006),K.meioZ];case "meioB":return [cx,y(K.yBorda*.9),K.bordaZ];case "quilha":return [cx,y(.006),.004];}}
    function peca(tri,nomes,s,filtro){var r={de:tri,para:tri.map(function(p,k){var a=emPe(p),b=alvo(nomes[k],s);return [a[0]+(b[0]-a[0])*ub,a[1]+(b[1]-a[1])*ub,a[2]+(b[2]-a[2])*ub];})};for(var q in filtro)r[q]=filtro[q];reg.push(r);}
    [[{cmin:5},-1],[{cmax:-6},1]].forEach(function(L){var f=L[0],s=L[1];
        peca([T2,L2,M],["proa","fundoE","bordaE"],s,f);peca([M,L2,B2],["bordaE","fundoE","fundoC"],s,f);
        peca([T2,R2,M],["popa","fundoD","bordaD"],s,f);peca([M,R2,B2],["bordaD","fundoD","fundoC"],s,f);});
    // miolo: a parte de cima vira a vela (do pé, na borda, até a ponta no meio); a parte de baixo cobre o "V" do casco embaixo da vela
    // (no print do Douglas esse V ficava vazio e aparecia o miolo azul atrás). Camadas do miolo da frente vão para a parede da frente.
    [[{cmin:0,cmax:4.9},-1],[{cmin:-5.9,cmax:-.001},1]].forEach(function(L){var f=L[0],s=L[1];
        peca([T2,L2,M],["vela","bordaE","meioB"],s,f);peca([M,L2,B2],["meioB","bordaE","fundoC"],s,f);
        peca([T2,R2,M],["vela","bordaD","meioB"],s,f);peca([M,R2,B2],["meioB","bordaD","fundoC"],s,f);});
    return {regioes:reg,meio:0,escalaGap:.25};}
// Barquinho refeito pelo diagrama verde que o Douglas mandou (10/11, "Dobragens – barco de papel"): mesmos passos, na mesma ordem,
// com o passo de marcar a linha do meio e os "fica assim" que o diagrama mostra. O campo "de" aponta o passo que criou a faixa.
var BV=[];function bv(x){BV.push(x);return BV.length;}
bv({t:"Use uma folha retangular (A4 em pé). Dobre ao meio, de cima para baixo.",p:[0,.5],q:[A,.5],mover:[A/2,.9]});
bv({t:"Dobre ao meio no outro sentido e desdobre: só para marcar a linha do meio.",p:[A/2,0],q:[A/2,.5],mover:[A*.1,.25],vinco:true});
bv({t:"Faça um triângulo: leve o canto de cima à esquerda até a linha do meio.",leva:[[0,.5],[A/2,s]]});
bv({t:"Faça o outro triângulo: leve o canto de cima à direita até a linha do meio.",leva:[[A,.5],[A/2,s]]});
var F1=bv({t:"Dobre a faixa de baixo para cima do triângulo, só a camada da frente.",p:[0,s],q:[A,s],mover:[A/2,s/2],acima:.5});
bv({t:"Fica assim: um triângulo com a faixa dobrada na frente."});
bv({t:"Nas bordas, dobre para trás o triângulo que sobra da faixa, à esquerda.",p:[0,s],q:[A/2,.5],mover:[.02,2*s-.02],tipo:"montanha",de:F1});
bv({t:"E o da direita: um em cada lado.",p:[A,s],q:[A/2,.5],mover:[A-.02,2*s-.02],tipo:"montanha",de:F1});
bv({t:"Vire o modelo.",virar:true});
var F2=bv({t:"Faça o mesmo deste lado: dobre a outra faixa para cima.",p:[0,s],q:[A,s],mover:[A/2,s/2],acima:-.5});
bv({t:"Dobre para trás o triângulo da borda à esquerda.",p:[0,s],q:[A/2,.5],mover:[.02,2*s-.02],tipo:"montanha",de:F2});
bv({t:"E o da direita.",p:[A,s],q:[A/2,.5],mover:[A-.02,2*s-.02],tipo:"montanha",de:F2});
bv({t:"Fica assim, como um chapéu."});
bv(abrirChapeu("Abra o chapéu por baixo e volte a dobrar unindo as duas pontas da aba: achate.",T,[cx,s],[0,s],[A,s],T,B,L,R,-.5));
bv({t:"Fica assim: um quadrado (losango)."});
bv({t:"Volte a dobrar para cima a ponta de baixo, só a camada da frente.",leva:[[cx,0],[cx,.5]],acima:0});
bv({t:"Vire o modelo.",virar:true});
bv({t:"Faça o mesmo: dobre a outra ponta de baixo para cima. Formou um triângulo.",leva:[[cx,0],[cx,.5]],acima:0});
bv(abrirChapeu("Junte estas duas partes: abra o triângulo por baixo, una as pontas e achate de novo. Fica um losango menor.",T,M2,L,R,T2,B2,L2,R2,0));
bv({t:"Segure as duas abas de cima e puxe devagar, uma para cada lado, como mostram as setas. Primeiro o losango abre como uma boca, com as duas pontas ainda juntas no bico; depois as pontas se afastam e viram a proa e a popa. Pare quando o barco estiver aberto como na figura: não aperte até achatar.",rigido:true,pose3d:poseBarco});
if(MALHA&&MALHA.quadros2)bv({t:"Agora abra o miolo: a vela é oca por dentro. Primeiro o barco abre por baixo; depois (21A) ache o miolo e solte as camadas presas, (21B) enfie os dedos por baixo, (21C) afaste as duas paredes de dentro até o barco estufar, (21D) aperte os vincos e (21E) tire os dedos. O fundo fica aberto e a vela fica em pé bem no centro. Use \"Abertura do miolo\" para abrir mais ou menos.",rigido:true,pose3d:(BMIOLO?poseBarcoMiolo:poseBarcoAbre)});
var barquinho={nome:"Barquinho de papel",w:A,h:1,corParaBaixo:true,passos:BV};
var chapeu={nome:"Chapéu de jornal",w:A,h:1,corParaBaixo:true,passos:CHAPEU};
// sanfona: pregas alternadas e abertura rígida em zigue-zague
var NP=8,W=1/NP,HS=.6;
function poseSanfona(u){var al=u*50*Math.PI/180,reg=[{poli:[[7*W,0],[1,0],[1,HS],[7*W,HS]],de:[[7*W,0],[1,0],[7*W,HS]],para:[[7*W,0,0],[1,0,0],[7*W,HS,0]]}],Q=[7*W,0,0];
    for(var k=6;k>=0;k--){var th=(7-k)%2?al:Math.PI-al,N=[Q[0]+W*Math.cos(th),0,Q[2]+W*Math.sin(th)];
        reg.push({poli:[[k*W,0],[(k+1)*W,0],[(k+1)*W,HS],[k*W,HS]],de:[[(k+1)*W,0],[k*W,0],[(k+1)*W,HS]],para:[Q,N,[Q[0],HS,Q[2]]]});Q=N;}
    return {em:"uv",regioes:reg};}
var sanfona={nome:"Sanfona (base do leque)",w:1,h:HS,passos:[]};
for(var i=1;i<NP;i++)sanfona.passos.push({t:(i===1?"Dobre a primeira faixa da esquerda para cima.":i%2?"Dobre a pilha para cima (vale) na próxima linha.":"Dobre a pilha para trás (montanha) na próxima linha."),p:[i*W,0],q:[i*W,HS],mover:[i*W-.01,HS/2],tipo:i%2?"vale":"montanha"});
sanfona.passos.push({t:"Segure a última faixa e solte as outras: as pregas abrem em zigue-zague. Prenda uma ponta para virar leque.",pose3d:poseSanfona});
var bomba={nome:"Base bomba d'água",w:1,h:1,passos:VINCOS_BOMBA.concat([BOMBA])};
var prelim={nome:"Base preliminar (quadrada)",w:1,h:1,passos:[
 {t:"Dobre na diagonal para trás (montanha) e desdobre.",leva:[[1,1],[0,0]],tipo:"montanha",vinco:true},{t:"Dobre na outra diagonal para trás e desdobre.",leva:[[0,1],[1,0]],tipo:"montanha",vinco:true},
 {t:"Dobre ao meio e desdobre.",p:[0,.5],q:[1,.5],mover:[.5,.9],vinco:true},{t:"Dobre ao meio no outro sentido e desdobre.",p:[.5,0],q:[.5,1],mover:[.9,.5],vinco:true},PRELIM]};
var pipa={nome:"Base pipa",w:1,h:1,passos:[
 {t:"Dobre na diagonal e desdobre.",leva:[[1,0],[0,1]],vinco:true},
 {t:"Leve a borda da esquerda até o vinco do meio.",p:[0,0],q:[Math.SQRT2-1,1],mover:[0,1]},
 {t:"Leve a borda de baixo até o vinco do meio: é a base pipa.",p:[0,0],q:[1,Math.SQRT2-1],mover:[1,0]}]};
var veleiro={nome:"Veleiro simples",w:1,h:1,passos:[
 {t:"Dobre na diagonal, formando um triângulo: é a vela.",leva:[[1,1],[0,0]]},
 {t:"Dobre a parte de baixo para cima, numa faixa: é o casco do barco.",p:[0,.22],q:[.78,.22],mover:[.4,.05]},
 {t:"Dobre para trás a pontinha do casco à direita.",leva:[[.78,.22],[.6,.22]],tipo:"montanha"}]};
// Sonobe listrado: do arquivo "8 Sonobe Variations" (sample.pdf, no disco D do Douglas), passos 1 a 6 do livro, com as mesmas dobras.
// O papel fica com a cor para cima; as faixas dobradas duas vezes nas bordas viram as listras do módulo.
var T3=1/3,S6=1/6,D12=1/12;
var sonobe_listrado={nome:"Sonobe listrado",w:1,h:1,passos:[
 {t:"Dobre na linha de um terço de cima e desdobre.",p:[0,2*T3],q:[1,2*T3],mover:[.5,.95],vinco:true},
 {t:"Dobre na linha de um terço de baixo e desdobre: a folha fica marcada em três partes.",p:[0,T3],q:[1,T3],mover:[.5,.05],vinco:true},
 {t:"Leve a borda de cima até o primeiro vinco, marque e desdobre.",p:[0,5*S6],q:[1,5*S6],mover:[.5,.97],vinco:true},
 {t:"Leve a borda de baixo até o outro vinco, marque e desdobre.",p:[0,S6],q:[1,S6],mover:[.5,.03],vinco:true},
 {t:"Dobre a borda de cima até o vinco mais perto.",p:[0,1-D12],q:[1,1-D12],mover:[.5,.995]},
 {t:"Dobre de novo, no vinco: a faixa de cima fica com duas voltas.",p:[0,5*S6],q:[1,5*S6],mover:[.5,.9]},
 {t:"Dobre a borda de baixo até o vinco mais perto.",p:[0,D12],q:[1,D12],mover:[.5,.005]},
 {t:"Dobre de novo, no vinco: a faixa de baixo também fica com duas voltas.",p:[0,S6],q:[1,S6],mover:[.5,.1]},
 {t:"Vire o papel.",virar:true},
 {t:"Dobre o canto de cima à direita num triângulo pequeno.",leva:[[1,5*S6],[5*S6,2*T3]]},
 {t:"Dobre o canto de baixo à esquerda num triângulo pequeno.",leva:[[0,S6],[S6,T3]]},
 {t:"Dobre a parte de cima para baixo, no vinco de um terço.",p:[0,2*T3],q:[1,2*T3],mover:[.5,.8]},
 {t:"Dobre a parte de baixo para cima, no outro vinco: virou uma faixa.",p:[0,T3],q:[1,T3],mover:[.5,.2]},
 {t:"Dobre a ponta da esquerda na diagonal.",leva:[[0,2*T3],[T3,T3]]},
 {t:"Dobre a ponta da direita na diagonal: o módulo listrado está pronto (um paralelogramo com bolsos).",leva:[[1,T3],[2*T3,2*T3]]}]};
// Tigela de pregas (do livro Playing with Pop-Ups, de Helen Hiebert, que o Douglas fotografou): a folha é pregueada em 8 faixas,
// a pilha é dobrada ao meio e os dois cantos da dobra do meio são dobrados em 45° atravessando todas as camadas. Aberta em roda,
// a dobra do meio vira o fundo (os cantinhos dobrados fecham o centro), cada prega fica em pé com parede dupla (metade de fora e
// metade de dentro) e as bordas livres viram a boca em zigue-zague. A forma final é uma pose rígida aproximada (o papel de
// verdade se curva um pouco); os passos planos são dobras simples conferidas pelo motor.
var HT=.75,CT=.05,NT=8,WT=1/NT,HM=HT/2;
// 10/11 (conferência da animação): a forma começava com as pregas já abertas numa fileira, e o papel "pulava" da pilha para a fileira.
// Agora até u = 0,35 a sanfona abre de verdade: a faixa 7 fica no lugar e cada faixa à esquerda gira na sua dobra (a pilha vira uma
// escadinha e depois uma fileira deitada); depois a fileira levanta e fecha em roda como antes.
function poseTigelaV05(u0){var ua=Math.min(1,u0/.35),a=ua*ua*(3-2*ua),ub=Math.max(0,(u0-.35)/.65),u=ub*ub*(3-2*ub),Hq=[];
    (function(){var Q=[1,HM,0];Hq[NT]=Q.slice();for(var k=NT-1;k>=0;k--){var fi=(NT-1-k)%2?Math.PI*(1-a):0,d=[Math.cos(fi),0,-Math.sin(fi)];Q=[Q[0]-WT*d[0],Q[1],Q[2]-WT*d[2]];Hq[k]=Q.slice();}})();
    var reg=[],ra=.10,rb=ra*Math.cos(2*Math.PI/NT)+Math.sqrt(WT*WT-ra*ra*Math.pow(Math.sin(2*Math.PI/NT),2))/* corda exata */,an=function(k){return 2*Math.PI*k/NT;},B=function(k){var r=k%2?rb:ra;return [r*Math.cos(an(k)),r*Math.sin(an(k)),0];},
    sub=function(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];},add=function(a,b){return [a[0]+b[0],a[1]+b[1],a[2]+b[2]];},mul=function(a,k){return [a[0]*k,a[1]*k,a[2]*k];},
    dot=function(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];},nrm=function(a){var l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];},mix=function(a,b,t){return add(mul(a,1-t),mul(b,t));};
    for(var k=0;k<NT;k++){var x0=k*WT,x1=(k+1)*WT,P0=B(k),P1=B(k+1),e=nrm(sub(P1,P0)),mid=mul(add(P0,P1),.5),outw=nrm([mid[0],mid[1],0]),hor=nrm(sub(outw,mul(e,dot(outw,e))));
        // u=0: a pilha aberta deitada no chão em linha; u=1: em pé, em roda
        var OFF=[.5,HM/2,0],Q0,Q1,E,Uf,Ud,inw=mul(hor,-1);
        if(u0<=.35){Q0=Hq[k];Q1=Hq[k+1];E=nrm(sub(Q1,Q0));Uf=Ud=[0,-1,0];}
        else{ // V05: chain of fixed material lengths.
            function dir(j){var th=0;for(var i=0;i<=j;i++){var d=sub(B(i+1),B(i)),a=Math.atan2(d[1],d[0]);if(i){while(a-th>Math.PI)a-=2*Math.PI;while(a-th< -Math.PI)a+=2*Math.PI;}th=a;}return [Math.cos(th*u),Math.sin(th*u),0];}
            Q0=mix(Hq[0],add(B(0),OFF),u);for(var j=0;j<k;j++)Q0=add(Q0,mul(dir(j),WT));E=dir(k);Q1=add(Q0,mul(E,WT));
            var side=[E[1],-E[0],0],tilt=u*Math.PI/2;Uf=add(mul(side,Math.cos(tilt)),[0,0,Math.sin(tilt)]);Ud=add(mul(side,Math.cos(tilt-.025*Math.sin(Math.PI*u/2))),[0,0,Math.sin(tilt-.025*Math.sin(Math.PI*u/2))]);
        } // paredes quase verticais: faixas vizinhas dividem a mesma aresta (prega), por isso a abertura para fora é pequena
        // metade de fora (da dobra do meio até a borda livre de baixo) e metade de dentro (até a borda livre de cima), sem os cantinhos
        reg.push({poli:[[x0,0],[x1,0],[x1,HM-CT],[x1-CT,HM],[x0+CT,HM],[x0,HM-CT]],de:[[x0,HM],[x1,HM],[x0,0]],para:[Q0,Q1,add(Q0,mul(Uf,HM))]});
        reg.push({poli:[[x0,HT],[x0,HM+CT],[x0+CT,HM],[x1-CT,HM],[x1,HM+CT],[x1,HT]],de:[[x0,HM],[x1,HM],[x0,HT]],para:[Q0,Q1,add(Q0,mul(Ud,HM))]});
        // os 4 cantinhos da dobra do meio (2 de cada lado, um em cada metade): dobram para dentro e fecham o fundo
        [[[x0,HM-CT],[x0+CT,HM],[x0,HM],Uf],[[x0,HM+CT],[x0+CT,HM],[x0,HM],Ud],[[x1,HM-CT],[x1-CT,HM],[x1,HM],Uf],[[x1,HM+CT],[x1-CT,HM],[x1,HM],Ud]].forEach(function(c){
            var U=c[3],no=function(q){return add(add(Q0,mul(E,q[0]-x0)),mul(U,Math.abs(q[1]-HM)));} /* as duas metades sobem a partir da dobra do meio */,A=no(c[0]),Bq=no(c[1]),T0=no(c[2]),h=nrm(sub(Bq,A)),M=mul(add(A,Bq),.5);
            var v0=sub(T0,M),v=nrm(v0),side=[h[1]*v[2]-h[2]*v[1],h[2]*v[0]-h[0]*v[2],h[0]*v[1]-h[1]*v[0]],target=nrm(sub(inw,mul(h,dot(inw,h)))),ang=Math.atan2(dot(side,target),dot(v,target)),T=add(M,mul(add(mul(v,Math.cos(ang*u)),mul(side,Math.sin(ang*u))),Math.hypot(...v0)));
            reg.push({poli:[c[0],c[1],c[2]],de:[c[0],c[1],c[2]],para:[A,Bq,T]});});}
    return {em:"uv",regioes:reg,meio:0,escalaGap:1-.9*a,zMundo:1-u};}
function poseTigelaLegado(u0){var ua=Math.min(1,u0/.35),a=ua*ua*(3-2*ua),ub=Math.max(0,(u0-.35)/.65),u=ub*ub*(3-2*ub),Hq=[];
    (function(){var Q=[1,HM,0];Hq[NT]=Q.slice();for(var k=NT-1;k>=0;k--){var fi=(NT-1-k)%2?Math.PI*(1-a):0,d=[Math.cos(fi),0,-Math.sin(fi)];Q=[Q[0]-WT*d[0],Q[1],Q[2]-WT*d[2]];Hq[k]=Q.slice();}})();
    var reg=[],ra=.10,rb=.174/* corda entre os dois raios = largura da faixa (sem esticar o papel) */,an=function(k){return 2*Math.PI*k/NT;},B=function(k){var r=k%2?rb:ra;return [r*Math.cos(an(k)),r*Math.sin(an(k)),0];},
    sub=function(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];},add=function(a,b){return [a[0]+b[0],a[1]+b[1],a[2]+b[2]];},mul=function(a,k){return [a[0]*k,a[1]*k,a[2]*k];},
    dot=function(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];},nrm=function(a){var l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];},mix=function(a,b,t){return add(mul(a,1-t),mul(b,t));};
    for(var k=0;k<NT;k++){var x0=k*WT,x1=(k+1)*WT,P0=B(k),P1=B(k+1),e=nrm(sub(P1,P0)),mid=mul(add(P0,P1),.5),outw=nrm([mid[0],mid[1],0]),hor=nrm(sub(outw,mul(e,dot(outw,e))));
        // u=0: a pilha aberta deitada no chão em linha; u=1: em pé, em roda
        var OFF=[.5,HM/2,0],Q0=mix(Hq[k],add(P0,OFF),u),Q1=mix(Hq[k+1],add(P1,OFF),u),E=nrm(sub(Q1,Q0)),vert=[0,0,1],deit=[0,-1,0];
        var Uf=nrm(mix(deit,nrm(add(vert,mul(hor,.10))),u)),Ud=nrm(mix(deit,nrm(add(vert,mul(hor,.07))),u)),inw=mul(hor,-1); // paredes quase verticais: faixas vizinhas dividem a mesma aresta (prega), por isso a abertura para fora é pequena
        // metade de fora (da dobra do meio até a borda livre de baixo) e metade de dentro (até a borda livre de cima), sem os cantinhos
        reg.push({poli:[[x0,0],[x1,0],[x1,HM-CT],[x1-CT,HM],[x0+CT,HM],[x0,HM-CT]],de:[[x0,HM],[x1,HM],[x0,0]],para:[Q0,Q1,add(Q0,mul(Uf,HM))]});
        reg.push({poli:[[x0,HT],[x0,HM+CT],[x0+CT,HM],[x1-CT,HM],[x1,HM+CT],[x1,HT]],de:[[x0,HM],[x1,HM],[x0,HT]],para:[Q0,Q1,add(Q0,mul(Ud,HM))]});
        // os 4 cantinhos da dobra do meio (2 de cada lado, um em cada metade): dobram para dentro e fecham o fundo
        [[[x0,HM-CT],[x0+CT,HM],[x0,HM],Uf],[[x0,HM+CT],[x0+CT,HM],[x0,HM],Ud],[[x1,HM-CT],[x1-CT,HM],[x1,HM],Uf],[[x1,HM+CT],[x1-CT,HM],[x1,HM],Ud]].forEach(function(c){
            var U=c[3],no=function(q){return add(add(Q0,mul(E,q[0]-x0)),mul(U,Math.abs(q[1]-HM)));} /* as duas metades sobem a partir da dobra do meio */,A=no(c[0]),Bq=no(c[1]),T0=no(c[2]),h=nrm(sub(Bq,A)),M=mul(add(A,Bq),.5);
            var d=nrm(sub(inw,mul(h,dot(inw,h)))),T=mix(T0,add(M,mul(d,CT/Math.SQRT2)),u);
            reg.push({poli:[c[0],c[1],c[2]],de:[c[0],c[1],c[2]],para:[A,Bq,T]});});}
    return {em:"uv",regioes:reg,meio:0,escalaGap:1-.9*a,zMundo:1-u};}

// V06: thin-sheet candidate. All adjacent strips share one transverse direction;
// corner tips are reflected across the plane of their three shared anchors.
function poseTigelaV06(u){
    var add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,t)=>a.map(x=>x*t),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),unit=a=>mul(a,1/(norm(a)||1)),smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);};
    var Q=[],E=[],V,reg=[],a=smooth(u/.35),b=smooth((u-.35)/.20),c=smooth((u-.55)/.45),ra=.10,rb=ra*Math.cos(2*Math.PI/NT)+Math.sqrt(WT*WT-ra*ra*Math.pow(Math.sin(2*Math.PI/NT),2)),B=k=>{var r=k%2?rb:ra,t=k*2*Math.PI/NT;return [r*Math.cos(t),r*Math.sin(t),0];};
    if(u<=.35){Q[NT]=[1,HM,0];V=[0,-1,0];for(var k=NT-1;k>=0;k--){var f=(NT-1-k)%2?Math.PI*(1-a):0;E[k]=[Math.cos(f),0,-Math.sin(f)];Q[k]=sub(Q[k+1],mul(E[k],WT));}}
    else{V=[0,-Math.cos(b*Math.PI/2),Math.sin(b*Math.PI/2)];Q[0]=add(mul([0,HM,0],1-c),mul(add(B(0),[.5,HM/2,0]),c));var th=0;for(var k=0;k<NT;k++){var d=sub(B(k+1),B(k)),t=Math.atan2(d[1],d[0]);if(k){while(t-th>Math.PI)t-=2*Math.PI;while(t-th< -Math.PI)t+=2*Math.PI;}th=t;E[k]=[Math.cos(t*c),Math.sin(t*c),0];Q[k+1]=add(Q[k],mul(E[k],WT));}}
    var tips=Q.map((q,k)=>{if(k===0||k===NT||c===0)return q;var A=add(q,mul(V,CT)),L=sub(q,mul(E[k-1],CT)),R=add(q,mul(E[k],CT)),n=cross(sub(L,A),sub(R,A));if(norm(n)<1e-12)return q;n=unit(n);return sub(q,mul(n,2*dot(sub(q,A),n)));});
    for(var k=0;k<NT;k++){var x0=k*WT,x1=(k+1)*WT,q0=Q[k],q1=Q[k+1],top=add(q0,mul(V,HM));
        reg.push({poli:[[x0,0],[x1,0],[x1,HM-CT],[x1-CT,HM],[x0+CT,HM],[x0,HM-CT]],de:[[x0,HM],[x1,HM],[x0,0]],para:[q0,q1,top]});
        reg.push({poli:[[x0,HT],[x0,HM+CT],[x0+CT,HM],[x1-CT,HM],[x1,HM+CT],[x1,HT]],de:[[x0,HM],[x1,HM],[x0,HT]],para:[q0,q1,top]});
        for(var j of [0,1])for(var s of [-1,1]){var x=j?x1:x0,q=j?q1:q0,tip=tips[k+j],A=add(q,mul(V,CT)),C=add(q,mul(E[k],j?-CT:CT)),p=[[x,HM+s*CT],[x+(j?-CT:CT),HM],[x,HM]];reg.push({poli:p,de:p,para:[A,C,tip]});}
    }return {em:'uv',regioes:reg,meio:0,escalaGap:0};
}

function poseTigela(u){if(typeof window!=="undefined"&&window.TIGELA_V06_EXPERIMENTAL===true)return poseTigelaV06(u);return (typeof window!=="undefined"&&window.TIGELA_V05_EXPERIMENTAL===true?poseTigelaV05:poseTigelaLegado)(u);}
var tigela={nome:"Tigela de pregas",w:1,h:HT,passos:[]};
for(var it=1;it<NT;it++)tigela.passos.push({t:(it===1?"Dobre a primeira faixa da esquerda para cima.":it%2?"Dobre a pilha para cima (vale) na próxima linha.":"Dobre a pilha para trás (montanha) na próxima linha."),p:[it*WT,0],q:[it*WT,HT],mover:[it*WT-.01,HT/2],tipo:it%2?"vale":"montanha"});
tigela.passos.push({t:"Dobre a pilha de pregas ao meio, de cima para baixo.",p:[0,HM],q:[1,HM],mover:[.5,HT*.9]});
tigela.passos.push({t:"Dobre o canto esquerdo da dobra do meio em 45°, atravessando todas as camadas.",leva:[[7*WT,HM],[7*WT+CT,HM-CT]]});
tigela.passos.push({t:"Dobre o canto direito da dobra do meio em 45°, também atravessando todas as camadas.",leva:[[1,HM],[1-CT,HM-CT]]});
tigela.passos.push({t:"Abra as pregas em roda com a dobra do meio para baixo: os cantinhos fecham o fundo e as bordas livres viram a boca. (Forma 3D aproximada: o papel de verdade se curva.)",pose3d:poseTigela});
// Caixa de torção (padrão Kresling, a caixa da foto do Douglas: gira o tampo e ela sobe um nível). Tira de 4 paredes quadradas com
// uma diagonal em cada parede. Medido: com arestas rígidas só existem DOIS estados exatos, a caixa em pé (giro 0°, altura 1) e a
// caixa achatada (giro 90°, altura 0); no meio do caminho o papel se curva um pouco (é o "estalo" da caixa de torção). A animação
// interpola o giro e minimiza o maior erro relativo das duas condições; o erro máximo das arestas fica registrado no relatório.
var NTW=4,RTW=Math.SQRT1_2;
// V07: minimiza o maior erro relativo das duas familias de arestas (lateral e diagonal).
// Nao transforma o mecanismo de torcao em origami rigido: os estados intermediarios continuam aproximados.
function alturaTorcao(phi){var a=1-Math.cos(phi),b=1+Math.sin(phi),lo=0,hi=1;
    for(var k=0;k<48;k++){var m=(lo+hi)/2,e=Math.sqrt(a+m)-1,d=Math.sqrt((b+m)/2)-1;if(e+d>0)hi=m;else lo=m;}
    return Math.sqrt((lo+hi)/2);}
function poseTorcao(u){var phi=(1-u)*Math.PI/2,h=alturaTorcao(phi),reg=[];
    var B=function(i){var t=Math.PI/4+i*Math.PI/2;return [.5+RTW*Math.cos(t),.5+RTW*Math.sin(t),0];},T=function(i){var t=Math.PI/4+i*Math.PI/2+phi;return [.5+RTW*Math.cos(t),.5+RTW*Math.sin(t),h];};
    for(var i=0;i<NTW;i++){var j=(i+1)%NTW;
        reg.push({poli:[[i,0],[i+1,0],[i+1,1]],de:[[i,0],[i+1,0],[i+1,1]],para:[B(i),B(j),T(j)]});
        reg.push({poli:[[i,0],[i+1,1],[i,1]],de:[[i,0],[i+1,1],[i,1]],para:[B(i),T(j),T(i)]});}
    // aba de cola (10/11): a faixa a mais fica colada por dentro da primeira parede
    // A aba colada herda os DOIS paineis da primeira parede, com a mesma diagonal.
    // O recorte em UV de posar limita a regiao real a 0,25 de largura; sem deslocar a aba material.
    reg.slice(0,2).forEach(function(g){var de=g.de.map(function(q){return [q[0]+4,q[1]];});reg.push({poli:de,de:de,para:g.para});});
    return {em:"uv",regioes:reg,escalaGap:.5};}
var caixa_torcao={nome:"Caixa de torção (gira e sobe)",w:4.25,h:1,cmUnidade:4,passos:[
 {t:"Use uma tira de 4 quadrados mais uma aba estreita (um quarto de quadrado) para a cola: sem essa faixa a mais não há onde colar. Marque a linha da aba (vale).",linhas:[[[4,0],[4,1]]],tipo:"vale"},
 {t:"Marque a diagonal da primeira parede: dobre do canto de baixo à esquerda ao canto de cima à direita e desdobre.",leva:[[0,0],[1,1]],vinco:true,tipo:"montanha"},
 {t:"Marque a diagonal da segunda parede, no mesmo sentido.",leva:[[1,0],[2,1]],vinco:true,tipo:"montanha"},
 {t:"Marque a diagonal da terceira parede.",leva:[[2,0],[3,1]],vinco:true,tipo:"montanha"},
 {t:"Marque a diagonal da quarta parede.",leva:[[3,0],[4,1]],vinco:true,tipo:"montanha"},
 {t:"Dobre a quarta parede sobre a terceira (vale).",p:[3,0],q:[3,1],mover:[3.5,.5]},
 {t:"Dobre a pilha sobre a segunda parede.",p:[2,0],q:[2,1],mover:[2.5,.5]},
 {t:"Dobre a pilha sobre a primeira parede: a tira vira um quadrado achatado.",p:[1,0],q:[1,1],mover:[1.5,.5]},
 {t:"Passe cola na aba e cole por dentro da primeira parede, com a borda da aba encostada no vinco: o anel fecha."},
 {t:"Gire o tampo: a caixa sobe um nível e trava em pé. (Forma 3D aproximada: entre o achatado e o em pé o papel se curva um pouco.)",pose3d:poseTorcao}]};
// Torre de torção (a torre da foto do Douglas: caixas de torção uma sobre a outra). Aqui sai de UMA tira de 4 paredes × 5 andares:
// a tira é dobrada em sanfona pelos andares, as 4 diagonais são marcadas atravessando a pilha (por isso cada andar fica com a
// diagonal no sentido contrário do vizinho, como na foto) e a tira é achatada num quadrado. Girando, todos os andares sobem
// juntos; como os giros alternam, o tampo não roda em relação à base. Na foto os andares diminuem de tamanho porque são caixas
// separadas de cartão; de uma folha só os andares saem iguais. Mesmo aviso da caixa: no meio do giro o papel se curva.
// Torre de torção refeita (10/11), do jeito que o Douglas mostrou que funciona no papel de verdade:
//  - folha de 4 paredes + 1 aba de cola (4,25 × 5 quadrados): 5 ANDARES (4 linhas de andar entre eles) e 4 PAREDES (3 linhas + a da aba)
//  - as diagonais são marcadas andar por andar, em ZIGUE-ZAGUE: andar 1 de baixo para a direita, andar 2 no sentido contrário, e
//    assim por diante (antes eram marcadas numa pilha dobrada, todas no mesmo sentido, e ao refazer no papel saíam espelhadas)
//  - a aba da direita recebe COLA e é colada por dentro da primeira parede: é isso que fecha o túnel (antes não estava escrito)
//  - entre o papel plano e a torre há um passo de verdade: as paredes vão virando até fechar o tubo quadrado (antes dava um salto)
//  - o giro final: girando o tampo a torre desce achatando e, girando de volta, sobe de novo
var NAND=5,ABA=.25;
function diagTorre(k){var l=[];for(var i=0;i<NTW;i++)l.push(k%2?[[i,k],[i+1,k+1]]:[[i+1,k],[i,k+1]]);return l;}
function regTorre(V){var reg=[];for(var k=0;k<NAND;k++){for(var i=0;i<NTW;i++){var j=(i+1)%NTW;
        var k0=i===0?k:-1;
        if(k%2===1){reg.push({k0:k0,poli:[[i,k],[i+1,k],[i+1,k+1]],de:[[i,k],[i+1,k],[i+1,k+1]],para:[V(k,i),V(k,j),V(k+1,j)]});
            reg.push({k0:k0,poli:[[i,k],[i+1,k+1],[i,k+1]],de:[[i,k],[i+1,k+1],[i,k+1]],para:[V(k,i),V(k+1,j),V(k+1,i)]});}
        else{reg.push({k0:k0,poli:[[i,k],[i+1,k],[i,k+1]],de:[[i,k],[i+1,k],[i,k+1]],para:[V(k,i),V(k,j),V(k+1,i)]});
            reg.push({k0:k0,poli:[[i+1,k],[i+1,k+1],[i,k+1]],de:[[i+1,k],[i+1,k+1],[i,k+1]],para:[V(k,j),V(k+1,j),V(k+1,i)]});}}
        // aba de cola: fica colada por dentro da primeira parede, no mesmo lugar dela (um pouco para dentro)
        var A0=V(k,0),A1=V(k,1),A2=V(k+1,0),c=[(A0[0]+A1[0])/2,(A0[1]+A1[1])/2,(A0[2]+A1[2])/2],w=function(P){return P;};
        // 10/11 (100 mil simulações): a aba ficava no MESMO plano da parede e piscava (e, empurrada para dentro reta, atravessava a parede
        // torcida). Agora a aba segue os DOIS triângulos da primeira parede, colada por dentro, afastada só a espessura do papel.
        var C4=[0,1,2,3].map(function(i){return V(k,i);}).reduce(function(a,b){return [a[0]+b[0]/4,a[1]+b[1]/4,a[2]+b[2]/4];},[0,0,0]);
        reg.filter(function(g){return g.k0===k;}).forEach(function(g){var P=g.para,n=[(P[1][1]-P[0][1])*(P[2][2]-P[0][2])-(P[1][2]-P[0][2])*(P[2][1]-P[0][1]),(P[1][2]-P[0][2])*(P[2][0]-P[0][0])-(P[1][0]-P[0][0])*(P[2][2]-P[0][2]),(P[1][0]-P[0][0])*(P[2][1]-P[0][1])-(P[1][1]-P[0][1])*(P[2][0]-P[0][0])],ln=Math.hypot(n[0],n[1],n[2])||1;
            n=[n[0]/ln,n[1]/ln,n[2]/ln];var m=[(P[0][0]+P[1][0]+P[2][0])/3,(P[0][1]+P[1][1]+P[2][1])/3,(P[0][2]+P[1][2]+P[2][2])/3];if((C4[0]-m[0])*n[0]+(C4[1]-m[1])*n[1]+(C4[2]-m[2])*n[2]<0)n=[-n[0],-n[1],-n[2]];
            var e=.004,de=g.de.map(function(q){return [q[0]+4,q[1]];});reg.push({poli:de,de:de,para:P.map(function(q){return [q[0]+n[0]*e,q[1]+n[1]*e,q[2]+n[2]*e];})});});}
    return reg;}
// tubo: as paredes viram em volta das linhas verticais até fechar o quadrado (u = 0 plano, u = 1 tubo fechado)
// 10/11: antes o tubo começava já em pé (o papel deitado "pulava" para em pé). Agora: até u = 0,3 a folha levanta inteira pela
// borda de baixo; depois as paredes viram até fechar o quadrado.
function poseTubo(u){var ue=Math.min(1,u/.3),up=Math.max(0,(u-.3)/.7),fe=(ue*ue*(3-2*ue))*Math.PI/2,fi=(up*up*(3-2*up))*Math.PI/2,P=[[0,0]],a=0;for(var i=0;i<5;i++){P.push([P[i][0]+Math.cos(a),P[i][1]+Math.sin(a)]);a+=fi;}
    var cx=.5,cy=.5,L3=function(x,y,k){return [x,y+k*Math.cos(fe),k*Math.sin(fe)];},V=function(k,i){var q=P[Math.min(i,4)];return L3(q[0],q[1],k);};var reg=[];
    for(var i=0;i<NTW;i++)reg.push({poli:[[i,0],[i+1,0],[i+1,NAND],[i,NAND]],de:[[i,0],[i+1,0],[i,NAND]],para:[L3(P[i][0],P[i][1],0),L3(P[i+1][0],P[i+1][1],0),L3(P[i][0],P[i][1],NAND)]});
    var t=[Math.cos(4*fi),Math.sin(4*fi)],P4=P[4];reg.push({poli:[[4,0],[4+ABA,0],[4+ABA,NAND],[4,NAND]],de:[[4,0],[5,0],[4,NAND]],para:[L3(P4[0],P4[1],0),L3(P4[0]+t[0],P4[1]+t[1],0),L3(P4[0],P4[1],NAND)]});
    return {em:"uv",regioes:reg,escalaGap:.3};}
// giro: phi = 90°·sen(π u) — a torre em pé (u = 0) desce até achatada (u = 0,5) e volta em pé (u = 1)
function poseTorre(u){var phi=Math.sin(Math.PI*u)*Math.PI/2,h=alturaTorcao(phi),cx=.5,cy=.5;
    var psi=[0];for(var k=0;k<NAND;k++)psi.push(psi[k]+(k%2?phi:-phi));
    var V=function(k,i){var t=-Math.PI*3/4+i*Math.PI/2+psi[k];return [cx+RTW*Math.cos(t),cy+RTW*Math.sin(t),k*Math.max(h,.012)];}; /* achatada, os andares ficam empilhados com a espessura do papel (antes caíam todos no mesmo plano e piscavam) */
    return {em:"uv",regioes:regTorre(V),escalaGap:.3};}
var torre_torcao={nome:"Torre de torção (5 andares)",w:4+ABA,h:NAND,cmUnidade:4,passos:[]};
torre_torcao.passos.push({t:"Use uma tira de papel com 4 quadrados de largura mais uma aba estreita (um quarto de quadrado) e 5 quadrados de altura: a torre terá 4 paredes e 5 andares. Marque as 3 linhas entre as paredes (vale).",linhas:[[[1,0],[1,NAND]],[[2,0],[2,NAND]],[[3,0],[3,NAND]]],tipo:"vale"});
torre_torcao.passos.push({t:"Marque a linha da aba de cola, entre a quarta parede e a aba (vale).",linhas:[[[4,0],[4,NAND]]],tipo:"vale"});
torre_torcao.passos.push({t:"Marque as 4 linhas entre os andares (montanha).",linhas:[[[0,1],[4+ABA,1]],[[0,2],[4+ABA,2]],[[0,3],[4+ABA,3]],[[0,4],[4+ABA,4]]],tipo:"montanha"});
for(var ka=0;ka<NAND;ka++)torre_torcao.passos.push({t:"Andar "+(ka+1)+": marque a diagonal de cada uma das 4 paredes, "+(ka%2?"de baixo à esquerda para cima à direita":"de baixo à direita para cima à esquerda")+(ka?" — sentido contrário ao do andar "+ka+" (zigue-zague).":"."),linhas:diagTorre(ka),tipo:"vale"});
torre_torcao.passos.push({t:"Passe cola em bastão (ou cola branca bem fina) na aba da direita. Evite fita dupla-face aqui: ela deixa a primeira parede mais grossa e a torre gira torta. Ainda não feche."});
torre_torcao.passos.push({t:"Dobre as paredes nas 3 linhas verticais até fechar um tubo quadrado e cole a aba POR DENTRO da primeira parede, com a borda da aba encostada no vinco (a aba é a folga de papel que fica colada). Segure até a cola pegar: sem colar não forma o túnel.",pose3d:poseTubo});
torre_torcao.passos.push({t:"Segure a base e gire o tampo: os andares descem e a torre fica achatada; gire de volta e ela sobe de novo. (Forma 3D aproximada: no meio do giro o papel se curva um pouco.)",pose3d:poseTorre});
// regra da cola (10/11): preparo da aba e "espere secar" em toda receita que cola
// base pássaro (Claude, 19/11): base preliminar + dobra pétala na frente e atrás. A pétala é feita pelo motor (pipa nas duas camadas
// de cima, a ponta sobe só com o papel da camada da frente); conferida sem rasgo e com camadas possíveis (camadasOk e Rabbit Ear).
var passaro={nome:"Base pássaro",w:1,h:1,passos:prelim.passos.concat([
 {t:"Dobra pétala na frente: as bordas de baixo da camada da frente vão até a linha do meio e a ponta de baixo sobe, achatando.",petala:true,ponta:Kb,topo:Ot,esq:Lp,dir:Rp},
 {t:"Vire o modelo.",virar:true},
 {t:"Faça a mesma dobra pétala deste lado: é a base pássaro (a base do tsuru).",petala:true,ponta:Kb,topo:Ot,esq:Rp,dir:Lp}])};
// TSURU (Claude, 26/11/2026; pedido do doug: "o tsuru não abre igual o barco"). Antes o cartão do tsuru era só foto, sem simulação.
// Parte da base pássaro (pernas abertas embaixo, asas para cima). Conferido pelo motor: sem rasgo, sem esticar, camadas possíveis.
//  afinar: a borda de baixo de cada perna vai até a linha do meio (vinco sai da ponta de baixo, 11,25° do meio); o papel preso da asa vai junto, como no papel de verdade
//  pescoço e rabo: invertida por dentro em cada perna (vinco sai do meio a 42% da altura, 15° abaixo da horizontal); a mão segura DENTRO da perna (fina perto da ponta)
//  cabeça: invertida por dentro perto da ponta do pescoço
//  asas: passo 3D, cada asa gira na dobradiça de cima do corpo (y = 0,5) para o seu lado; as placas da asa são escolhidas pela origem
//  no papel aberto (asa da frente = quarto do canto u,v = 0,0; de trás = canto 1,1), porque as camadas da asa, do pescoço e do rabo se misturam na pilha
var tsuru=(function(){var refletir=function(p,a,d){var t=((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/(d[0]*d[0]+d[1]*d[1]),q=[a[0]+t*d[0],a[1]+t*d[1]];return [2*q[0]-p[0],2*q[1]-p[1]];},T=Math.tan(Math.PI*11.25/180),xh=.5-.5*T,a=15*Math.PI/180,ca=Math.cos(a),sa=Math.sin(a),yq=.42,t=yq*T/(ca-sa*T),
    pE=[.5-ca*t,yq-sa*t],pD=[.5+ca*t,yq-sa*t],Q=[.5,yq],ponta=refletir([.5,0],Q,[-ca,-sa]),bm=[(pE[0]+Q[0])/2,(pE[1]+Q[1])/2],
    nn=[ponta[0]-bm[0],ponta[1]-bm[1]],nl=Math.hypot(nn[0],nn[1]),n=[nn[0]/nl,nn[1]/nl],C=[ponta[0]-.075*n[0],ponta[1]-.075*n[1]],
    cd=[n[0]-.8,n[1]-.6],cl=Math.hypot(cd[0],cd[1]);cd=[cd[0]/cl,cd[1]/cl];
    var uvc=function(f){var u=0,v=0;f.p.forEach(function(q){u+=q[2];v+=q[3];});return [u/f.p.length,v/f.p.length];},
        asaF0=function(f){var c=uvc(f);return c[0]<.5&&c[1]<.5;},asaT0=function(f){var c=uvc(f);return c[0]>.5&&c[1]>.5;},
        /* 01/12 (auditor: asas com 339 pontos atravessando): escolher a asa pelo canto do papel misturava camadas da frente e de trás
           (faces do quarto 0,0 estão nas camadas -9,5 a -3 E 17 a 38,5); elas giravam para trás passando por dentro da pilha toda.
           Agora a asa é escolhida pela CAMADA: acima da metade da pilha vai para a frente, abaixo vai para trás; pescoço e rabo (as
           camadas de baixo de tudo, -10 para baixo, que sobem pelas pernas) ficam com o corpo. TSURU_ASA_CANTO=true volta ao antigo */
        porCanto=function(){return typeof TSURU_ASA_CANTO!=="undefined"&&TSURU_ASA_CANTO;},
        asaF=function(f){if(porCanto())return asaF0(f);return f.c<-1.5&&f.c>-9.9;},asaT=function(f){if(porCanto())return asaT0(f);return f.c>-1.5;};
    /* FORMA 3D APROXIMADA (medido 26/11): cada asa é placa dura girando na dobradiça (y = 0,5). A asa fica presa ao corpo em 3 pontos
       fora de linha (as 2 pontas da dobradiça e o centro da folha, no lombo entre as asas), então placa dura não abre sem separar o
       centro da folha (até 0,28 da folha com as asas abertas; papel não estica). No papel de verdade o corpo estufa nessa hora:
       falta um mecanismo próprio, como o do barco (motores\barco_mecanismo). Envergar a asa numa faixa foi testado e esticava 6 vezes. */
    var abrir=function(u){var w=u*u*(3-2*u),th=w*85*Math.PI/180,cs=Math.cos(th)*.5,sn=Math.sin(th)*.5,cima=[[-1,.5],[2,.5],[2,2],[-1,2]],id=[[0,0],[1,0],[0,1]],
            /* enquanto abre, o tsuru se levanta da mesa (z é o "para cima" do site): termina em pé, com as asas na horizontal, como o barco */
            fi=w*Math.PI/2,cf=Math.cos(fi),sf=Math.sin(fi),G=function(p){return [p[0],p[1]*cf-p[2]*sf,(p[1]-.4)*sf+p[2]*cf];},
            id3=[[0,0,0],[1,0,0],[0,1,0]].map(G);
        /* a asa do canto 1,1 está na frente da pilha (vai para +z) e a do canto 0,0 atrás (vai para -z): ao contrário, uma passava pelo corpo */
        /* 01/12: pescoço e rabo ficaram ATRÁS de todas as camadas (a invertida do motor os pôs por fora); no papel eles sobem entre as
           asas. Teste: levá-los para o meio da pilha enquanto as asas abrem (TSURU_PESCOCO_Z) não mudou o papel atravessando (337); fica em 0 */
        var pz=(typeof TSURU_PESCOCO_Z!=="undefined"?TSURU_PESCOCO_Z:0)*w,pesc=function(f){return !porCanto()&&f.c<=-9.9;},id3p=[[0,0,pz],[1,0,pz],[0,1,pz]].map(G);
        return {escalaGap:.2,regioes:[{poli:[[-1,-1],[2,-1],[2,2],[-1,2]],de:id,para:id3,filtro:function(f){return !asaF(f)&&!asaT(f)&&!pesc(f);}},
            {poli:[[-1,-1],[2,-1],[2,2],[-1,2]],de:id,para:id3p,filtro:pesc},
            {poli:[[-1,-1],[2,-1],[2,.5],[-1,.5]],de:id,para:id3,filtro:function(f){return asaF(f)||asaT(f);}},
            {poli:cima,de:[[0,.5],[1,.5],[0,1]],para:[[0,.5,0],[1,.5,0],[0,.5+cs,-sn]].map(G),filtro:asaF},
            {poli:cima,de:[[0,.5],[1,.5],[0,1]],para:[[0,.5,0],[1,.5,0],[0,.5+cs,sn]].map(G),filtro:asaT}]};};
    return {nome:"Tsuru (garça)",w:1,h:1,passos:passaro.passos.concat([
 {t:"Afine a perna da esquerda: dobre a borda de baixo da camada da frente até a linha do meio.",p:[.5,0],q:[xh,.5],mover:[.43,.3]},
 {t:"Faça o mesmo com a borda da direita.",p:[.5,0],q:[1-xh,.5],mover:[.57,.3]},
 {t:"Vire o modelo.",virar:true},
 {t:"Deste lado também: dobre a borda de baixo da esquerda até a linha do meio.",p:[.5,0],q:[xh,.5],mover:[.43,.3]},
 {t:"E a da direita. As duas pernas ficam finas.",p:[.5,0],q:[1-xh,.5],mover:[.57,.3]},
 {t:"Vire de volta.",virar:true},
 {t:"Dobra invertida por dentro: abra um pouco a perna da esquerda e empurre a ponta para cima, entre as asas. Vira o pescoço.",invertida:"dentro",p:pE,q:Q,mover:[.488,.15]},
 {t:"Faça a mesma dobra invertida na perna da direita: vira o rabo.",invertida:"dentro",p:pD,q:Q,mover:[.512,.15]},
 {t:"Dobra invertida por dentro perto da ponta do pescoço: a ponta desce e vira a cabeça.",invertida:"dentro",p:[C[0]+.05*cd[0],C[1]+.05*cd[1]],q:[C[0]-.05*cd[0],C[1]-.05*cd[1]],mover:[C[0]+.03*n[0],C[1]+.03*n[1]]},
 {t:"Abra as asas: segure uma asa em cada mão e abaixe as duas para os lados, uma para a frente e a outra para trás, dobrando na linha de cima do corpo. O pescoço e o rabo ficam em pé. (Forma 3D aproximada: no papel o corpo estufa um pouco quando as asas abrem.)",pose3d:abrir}])};}());
var RCOLA=(typeof REGRAS_COLA!=="undefined"?REGRAS_COLA:(typeof require!=="undefined"?require("./regras_cola.js"):null));
// Base preliminar feita com DOBRA ESMAGADA (Claude, 25/11/2026): o jeito mais comum de ensinar a base preliminar nos livros.
var prelim_esmagada={nome:"Base preliminar por esmagamento",w:1,h:1,corParaBaixo:true,passos:[
 {t:"Dobre na diagonal: leve o canto de cima à direita até o canto de baixo à esquerda. Fica um triângulo.",leva:[[1,1],[0,0]]},
 {t:"Dobre o triângulo ao meio: leve a ponta da direita até a ponta de cima.",leva:[[1,0],[0,1]]},
 {t:"Dobra esmagada: levante a aba de cima até ficar em pé, abra as duas camadas dela pelo meio e esmague, deixando a beirada de cima deitada em cima da dobra da esquerda. Forma um quadrado.",esmagar:true,v:[.5,.5],a:[0,1],h:[0,0]},
 {t:"Vire o modelo.",virar:true},
 {t:"Faça a mesma dobra esmagada deste lado: levante a aba, abra e esmague. É a base preliminar (um quadrado com quatro abas).",esmagar:true,v:[0,.5],a:[.5,1],h:[.5,0]}]};
// ---------------------------------------------------------------- ORIGAMIS DE FESTA (Claude, 07/12/2026)
// Pedido do doug: "acrescenta também mais origamis e pop-ups natalino e de ano novo para festas. Pelo menos uns 10 de cada".
// Todos são dobras planas simples (vale, montanha, vincar e virar), conferidas pelo mesmo motor dos outros modelos
// (sem rasgo, sem esticar, área do papel igual). Regra usada no desenho: a dobra que faz o CONTORNO vai para trás (montanha),
// para a frente continuar com a cor do papel; a dobra que faz um DETALHE vem para a frente e mostra o branco do verso
// (barra do gorro, barba, pompom, nariz, vaso). "cor" é a cor sugerida do papel.
var FESTAS_DOBRAS=(function(){
 var R={},META=[];
 function mod(id,nome,cat,dif,cor,passos,extra){var r={nome:nome,w:1,h:1,cor:cor,passos:passos};for(var k in extra||{})r[k]=extra[k];R[id]=r;META.push({id:id,n:nome,cat:cat,dif:dif,recursos:"Passo a passo · dobras planas"+(extra&&extra.papel?" · "+extra.papel:"")});}
 function VV(){return {t:"Dobre ao meio de um lado para o outro e desdobre: fica o vinco do meio.",p:[.5,0],q:[.5,1],mover:[.9,.5],vinco:true};}
 function VH(){return {t:"Dobre ao meio de baixo para cima e desdobre: fica o vinco do meio deitado.",p:[0,.5],q:[1,.5],mover:[.5,.05],vinco:true};}
 function TELHADO(frase){return [{t:"Dobre para trás o canto de cima à esquerda, até o centro do papel.",p:[0,.5],q:[.5,1],mover:[.05,.95],tipo:"montanha"},
           {t:"Dobre para trás o canto de cima à direita: "+(frase||"a parte de cima fica em ponta, como um telhado."),p:[1,.5],q:[.5,1],mover:[.95,.95],tipo:"montanha"}];}
 function BLINTZ(frase){return [{t:"Dobre o canto de baixo à esquerda até o centro.",leva:[[0,0],[.5,.5]]},{t:"Dobre o canto de baixo à direita até o centro.",leva:[[1,0],[.5,.5]]},
           {t:"Dobre o canto de cima à direita até o centro.",leva:[[1,1],[.5,.5]]},{t:"Dobre o canto de cima à esquerda até o centro: "+(frase||"virou um losango."),leva:[[0,1],[.5,.5]]}];}
 // as quatro pontas que estão no centro voltam até a beirada: o meio mostra o verso
 function PONTAS_FORA(m){m=m||.25;var n=1-m;return [{t:"Dobre a ponta da aba de baixo à esquerda de volta para fora, até a beirada.",leva:[[.5,.5],[m,m]],acima:.5,xmax:.5,ymax:.5},
           {t:"Faça o mesmo com a aba de baixo à direita.",leva:[[.5,.5],[n,m]],acima:.5,xmin:.5,ymax:.5},
           {t:"Com a aba de cima à direita.",leva:[[.5,.5],[n,n]],acima:.5,xmin:.5,ymin:.5},
           {t:"E com a aba de cima à esquerda.",leva:[[.5,.5],[m,n]],acima:.5,xmax:.5,ymin:.5}];}
 var NAT="Festas: Natal",ANO="Festas: Ano Novo";
 // ---------- NATAL
 mod("dobra_natal_arvore","Árvore de Natal",NAT,"Iniciante",0x166534,[VV()].concat(TELHADO("a ponta de cima é o topo da árvore."),[
  {t:"Dobre a pontinha de cima para a frente: o branco vira a estrela do topo.",p:[.44,.93],q:[.56,.93],mover:[.5,.99]},
  {t:"Dobre a borda de baixo para cima numa faixa: o branco do verso vira o vaso da árvore.",p:[0,.14],q:[1,.14],mover:[.5,.03]},
  {t:"Dobre para trás a lateral da esquerda, numa linha que sai da ponta de cima: a árvore afina.",p:[.5,1],q:[.22,0],mover:[.03,.3],tipo:"montanha"},
  {t:"Faça o mesmo com a lateral da direita.",p:[.5,1],q:[.78,0],mover:[.97,.3],tipo:"montanha"}]));
 mod("dobra_natal_gorro","Gorro do Papai Noel",NAT,"Iniciante",0xb91c1c,[VV()].concat(TELHADO("é a parte de cima do gorro."),[
  {t:"Dobre a borda de baixo para cima numa faixa larga: aparece o branco do verso, a barra do gorro.",p:[0,.2],q:[1,.2],mover:[.5,.05]},
  {t:"Dobre a faixa para cima mais uma vez: a barra fica dupla e firme.",p:[0,.38],q:[1,.38],mover:[.5,.3]},
  {t:"Dobre a ponta de cima para o lado e para baixo: o branco do verso vira o pompom.",leva:[[.5,1],[.57,.9]]}]));
 mod("dobra_natal_papai","Rosto do Papai Noel",NAT,"Iniciante",0xb91c1c,[VV(),
  {t:"Dobre a borda de baixo para cima numa faixa bem larga: o branco do verso vira a barba.",p:[0,.36],q:[1,.36],mover:[.5,.05]}].concat(TELHADO("a parte vermelha de cima é o gorro."),[
  {t:"Dobre a ponta de cima para baixo: o branco do verso vira o pompom do gorro.",p:[.42,.9],q:[.58,.9],mover:[.5,.99]},
  {t:"Dobre para trás o cantinho de baixo à esquerda: a barba fica arredondada.",leva:[[0,0],[.12,.12]],tipo:"montanha"},
  {t:"E o cantinho de baixo à direita.",leva:[[1,0],[.88,.12]],tipo:"montanha"}]));
 mod("dobra_natal_sino","Sino de Natal",NAT,"Iniciante",0xca8a04,[VV(),
  {t:"Dobre para trás o canto de cima à esquerda, num triângulo comprido: o sino afina em cima.",p:[0,.35],q:[.32,1],mover:[.03,.97],tipo:"montanha"},
  {t:"Faça o mesmo do lado direito.",p:[1,.35],q:[.68,1],mover:[.97,.97],tipo:"montanha"},
  {t:"Dobre a borda de cima para trás: o topo do sino fica reto.",p:[0,.88],q:[1,.88],mover:[.5,.97],tipo:"montanha"},
  {t:"Dobre a borda de baixo para cima numa faixa fina: é a borda branca do sino.",p:[0,.1],q:[1,.1],mover:[.5,.03]},
  {t:"Dobre para trás os cantinhos de baixo: a boca do sino fica abaulada.",leva:[[0,.1],[.07,.17]],tipo:"montanha"},
  {t:"E o outro cantinho.",leva:[[1,.1],[.93,.17]],tipo:"montanha"}]);
 mod("dobra_natal_envelope","Envelope do cartão de Natal",NAT,"Iniciante",0x15803d,[VV(),
  {t:"Dobre a lateral da esquerda até o vinco do meio.",p:[.25,0],q:[.25,1],mover:[.05,.5]},
  {t:"Dobre a lateral da direita até o vinco do meio.",p:[.75,0],q:[.75,1],mover:[.95,.5]},
  {t:"Dobre os dois cantos de baixo até o vinco do meio. Primeiro o da esquerda.",p:[.25,.25],q:[.5,0],mover:[.3,.05]},
  {t:"Agora o da direita.",p:[.75,.25],q:[.5,0],mover:[.7,.05]},
  {t:"Dobre a parte de baixo para cima: é o bolso do cartão.",p:[.25,.42],q:[.75,.42],mover:[.5,.1]},
  {t:"Dobre a aba de cima para baixo, fechando o envelope.",p:[.25,.62],q:[.75,.62],mover:[.5,.95]}],{corParaBaixo:true});
 mod("dobra_natal_bota","Bota de Natal",NAT,"Intermediário",0xb91c1c,[
  {t:"Use uma tira de papel (4 × 7) com o branco para cima. Dobre ao meio no comprimento: a cor fica dos dois lados de fora.",p:[.4,0],q:[.4,1.4],mover:[.1,.7]},
  {t:"Dobre a parte de baixo para a direita, numa dobra inclinada de 45°: vira o pé da bota.",p:[.4,.8],q:[.8,.4],mover:[.6,.1]},
  {t:"Dobre a borda de cima para baixo numa faixa: o branco de dentro vira a barra de pelúcia.",p:[.4,1.2],q:[.8,1.2],mover:[.6,1.38]},
  {t:"Dobre para trás o bico do pé, arredondando.",leva:[[1.2,.4],[1.13,.47]],tipo:"montanha"}],{w:.8,h:1.4,corParaBaixo:true,papel:"tira 4 × 7"});
 mod("dobra_natal_rena","Rena do Natal",NAT,"Intermediário",0x92400e,[VV(),
  {t:"Dobre para trás o canto de baixo à esquerda, até o centro: o rosto afina embaixo.",p:[0,.5],q:[.5,0],mover:[.05,.05],tipo:"montanha"},
  {t:"Dobre para trás o canto de baixo à direita: é o focinho.",p:[1,.5],q:[.5,0],mover:[.95,.05],tipo:"montanha"},
  {t:"Dobre a borda de cima para a frente, numa faixa larga: o branco é a testa.",p:[0,.72],q:[1,.72],mover:[.5,.97]},
  {t:"Dobre a ponta da faixa à esquerda para fora, inclinada: é uma orelha.",p:[.14,.72],q:[.26,.44],mover:[.04,.6],camadas:"cima"},
  {t:"E a outra orelha, à direita.",p:[.86,.72],q:[.74,.44],mover:[.96,.6],camadas:"cima"},
  {t:"Dobre a ponta do focinho para cima: o branco do verso vira o nariz (pinte de vermelho!).",p:[.42,.08],q:[.58,.08],mover:[.5,.01]}]);
 mod("dobra_natal_casinha","Casinha com telhado de neve",NAT,"Iniciante",0x9a3412,[VV(),
  {t:"Dobre o canto de cima à esquerda até o centro: o branco do verso é a neve no telhado.",p:[0,.5],q:[.5,1],mover:[.05,.95]},
  {t:"Dobre o canto de cima à direita até o centro: o telhado fica todo nevado.",p:[1,.5],q:[.5,1],mover:[.95,.95]},
  {t:"Dobre a borda de baixo para trás numa faixa: a casinha fica mais baixa e firme.",p:[0,.12],q:[1,.12],mover:[.5,.03],tipo:"montanha"},
  {t:"Desenhe a porta, as janelas e a guirlanda na parte colorida.",vinco:true,p:[.5,0],q:[.5,1],mover:[.9,.5]}]);
 mod("dobra_natal_vela","Vela de Natal",NAT,"Iniciante",0xdc2626,[VV(),
  {t:"Dobre a lateral da esquerda até o vinco do meio.",p:[.25,0],q:[.25,1],mover:[.05,.5]},
  {t:"Dobre a lateral da direita até o vinco do meio: fica uma coluna.",p:[.75,0],q:[.75,1],mover:[.95,.5]},
  {t:"Dobre a ponta de cima à esquerda para dentro: a ponta vira a chama, que mostra o branco.",p:[.25,.82],q:[.5,1],mover:[.27,.98]},
  {t:"E o outro canto de cima.",p:[.75,.82],q:[.5,1],mover:[.73,.98]},
  {t:"Dobre a borda de baixo para trás numa faixa: a vela fica reta embaixo.",p:[0,.08],q:[1,.08],mover:[.5,.02],tipo:"montanha"}],{corParaBaixo:true});
 mod("dobra_natal_estrela","Estrela de abas (enfeite para pendurar)",NAT,"Iniciante",0x1d4ed8,[VV(),VH()].concat(BLINTZ("virou um losango colorido."),PONTAS_FORA(),[
  {t:"Pronto: as abas coloridas fazem uma estrela de quatro pontas em volta do quadrado branco. Passe uma linha numa ponta para pendurar.",vinco:true,p:[.5,0],q:[.5,1],mover:[.9,.5]}]),{corParaBaixo:true});
 // ---------- ANO NOVO
 mod("dobra_ano_chapeu","Chapéu de festa",ANO,"Iniciante",0x7c3aed,[VV()].concat(TELHADO("é a ponta do chapéu."),[
  {t:"Dobre a pontinha de cima para a frente: o branco vira o pompom.",p:[.45,.93],q:[.55,.93],mover:[.5,.99]},
  {t:"Dobre a borda de baixo para cima numa faixa: é a aba branca do chapéu.",p:[0,.12],q:[1,.12],mover:[.5,.03]},
  {t:"Dobre para trás a lateral da esquerda, saindo da ponta: o chapéu fica fino.",p:[.5,1],q:[.28,0],mover:[.03,.3],tipo:"montanha"},
  {t:"Faça o mesmo do lado direito.",p:[.5,1],q:[.72,0],mover:[.97,.3],tipo:"montanha"}]));
 mod("dobra_ano_coracao","Coração de Ano Novo",ANO,"Iniciante",0xdb2777,[VV(),VH(),
  {t:"Dobre a borda de cima até o vinco do meio.",p:[0,.75],q:[1,.75],mover:[.5,.97]},
  {t:"Dobre a borda de baixo até a borda de cima.",p:[0,.375],q:[1,.375],mover:[.5,.03]},
  {t:"Vire o modelo.",virar:true},
  {t:"Dobre a metade da direita para cima, saindo do meio de baixo: fica um V.",p:[.5,.375],q:[.875,.75],mover:[.95,.4]},
  {t:"Dobre a metade da esquerda para cima do mesmo jeito.",p:[.5,.375],q:[.125,.75],mover:[.05,.4]},
  {t:"Vire o modelo.",virar:true},
  {t:"Dobre para trás o cantinho de cima à esquerda: o coração fica arredondado.",leva:[[.125,.875],[.19,.81]],tipo:"montanha"},
  {t:"E o cantinho de cima à direita.",leva:[[.875,.875],[.81,.81]],tipo:"montanha"},
  {t:"Dobre para trás o cantinho de fora à esquerda.",leva:[[.125,.75],[.16,.78]],tipo:"montanha",xmax:.3},
  {t:"E o de fora à direita.",leva:[[.875,.75],[.84,.78]],tipo:"montanha",xmin:.7}],{corParaBaixo:true});
 mod("dobra_ano_taca","Taça de brinde",ANO,"Iniciante",0xeab308,[
  {t:"Dobre na diagonal: leve o canto de baixo à esquerda até o canto de cima à direita. A dobra fica embaixo: é o fundo da taça.",leva:[[0,0],[1,1]]},
  {t:"Dobre a ponta de cima à esquerda até a borda da direita.",leva:[[0,1],[1,.414]]},
  {t:"Dobre a ponta de baixo à direita até a borda de cima.",leva:[[1,0],[.414,1]]},
  {t:"Dobre a aba da frente da ponta de cima para baixo, por cima das outras: é a boca da taça.",p:[.7,1],q:[1,.7],mover:[.95,.95],acima:.5},
  {t:"Dobre a aba de trás da ponta de cima para trás também: a taça está pronta (a boca abre entre as duas camadas).",p:[.7,1],q:[1,.7],mover:[.95,.95],abaixo:.5,tipo:"montanha"}],{corParaBaixo:true});
 mod("dobra_ano_cristal","Cristal da virada (pingente)",ANO,"Iniciante",0x0891b2,[VV(),VH()].concat(BLINTZ(),[
  {t:"Afine a ponta de cima: dobre a borda de cima à esquerda até a linha do meio.",p:[.5,1],q:[.3,.7],mover:[.22,.75],acima:.5},
  {t:"E a borda de cima à direita.",p:[.5,1],q:[.7,.7],mover:[.78,.75],acima:.5},
  {t:"Afine a ponta de baixo: borda da esquerda.",p:[.5,0],q:[.3,.3],mover:[.22,.25],acima:.5},
  {t:"E a borda da direita: o cristal fica comprido, com brilhos dos dois lados.",p:[.5,0],q:[.7,.3],mover:[.78,.25],acima:.5}]),{corParaBaixo:true});
 mod("dobra_ano_relogio","Relógio da meia-noite",ANO,"Iniciante",0x1e3a8a,[VV(),VH()].concat(BLINTZ("o losango fica todo colorido."),PONTAS_FORA(.375),[
  {t:"O losango branco do meio é o mostrador. Desenhe os ponteiros juntos no 12: meia-noite!",vinco:true,p:[.5,0],q:[.5,1],mover:[.9,.5]}]),{corParaBaixo:true});
 mod("dobra_ano_envelope_sorte","Envelope da sorte",ANO,"Iniciante",0xdc2626,[VV(),
  {t:"Dobre a lateral da esquerda até passar um pouco do meio.",p:[.3,0],q:[.3,1],mover:[.05,.5]},
  {t:"Dobre a lateral da direita por cima dela: o envelope fica fechado dos lados.",p:[.7,0],q:[.7,1],mover:[.95,.5]},
  {t:"Dobre a borda de baixo para cima numa faixa: é o fundo do envelope.",p:[0,.2],q:[1,.2],mover:[.5,.05]},
  {t:"Dobre os cantos de cima para dentro: a tampa fica em ponta.",p:[.3,.82],q:[.5,1],mover:[.32,.98]},
  {t:"E o outro canto.",p:[.7,.82],q:[.5,1],mover:[.68,.98]},
  {t:"Dobre a tampa para baixo, fechando: guarde um desejo dentro.",p:[.3,.7],q:[.7,.7],mover:[.5,.95]}],{corParaBaixo:true});
 mod("dobra_ano_garrafa","Garrafa de espumante",ANO,"Iniciante",0x166534,[VV(),
  {t:"Dobre a lateral da esquerda até o vinco do meio.",p:[.25,0],q:[.25,1],mover:[.05,.5]},
  {t:"Dobre a lateral da direita até o vinco do meio.",p:[.75,0],q:[.75,1],mover:[.95,.5]},
  {t:"Dobre o canto de cima à esquerda para dentro: começa o gargalo.",p:[.25,.62],q:[.42,.82],mover:[.27,.8]},
  {t:"E o canto de cima à direita.",p:[.75,.62],q:[.58,.82],mover:[.73,.8]},
  {t:"Dobre a pontinha de cima para baixo: o branco do verso vira a rolha.",p:[.4,.94],q:[.6,.94],mover:[.5,.99]}],{corParaBaixo:true});
 mod("dobra_ano_leque","Leque da virada",ANO,"Iniciante",0xbe185d,(function(){var P=[],n=8,w=1/n;for(var i=1;i<n;i++)P.push({t:i===1?"Dobre a primeira faixa da esquerda (um oitavo da folha) para cima.":i%2?"Dobre a pilha para cima (vale) na próxima linha.":"Dobre a pilha para trás (montanha) na próxima linha.",p:[i*w,0],q:[i*w,.6],mover:[i*w-.01,.3],tipo:i%2?"vale":"montanha"});
   P.push({t:"Segure a sanfona embaixo e abra em cima: é o leque. Use para abanar à meia-noite!",p:[7*w,0],q:[7*w,.6],mover:[.9,.3],vinco:true});return P;}()),{h:.6,corParaBaixo:true});
 mod("dobra_ano_balao","Balão de festa",ANO,"Iniciante",0xe11d48,[VV(),
  {t:"Dobre para trás o canto de cima à esquerda, num triângulo pequeno: o balão começa a ficar redondo.",leva:[[0,1],[.16,.84]],tipo:"montanha"},
  {t:"Dobre para trás o canto de cima à direita.",leva:[[1,1],[.84,.84]],tipo:"montanha"},
  {t:"Dobre para trás o canto de baixo à esquerda, num ângulo fechado: o balão afina embaixo.",p:[0,.4],q:[.44,0],mover:[.05,.05],tipo:"montanha"},
  {t:"E o canto de baixo à direita.",p:[1,.4],q:[.56,0],mover:[.95,.05],tipo:"montanha"},
  {t:"Dobre a pontinha de baixo para cima: o branco do verso vira o nó do balão.",p:[.4,.08],q:[.6,.08],mover:[.5,.01]}]);
 mod("dobra_ano_moeda","Moeda da sorte",ANO,"Iniciante",0xca8a04,[VV(),VH(),
  {t:"Dobre para trás um pedaço do canto de baixo à esquerda.",leva:[[0,0],[.3,.3]],tipo:"montanha"},
  {t:"Dobre para trás o canto de baixo à direita, do mesmo tamanho.",leva:[[1,0],[.7,.3]],tipo:"montanha"},
  {t:"O canto de cima à direita.",leva:[[1,1],[.7,.7]],tipo:"montanha"},
  {t:"E o de cima à esquerda: a moeda fica com oito lados.",leva:[[0,1],[.3,.7]],tipo:"montanha"},
  {t:"Dobre as quatro pontinhas que sobraram para trás, para ficar mais redonda. A de baixo.",leva:[[.5,0],[.5,.06]],tipo:"montanha"},
  {t:"A da direita.",leva:[[1,.5],[.94,.5]],tipo:"montanha"},
  {t:"A de cima.",leva:[[.5,1],[.5,.94]],tipo:"montanha"},
  {t:"E a da esquerda: a moeda está pronta. Guarde na carteira para dar sorte no ano novo.",leva:[[0,.5],[.06,.5]],tipo:"montanha"}]);
 return {receitas:R,meta:META};
}());
var LISTA={torre_torcao:torre_torcao,caixa_torcao:caixa_torcao,tigela:tigela,sonobe_listrado:sonobe_listrado,veleiro:veleiro,balao:balao,junino:junino,barquinho:barquinho,comecome:comecome,chapeu:chapeu,sanfona:sanfona,bomba:bomba,prelim:prelim,prelim_esmagada:prelim_esmagada,pipa:pipa,passaro:passaro,tsuru:tsuru};
Object.keys(FESTAS_DOBRAS.receitas).forEach(function(k){LISTA[k]=FESTAS_DOBRAS.receitas[k];}); // 07/12: origamis de festa (Natal e Ano Novo)
// V04: complementary reference exercises with fully specified fold axes.
var COMPLEMENTOS_V04={
 v04_livro:{nome:"Base livro — duas páginas",w:1,h:1,passos:[{t:"Dobre a metade direita sobre a esquerda.",p:[.5,0],q:[.5,1],mover:[.9,.5]}]},
 v04_portas:{nome:"Base porta dupla",w:1,h:1,passos:[{t:"Marque o vinco central e desdobre.",p:[.5,0],q:[.5,1],mover:[.9,.5],vinco:true},{t:"Leve a borda esquerda ao centro.",p:[.25,0],q:[.25,1],mover:[.1,.5]},{t:"Leve a borda direita ao centro.",p:[.75,0],q:[.75,1],mover:[.9,.5]}]},
 v04_blintz:{nome:"Base blintz — quatro cantos",w:1,h:1,passos:[{t:"Leve o canto inferior esquerdo ao centro.",leva:[[0,0],[.5,.5]]},{t:"Leve o canto inferior direito ao centro.",leva:[[1,0],[.5,.5]]},{t:"Leve o canto superior direito ao centro.",leva:[[1,1],[.5,.5]]},{t:"Leve o canto superior esquerdo ao centro.",leva:[[0,1],[.5,.5]]}]},
 v04_carteira:{nome:"Carteira de três faixas",w:1,h:.6,passos:[{t:"Marque as três faixas horizontais: primeiro vinco.",p:[0,.2],q:[1,.2],mover:[.5,.1],vinco:true},{t:"Dobre a faixa inferior sobre a central.",p:[0,.2],q:[1,.2],mover:[.5,.1]},{t:"Dobre a faixa superior sobre a central.",p:[0,.4],q:[1,.4],mover:[.5,.55]}]}
};Object.keys(COMPLEMENTOS_V04).forEach(function(k){LISTA[k]=COMPLEMENTOS_V04[k];});
if(RCOLA)Object.keys(LISTA).forEach(function(k){LISTA[k].passos=RCOLA.aplicarPassos(LISTA[k].passos);});
var META=[{id:"torre_torcao",n:"Torre de torção (5 andares)",cat:"Tradicionais",dif:"Avançado",recursos:"Passo a passo · Giro 3D aproximado"},{id:"caixa_torcao",n:"Caixa de torção (gira e sobe)",cat:"Tradicionais",dif:"Intermediário",recursos:"Passo a passo · Giro 3D aproximado"},{id:"tigela",n:"Tigela de pregas (Playing with Pop-Ups)",cat:"Tradicionais",dif:"Intermediário",recursos:"Passo a passo · 3D aproximado"},{id:"sonobe_listrado",n:"Sonobe listrado (do livro Sonobe Variations)",cat:"Modulares",dif:"Intermediário",recursos:"Passo a passo · do disco D"},{id:"veleiro",n:"Veleiro simples",cat:"Tradicionais",dif:"Iniciante",recursos:"Passo a passo"},{id:"junino",n:"Balão junino",cat:"Tradicionais",dif:"Iniciante",recursos:"Passo a passo · 3D"},{id:"balao",n:"Balão quadrado (bomba d'água)",cat:"Tradicionais",dif:"Intermediário",recursos:"Passo a passo · 3D"},{id:"barquinho",n:"Barquinho de papel",cat:"Tradicionais",dif:"Iniciante",recursos:"Passo a passo · 3D"},
 {id:"comecome",n:"Come-come (quem-quem)",cat:"Tradicionais",dif:"Iniciante",recursos:"Passo a passo · 3D"},{id:"sanfona",n:"Sanfona (base do leque)",cat:"Tradicionais",dif:"Iniciante",recursos:"Passo a passo · 3D"},
 {id:"bomba",n:"Base bomba d'água",cat:"Bases",dif:"Iniciante",recursos:"Passo a passo"},{id:"prelim",n:"Base preliminar",cat:"Bases",dif:"Iniciante",recursos:"Passo a passo"},{id:"pipa",n:"Base pipa",cat:"Bases",dif:"Iniciante",recursos:"Passo a passo"},{id:"passaro",n:"Base pássaro (do tsuru)",cat:"Bases",dif:"Intermediário",recursos:"Passo a passo · dobra pétala"},
 {id:"tsuru",n:"Tsuru (garça)",cat:"Tradicionais",dif:"Intermediário",recursos:"Passo a passo · asas abrem em 3D aproximado"}];
META=META.concat(FESTAS_DOBRAS.meta,Object.keys(COMPLEMENTOS_V04).map(function(k){return {id:k,n:LISTA[k].nome,cat:"Bases",dif:"Iniciante",recursos:"V04 · exercício de dobragem"};}));
var API={receitas:LISTA,meta:META};
API.BARCO=BARCO;if(typeof module!=="undefined"&&module.exports)module.exports=API;else raiz.RECEITAS_BASICAS=API;
}(typeof window!=="undefined"?window:this));

