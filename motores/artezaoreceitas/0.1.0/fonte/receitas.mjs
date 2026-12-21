import {joiaV74} from './joias-v74.mjs';
import {joiaV73} from './joias-v73.mjs';
import {aplicarV31} from './direto-v31.mjs';
import {aplicarMimetismo,referenciasAtelie} from './mimetismo-v40.mjs';
import {rotaArtesanal} from './oficina-v15.mjs';
import {tecidoV12,costuraV12} from './tecidos-v12.mjs';
import {pontosV11,tecnicasPontos} from './pontos-v11.mjs';
// Receitas geométricas demonstrativas. Unidade de cena = 1 cm.
import {cadeiaV10} from './fisica-v10.mjs';
import {fiosV9,tiposFios} from './fios-v9.mjs';
import {tecido,contas,perfilEditavel} from './fisica-v8.mjs';
import {ateliers,config,perfil} from './jogo.mjs';
export const tecnicas=ateliers;
const TAU=2*Math.PI;
const path=(n,f)=>Array.from({length:n+1},(_,i)=>f(i/n));
const circle=(x,y,z,r)=>path(40,t=>[x+r*Math.cos(TAU*t),y+r*Math.sin(TAU*t),z]);
const len=p=>p.slice(1).reduce((s,b,i)=>s+Math.hypot(...b.map((v,j)=>v-p[i][j])),0);
function receitaBase(tipo,n=8,cores=['#df35aa','#25b8e9','#ffcd32','#ff8731'],escala=1,perfilCustom=null,motorVersao=12,opcoes=null,custom=null){
 ({tipo,n,cores,escala}=config(tipo,n,escala,cores));
 const r={tipo,n,cores,escala,fios:[],formas:[],objetos:[],passos:[],camera:{pos:[0,0,36*escala],alvo:[0,0,0]},escalaAlca:.45,unidade:'cm',nivel:'aproximação geométrica'};
 if(custom?.joiaV74&&['Arame','Wire wrapping'].includes(tipo))return joiaV74(r,custom.joiaV74);
 if(custom?.joiaV73&&['Arame','Wire wrapping'].includes(tipo))return joiaV73(r,custom.joiaV73);
 if(custom&&['String art','Bordado'].includes(tipo))return rotaArtesanal(r,custom,motorVersao===12||motorVersao>=69);
 // O padrão de String art é uma sequência de cordas entre pinos reais.
 // As receitas históricas com motor inferior a 12 mantêm seu modelo antigo.
 if(tipo==='String art'&&motorVersao>=12){
  const rota=[0],salto=Math.max(2,Math.floor(n/2));
  for(let k=0;k<n;k++){const i=rota.at(-1);rota.push((i+salto)%n,(i+1)%n);}
  return rotaArtesanal(r,{rota},motorVersao===12||motorVersao>=69);
 }
 if(tipo==='Bordado'&&(motorVersao===12||motorVersao>=69)){
  const pontos=[];
  for(let i=0;i<n;i++){const a=TAU*i/n;for(const [rad,off] of [[.16,-.2],[.52,-.25],[.86,0],[.52,.25]])pontos.push([rad*Math.cos(a+off*TAU/n),rad*Math.sin(a+off*TAU/n)]);}
  pontos.push(pontos[0].slice());return rotaArtesanal(r,{pontos},true);
 }
 if(motorVersao>=12&&tipo==='Tie-dye')return tecidoV12(r,opcoes);
 if(motorVersao>=12&&tipo==='Costura')return costuraV12(r,opcoes,motorVersao===12||motorVersao>=69);
 if(motorVersao>=11&&tecnicasPontos.includes(tipo))return pontosV11(r,custom,motorVersao>=12);
 if(motorVersao>=10&&tipo==='Arame')return cadeiaV10(r);
 if(motorVersao>=9&&tiposFios.includes(tipo))return fiosV9(r,custom,motorVersao>=12);
 if(tipo==='Tie-dye')return tecido(r);
 if(tipo==='Contas')return contas(r,opcoes,motorVersao>=12);
 if(tipo==='Torno'||tipo==='Cerâmica')return perfilEditavel(r,perfilCustom||perfil(tipo,n,escala).map(([x])=>Math.min(3*escala,x)),custom,motorVersao>=12);
 const S=p=>p.map(v=>v*escala), c=i=>cores[i%cores.length];
 function fio(id,pts,i=0,raio=.12,titulo='Passar fio',mat='fio'){
  pts=pts.map(S); const existe=r.fios.find(f=>f.id===id); const anterior=r.passos.flatMap(p=>p.acoes||[]).findLast(a=>a.alvo===id); if(anterior&&len([anterior.guia.at(-1),pts[0]])>1e-6)pts.unshift(anterior.guia.at(-1)); if(!existe)r.fios.push({id,pontos:[pts[0]],cor:c(i),raio:raio*escala,mat});
  r.passos.push({titulo,texto:`Conduza ${id} pela guia indicada; percurso estimado ${len(pts).toFixed(1)} cm. Confira a passagem e a tensão.`,fileira:r.passos.length,mao:'direita',ferramenta:'fio',acoes:[{tipo:'corda',alvo:id,guia:pts}],consumo:len(pts),material:mat});
 }
 function forma(fo,titulo,texto){r.passos.push({titulo,texto,fileira:r.passos.length,acoes:[],depois:e=>e.addForma(fo),consumo:0,material:'componente'});}
 function toro(x,y,z,R,rad,i,rot=[0,0,0]){return {tipo:'toro',c:S([x,y,z]),R:R*escala,r:rad*escala,cor:c(i),rot,mat:'metal'};}
 if(tipo==='Tranças'){
  const ordem=[0,1,2], pos=[-1,0,1]; for(let k=0;k<n;k++){let a=k%2===0?0:1,b=a+1;const old=ordem.slice();[ordem[a],ordem[b]]=[ordem[b],ordem[a]];for(let j=0;j<3;j++){const end=ordem.indexOf(old[j]);fio('F'+old[j],path(16,t=>[pos[j]+(pos[end]-pos[j])*(.5-.5*Math.cos(Math.PI*t)),5-(k+t)*10/n,(j===a?.4:j===b?-.4:0)*Math.sin(Math.PI*t)]),old[j],.13,`Cruzar faixa ${k+1}`);}}
 }else if(tipo==='Macramê'){
  r.formas.push({tipo:'cilindro',a:S([-5,5,0]),b:S([5,5,0]),r:.2*escala,cor:'#9f7952'});for(let j=0;j<4;j++)for(let k=0;k<n;k++){let x=j*2.5-3.75,y=4-k*8/n;fio('M'+j,path(32,t=>[x+.55*Math.sin(TAU*t),y-t*8/n,.35*Math.sin(2*TAU*t)]),j,.12,`Laçada decorativa ${k+1}`);}
 }else if(tipo==='Tricô'||tipo==='Crochê'){
  let last=null; for(let y=0;y<Math.min(n,12);y++){for(let j=0;j<n;j++){let x=-5+(y%2?n-1-j:j)*10/n, yy=4-y*.65;let p=path(24,t=>[x+.4*Math.sin(TAU*t),yy+.35*Math.cos(TAU*t),.24*Math.sin(TAU*t)]);if(last)p.unshift(last);fio('Lã',p,0,.09,`Laçada carreira ${y+1}, ponto ${j+1}`);last=p.at(-1);}}
 }else if(tipo==='Contas'||tipo==='Arame'){
  for(let i=0;i<n;i++){let a=TAU*i/n,x=4*Math.cos(a),y=4*Math.sin(a);forma(toro(x,y,0,tipo==='Contas'?.32:.62,.12,i,[i%2&&tipo==='Arame'?Math.PI/2:0,0,a]),`Posicionar ${tipo==='Contas'?'conta':'elo'} ${i+1}`,'Confira orientação, folga e possibilidade de montagem física.');}if(tipo==='Contas')fio('Linha',circle(0,0,0,4),0,.05,'Passar linha pelo conjunto');
 }else if(tipo==='Filtro dos sonhos'&&motorVersao>=12){
  r.revisaoGeometria=68;
  r.formas.push({...toro(0,0,0,5,.12,0),cor:'#6E472A'});
  let anchors=Array.from({length:n},(_,i)=>[5*Math.cos(TAU*i/n),5*Math.sin(TAU*i/n),0]);
  const rings=[];
  for(let k=0;k<5;k++){
   const mids=anchors.map(p=>{const a=Math.atan2(p[1],p[0])+Math.PI/n,rad=Math.hypot(p[0],p[1])*.72;return [rad*Math.cos(a),rad*Math.sin(a),0];});
   const pts=anchors.flatMap((p,i)=>[p,mids[i]]).concat([anchors[0]]);
   fio('Teia',pts,1,.045,`Volta ancorada ${k+1}`);
   rings.push({ancoras:anchors.map(S),meios:mids.map(S)});anchors=mids;
  }
  r.modelo={tipo:'teia-ancorada-v68',voltas:rings};
  r.nivel='Teia geométrica ancorada aos meios da volta anterior; transições e nós não certificados.';
 }else if(tipo==='Filtro dos sonhos'||tipo==='String art'){
  r.formas.push(toro(0,0,0,5,.12,0));let prev=null;for(let k=0;k<5;k++){let rad=5*Math.pow(Math.cos(Math.PI/n),k);let p=path(n,t=>[rad*Math.cos(TAU*t+k*Math.PI/n),rad*Math.sin(TAU*t+k*Math.PI/n),0]);if(prev)p.unshift(prev);fio('Teia',p,0,.045,`Volta ${k+1}`);prev=p.at(-1);}
 }else if(tipo==='Cerâmica'||tipo==='Torno'){
  let p=perfil(tipo,n,1); for(let i=0;i<n;i++){let [ra,y]=p[i],[rb,yy]=p[i+1];let fs=[];for(let j=0;j<32;j++){let a=TAU*j/32,b=TAU*(j+1)/32;let pt=(R,Y,A)=>S([R*Math.cos(A),Y,R*Math.sin(A)]);fs.push({tipo:'poligono',pts:[pt(ra,y,a),pt(ra,y,b),pt(rb,yy,b),pt(rb,yy,a)],cor:c(i),mat:tipo==='Torno'?'madeira':'tecido'});}r.passos.push({titulo:`Modelar faixa ${i+1}`,texto:'Formar o perfil radial. Superfície sem cálculo físico de espessura.',acoes:[],depois:e=>fs.forEach(f=>e.addForma(f))});}
 }else if(tipo==='Bordado'||tipo==='Tecelagem'||tipo==='Mosaico'||tipo==='Wire wrapping'||tipo==='Amigurumi'){
  if(tipo==='Mosaico'&&(motorVersao===12||motorVersao>=69)){
   r.revisaoGeometria=69;const d=8*escala/n,h=.25*escala;
   r.formas.push({tipo:'caixa',id:'base-mosaico',c:[0,0,-.15*escala],s:[8.3*escala,8.3*escala,.3*escala],cor:'#9f7952',mat:'madeira'});
   r.modelo={tipo:'mosaico-assentado-v69',passo:d,junta:d*.08,espessura:h};
   for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const id=`tessela:${x}:${y}`,center=[(x-(n-1)/2)*d,((n-1)/2-y)*d,h/2],start=[center[0],center[1],center[2]+2*escala],fo={tipo:'caixa',id,c:center,s:[d*.92,d*.92,h],cor:c((x+y)%cores.length)};
    r.passos.push({titulo:`Assentar peça ${x+1},${y+1}`,texto:'Descer perpendicularmente à base, mantendo a junta uniforme.',material:'tessela '+fo.cor,quantidade:1,fileira:y,ferramenta:'pinca',acoes:[{tipo:'gesto',alvo:id,guia:[start,center],preview:(e,t)=>{e.remover(id);e.addForma({...fo,c:[center[0],center[1],start[2]+(center[2]-start[2])*t]});}}],depois:e=>{e.remover(id);e.addForma(fo);},topologia:{tipo:'tessela',id,linha:y,coluna:x}});
   }
  }else if(tipo==='Mosaico'){for(let y=0;y<n;y++)for(let x=0;x<n;x++){let d=8/n;forma({tipo:'caixa',c:S([-4+x*d,-4+y*d,0]),s:S([d*.92,d*.92,.25]),cor:c((x+y)%cores.length)},`Assentar peça ${x+1},${y+1}`,'Manter junta uniforme.');}}
  if(tipo==='Bordado'){r.formas.push({tipo:'caixa',c:S([0,0,-.15]),s:S([10,10,.15]),cor:'#e8d7bf'});for(let i=0;i<n;i++){let a=TAU*i/n;fio('B'+i,path(28,t=>{let q=Math.sin(Math.PI*t)*4;return [q*Math.cos(a+.35*Math.sin(TAU*t)),q*Math.sin(a+.35*Math.sin(TAU*t)),.2*Math.sin(Math.PI*t)];}),i,.07,`Bordar pétala ${i+1}`);}}
  if(tipo==='Tecelagem'){for(let j=0;j<n;j++){let x=-4+j*8/(n-1);fio('U'+j,[[x,-4,0],[x,4,0]],j,.07,'Esticar urdume');}for(let i=0;i<n;i++){let y=-4+i*8/(n-1);fio('T'+i,path(n-1,t=>[-4+t*8,y,.18*Math.cos(Math.PI*(t*(n-1)+i))]),i,.07,`Tramar fileira ${i+1}`);}}
  if(tipo==='Wire wrapping'&&motorVersao>=12){
   r.revisaoGeometria=68;r.formas.push({tipo:'esfera',c:[0,0,0],r:2*escala,cor:c(1),mat:'vidro'});
   const helix=t=>{const p=.22+(Math.PI-.44)*t,a=TAU*n*t;return [2.15*Math.sin(p)*Math.cos(a),2.15*Math.cos(p),2.15*Math.sin(p)*Math.sin(a)];};
   for(let i=0;i<n;i++)fio('Arame',path(64,t=>helix((i+t)/n)),0,.06,`Enrolar volta ${i+1}`,'arame');
   r.modelo={tipo:'helice-esferica-v68',raio_pedra:2*escala,raio_eixo:2.15*escala,voltas:n};
   r.nivel='Hélice contínua com folga radial; não certifica fixação da pedra ou contato entre voltas.';
  }else if(tipo==='Wire wrapping'){r.formas.push({tipo:'esfera',c:[0,0,0],r:2*escala,cor:c(1),mat:'vidro'});for(let i=0;i<n;i++)fio('Arame',path(32,t=>{let a=TAU*t,b=TAU*(i+t)/n;return [2.15*Math.cos(a)*Math.cos(b),2.15*Math.sin(a),2.15*Math.cos(a)*Math.sin(b)];}),0,.06,`Enrolar volta ${i+1}`,'arame');}
  if(tipo==='Amigurumi'){for(let i=0;i<n;i++){let a=Math.PI*(i+.5)/n,R=3*Math.sin(a),y=3*Math.cos(a);fio('Lã',path(48,t=>[R*Math.cos(TAU*t),y+.12*Math.sin(TAU*t*8),R*Math.sin(TAU*t)]),i,.13,`Construir volta ${i+1}`,'lã');}}
 }else if(tipo==='Costura'){
  for(let i=0;i<n;i++){let x=-5+i*10/n;fio('Costura',[[x,0,0],[x+.2,.3,.2],[x+.4,0,0],[x+10/n,0,-.2]],0,.07,`Ponto ${i+1}`);}
 }else if(tipo==='Tie-dye'){
  // Mesmo índice angular controla a cor das faces e a prévia aberta. Não é solver de tecido.
  for(let i=0;i<n;i++){let a=TAU*i/n,b=TAU*(i+1)/n;forma({tipo:'poligono',pts:[[0,0,0],...path(16,t=>[5*Math.cos(a+(b-a)*t),5*Math.sin(a+(b-a)*t),0])].map(S),cor:c(i),mat:'fio'},`Tingir setor ${i+1}`,`Aplicar cor ${c(i)} no setor ${i+1}; volume requer calibração.`);}
  r.passos.push({titulo:'Abrir prévia',texto:'Visualização analítica da espiral; não prevê absorção real.',acoes:[],depois:e=>{e.formas=[];e.versao++;for(let y=-6;y<6;y+=.4)for(let x=-5;x<5;x+=.4){if(Math.abs(x)>2.8&&(y<2||y>5||Math.abs(x)>4.6))continue;if(y>5&&Math.abs(x)<1)continue;let a=Math.atan2(y,x)+Math.hypot(x,y)*1.5;let j=((Math.floor(a/TAU*n)%n)+n)%n;e.formas.push({tipo:'caixa',c:S([x,y,0]),s:S([.405,.405,.06]),cor:c(j)});}}});
 }
 return r;
}
export function receita(tipo,n=8,cores,escala=1,perfilCustom=null,motorVersao=12,opcoes=null,custom=null){const ajustes=custom?.ajustesV31;const base=ajustes?Object.fromEntries(Object.entries(custom).filter(([k])=>k!=='ajustesV31')):custom;const paleta=cores===undefined?referenciasAtelie()[tipo]?.cores?.slice():cores;const r=receitaBase(tipo,n,paleta,escala,perfilCustom,motorVersao,opcoes,base&&Object.keys(base).length?base:null);const v=ajustes?aplicarV31(r,ajustes):r;return aplicarMimetismo(v);}
export function manual(r){return {versao:1,tecnica:r.tipo,config:{n:r.n,cores:r.cores,escala:r.escala,perfil:r.perfil||null,motorVersao:r.revisaoGeometria||r.motorVersao||8,opcoes:r.tecidoConfig||r.costuraConfig||r.contasConfig||null,custom:r.custom||null},nivel:r.nivel, ...(r.tecidoConfig?{pigmento_relativo:r.modelo.pigmento}:{}), ...(r.costuraConfig?{sobreposicao_cm:r.modelo.sobreposicao_cm,perfuracoes:r.modelo.perfuracoes}:{}),consumo_cm:r.passos.reduce((s,p)=>s+(p.consumo||0),0),passos:r.passos.map(({titulo,texto,consumo,material,topologia})=>({titulo,texto,consumo,material,topologia}))};}
export function aprender(g,r,nota,medido){if(!Number.isFinite(nota)||nota<1||nota>5)throw Error('Nota 1–5');g ||= {nos:{},arestas:{},episodios:[],calibracao:{}};g.episodios ||= [];g.calibracao ||= {};let m=manual(r),id='tecnica:'+r.tipo;function no(k,t){g.nos[k] ||= {tipo:t,usos:0,nota:0};let a=g.nos[k];a.nota=(a.nota*a.usos+nota)/(++a.usos);return k;}no(id,'tecnica');for(let p of m.passos){let k=no('acao:'+p.titulo,'acao'),edge=id+'|'+k;g.arestas[edge]=(g.arestas[edge]||0)+1;}g.episodios.push({id:Date.now(),config:m.config,tecnica:r.tipo,nota,previsto:m.consumo_cm,medido});if(m.consumo_cm>0&&Number.isFinite(medido)&&medido>0){let a=g.calibracao[id]||{n:0,fator:1};a.fator=(a.fator*a.n+medido/m.consumo_cm)/(++a.n);g.calibracao[id]=a;}return g;}
