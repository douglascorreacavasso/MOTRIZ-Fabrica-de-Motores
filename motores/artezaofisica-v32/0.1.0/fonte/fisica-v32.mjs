// Auditoria e movimento conservador de eixos de receitas reais; cm, tempo adimensional.
import {distanciaSegmentos} from './fisica-v10.mjs';
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i])), sub=(a,b)=>a.map((x,i)=>x-b[i]);
const EPS=1e-6,MAX=16000;
export function prepararFios(entrada,{fracao=.55}={}){
 if(!Array.isArray(entrada)||entrada.length>200||!Number.isFinite(fracao)||fracao<.2||fracao>1)throw Error('Conjunto ou fração de núcleo inválido');
 let ids=new Set(),total=0;return entrada.map(f=>{if(typeof f.id!=='string'||ids.has(f.id)||!Number.isFinite(f.raio)||f.raio<=0||f.raio>20||!Array.isArray(f.pontos)||f.pontos.some(p=>!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isFinite(x)||Math.abs(x)>1e4)))throw Error('Fio inválido');ids.add(f.id);let p=f.pontos.filter((p,i)=>!i||dist(p,f.pontos[i-1])>EPS).map(p=>p.slice());if(p.length<2)throw Error('Eixo degenerado');total+=p.length;if(total>MAX)throw Error('Mais de 16 mil pontos: selecione uma região');let arc=[0];for(let i=1;i<p.length;i++)arc.push(arc[i-1]+dist(p[i],p[i-1]));return {id:f.id,pontos:p,raio:f.raio,nucleo:f.raio*fracao,arc,fechado:p.length>3&&dist(p[0],p.at(-1))<EPS};});
}
// Pairs with arc separation <= 1.5 * sum of outer radii are adjacent by convention.
// Rest arc, not moving geometry, defines exclusions. Closed seam handled circularly.
function local(f,a,b){let gap=Math.max(0,Math.max(f.arc[a],f.arc[b])-Math.min(f.arc[a+1],f.arc[b+1]));if(f.fechado)gap=Math.min(gap,Math.max(0,f.arc.at(-1)-Math.max(f.arc[a+1],f.arc[b+1])+Math.min(f.arc[a],f.arc[b])));return gap<=3*f.raio;}
export function certificarConjunto(fs,A,B,{limite=600000,detalhes=80}={}){
 if(!Number.isInteger(limite)||limite<1||limite>2000000||!Number.isInteger(detalhes)||detalhes<0||detalhes>1000||!Array.isArray(A)||!Array.isArray(B)||A.length!==fs.length||B.length!==fs.length)throw Error('Transição inválida');
 let segs=[],raios=A.map((p,k)=>p.map(()=>fs[k].raio));for(let k=0;k<fs.length;k++){let f=fs[k];if(A[k].length!==f.pontos.length||B[k].length!==f.pontos.length)throw Error('Topologia mudou');for(let i=0;i<A[k].length;i++)for(let p of [A[k][i],B[k][i]])if(!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isFinite(x)||Math.abs(x)>1e4))throw Error('Coordenada inválida');if(f.fechado&&(dist(A[k][0],A[k].at(-1))>EPS||dist(B[k][0],B[k].at(-1))>EPS))throw Error('Costura de elo aberta');for(let i=0;i<A[k].length-1;i++){let a=A[k][i],b=A[k][i+1],c=B[k][i],d=B[k][i+1];segs.push({k,i,a,b,c,d,r:f.raio,n:f.nucleo,min:a.map((_,j)=>Math.min(a[j],b[j],c[j],d[j])-f.raio-EPS),max:a.map((_,j)=>Math.max(a[j],b[j],c[j],d[j])+f.raio+EPS)});}}
 segs.sort((a,b)=>a.min[0]-b.min[0]);let comparacoes=0,pares=0,excluidos=0,autocontatos=0,intercontatos=0,nucleos=0,incertos=0,comprimidos=0,contatos=[],truncado=false;
 outer:for(let i=0;i<segs.length;i++){let a=segs[i];for(let j=i+1;j<segs.length&&segs[j].min[0]<=a.max[0];j++){if(++comparacoes>limite){truncado=true;break outer;}let b=segs[j];if(a.k===b.k&&local(fs[a.k],a.i,b.i)){excluidos++;continue;}if([1,2].some(q=>a.max[q]<b.min[q]||b.max[q]<a.min[q]))continue;pares++;
 let d0=distanciaSegmentos(a.a,a.b,b.a,b.b).d,d1=distanciaSegmentos(a.c,a.d,b.c,b.d).d;
 // Remove a common translation; remaining endpoint displacement bounds the relative motion.
 let ds=[sub(a.c,a.a),sub(a.d,a.b),sub(b.c,b.a),sub(b.d,b.b)],u=ds[0],delta=Math.max(dist(ds[0],u),dist(ds[1],u))+Math.max(dist(ds[2],u),dist(ds[3],u)),lower=Math.min(d0,d1)-delta/2,core=a.n+b.n,outer=a.r+b.r;
 if(lower<core+EPS){if(Math.min(d0,d1)<core+EPS)nucleos++;else incertos++;if(a.k===b.k)autocontatos++;else intercontatos++;if(contatos.length<detalhes)contatos.push({a:fs[a.k].id,b:fs[b.k].id,i:a.i,j:b.i,d0,d1,lower,core,tipo:Math.min(d0,d1)<core+EPS?'nucleo':'incerto'});continue;}
 if(lower<outer+EPS){comprimidos++;let frac=Math.max(0,Math.min(1,(lower-EPS-core)/Math.max(EPS,outer-core)));for(let s of [a,b]){let rr=s.n+(s.r-s.n)*frac;for(let h of [s.i,s.i+1])raios[s.k][h]=Math.min(raios[s.k][h],rr);}}
 }}
 // Same radius on both copies of a closed seam.
 for(let k=0;k<fs.length;k++)if(fs[k].fechado)raios[k][0]=raios[k][raios[k].length-1]=Math.min(raios[k][0],raios[k].at(-1));
 return {ok:!truncado&&!nucleos&&!incertos,truncado,segmentos:segs.length,comparacoes:Math.min(comparacoes,limite),pares,excluidos,autocontatos,intercontatos,nucleos,incertos,comprimidos,contatos,raios};
}

// V72: obstáculos estáticos, primitivas analíticas. Comprimentos em cm.
// Distância assinada 1-Lipschitz; limites por subdivisão do segmento em movimento.
const clamp72=(v,a,b)=>Math.max(a,Math.min(b,v));
const vec72=p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite);
const dot72=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const mix72=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
function inverseXYZ72(p,rot){
 let [x,y,z]=p,[a,b,c]=rot;
 // Inverso de Rx Ry Rz (Euler XYZ do Three.js): aplicar Rx^-1, Ry^-1, Rz^-1.
 [y,z]=[y*Math.cos(a)+z*Math.sin(a),-y*Math.sin(a)+z*Math.cos(a)];
 [x,z]=[x*Math.cos(b)-z*Math.sin(b),x*Math.sin(b)+z*Math.cos(b)];
 [x,y]=[x*Math.cos(c)+y*Math.sin(c),-x*Math.sin(c)+y*Math.cos(c)];
 return [x,y,z];
}
export function extrairRigidosV72(estado){
 const obstaculos=[],ignorados=[];
 for(const [i,f] of (estado.formas||[]).entries()){
  const id=String(f.id??'forma:'+i);
  if(['fio','la','lã','tecido','pena','fantasma'].includes(f.mat)){ignorados.push({id,motivo:'material flexível/visual'});continue;}
  if(f.tipo==='esfera'&&!f.escala)obstaculos.push({id,tipo:f.tipo,c:f.c,r:f.r});
  else if(f.tipo==='cilindro'&&(f.r2==null||f.r2===f.r))obstaculos.push({id,tipo:f.tipo,a:f.a,b:f.b,r:f.r});
  else if(f.tipo==='caixa')obstaculos.push({id,tipo:f.tipo,c:f.c,s:f.s,rot:f.rot||[0,0,0]});
  else if(f.tipo==='toro')obstaculos.push({id,tipo:f.tipo,c:f.c,R:f.R,r:f.r,rot:f.rot||[0,0,0]});
  else ignorados.push({id,motivo:'forma não suportada'});
 }
 for(const [id,o] of (estado.objetos||[]))if(o.visivel!==false)ignorados.push({id,motivo:'objeto composto/transformado não suportado'});
 return {obstaculos:structuredClone(obstaculos),ignorados};
}
export function distanciaRigidoV72(p,o){
 if(o.tipo==='esfera')return dist(p,o.c)-o.r;
 if(o.tipo==='cilindro'){
  const ab=sub(o.b,o.a),L=Math.hypot(...ab),u=ab.map(x=>x/L),v=sub(p,o.a),h=dot72(v,u);
  const q=[Math.hypot(...v.map((x,i)=>x-h*u[i]))-o.r,Math.abs(h-L/2)-L/2];
  return Math.hypot(...q.map(x=>Math.max(0,x)))+Math.min(0,Math.max(...q));
 }
 const q=inverseXYZ72(sub(p,o.c),o.rot||[0,0,0]);
 if(o.tipo==='toro')return Math.hypot(Math.hypot(q[0],q[1])-o.R,q[2])-o.r;
 const d=q.map((x,i)=>Math.abs(x)-o.s[i]/2);
 return Math.hypot(...d.map(x=>Math.max(0,x)))+Math.min(0,Math.max(...d));
}
export function certificarRigidosV72(fs,A,B,obs,{limite=200000,profundidade=14}={}){
 if(!Array.isArray(obs)||obs.length>1000||!Number.isInteger(limite)||limite<1||limite>2000000||!Number.isInteger(profundidade)||profundidade<0||profundidade>20)throw Error('Limites rígidos inválidos');
 const pos=x=>Number.isFinite(x)&&x>0;
 for(const o of obs){
  if(!o||!['esfera','cilindro','caixa','toro'].includes(o.tipo))throw Error('Obstáculo inválido');
  if(o.tipo==='cilindro'){if(!vec72(o.a)||!vec72(o.b)||dist(o.a,o.b)<EPS||!pos(o.r))throw Error('Cilindro inválido');}
  else if(!vec72(o.c)||(o.rot&&!vec72(o.rot))||(o.tipo==='caixa'?(!vec72(o.s)||!o.s.every(pos)):!pos(o.r))||(o.tipo==='toro'&&(!pos(o.R)||o.R<=o.r)))throw Error('Forma rígida inválida');
 }
 let avaliacoes=0,pares=0,conflitos=0,incertos=0,truncado=false,detalhes=[];
 outer:for(let k=0;k<fs.length;k++)for(let i=1;i<A[k].length;i++)for(const o of obs){
  pares++;
  const a=A[k][i-1],b=A[k][i],c=B[k][i-1],d=B[k][i],r=fs[k].raio+EPS;
  // Bilinear: todo ponto do retângulo paramétrico está no fecho convexo dos quatro cantos.
  const P=(u,t)=>mix72(mix72(a,b,u),mix72(c,d,u),t);
  const check=(u0,u1,t0,t1,depth)=>{
   if(avaliacoes>=limite){truncado=true;return 'incerto';}
   const um=(u0+u1)/2,tm=(t0+t1)/2,p=P(um,tm);
   const g=distanciaRigidoV72(p,o)-r;avaliacoes++;
   if(g<0)return 'conflito';
   const corners=[P(u0,t0),P(u1,t0),P(u0,t1),P(u1,t1)];
   if(g>=Math.max(...corners.map(q=>dist(p,q))))return 'livre';
   if(depth>=profundidade)return 'incerto';
   const du=Math.max(dist(corners[0],corners[1]),dist(corners[2],corners[3])),dt=Math.max(dist(corners[0],corners[2]),dist(corners[1],corners[3]));
   const left=du>=dt?check(u0,um,t0,t1,depth+1):check(u0,u1,t0,tm,depth+1);
   if(left!=='livre')return left;
   return du>=dt?check(um,u1,t0,t1,depth+1):check(u0,u1,tm,t1,depth+1);
  };
  const result=check(0,1,0,1,0);
  if(result!=='livre'){if(result==='conflito')conflitos++;else incertos++;if(detalhes.length<80)detalhes.push({fio:fs[k].id,segmento:i-1,objeto:o.id,tipo:result});}
  if(truncado)break outer;
 }
 return {ok:!truncado&&!conflitos&&!incertos,avaliacoes,pares,conflitos,incertos,truncado,detalhes};
}

// Máscara de indução por comprimento de arco material. Região nula = modo original.
export function pesoInducao(u,regiao){
 if(!regiao)return Math.sin(Math.PI*u);
 const d=Math.abs(u-regiao.centro)/regiao.meiaLargura;
 return d>=1?0:Math.cos(Math.PI*d/2)**2;
}
export function simularReceita(entrada,{fracao=.55,amplitude=.04,quadros=12,iteracoes=12,limite=600000,regiao=null,modo='pulso',eixo=1,obstaculos=[],ignorados=[]}={}){
 if(!['pulso','compactar','compactar-soltar'].includes(modo)||![0,1,2].includes(eixo))throw Error('Modo de indução inválido');
 if(regiao!==null&&(!regiao||!Number.isFinite(regiao.centro)||regiao.centro<0||regiao.centro>1||!Number.isFinite(regiao.meiaLargura)||regiao.meiaLargura<.05||regiao.meiaLargura>.5))throw Error('Região de indução inválida');
 if(!Number.isFinite(amplitude)||amplitude<0||amplitude>.5||!Number.isInteger(quadros)||quadros<1||quadros>30||!Number.isInteger(iteracoes)||iteracoes<1||iteracoes>40)throw Error('Parâmetros inválidos');let fs=prepararFios(entrada,{fracao}),A=fs.map(f=>f.pontos),ini=certificarConjunto(fs,A,A,{limite}),frames=[],rejeitados=0,aceitos=0,comparacoes=ini.comparacoes,erroMax=0;let status='sem_fios';
 const rigid=(X,Y)=>certificarRigidosV72(fs,X,Y,obstaculos,{limite:Math.min(limite,200000)});
 const rigInicial=rigid(A,A);let rigAvaliacoes=rigInicial.avaliacoes,rigRecusas=0,rigUltima=null;
 // Plano comum a todo o conjunto, fixo no espaço de repouso.
 const valores=fs.flatMap(f=>f.pontos.map(p=>p[eixo]));
 const min=valores.length?Math.min(...valores):0,max=valores.length?Math.max(...valores):0;
 const plano=(min+max)/2,semiespessura=(max-min)/2;
 const fase=t=>{const u=modo==='compactar-soltar'?Math.min(1,2*Math.min(t,1-t)):t;return u*u*(3-2*u);};
 const store=(t,P,q,erro=0)=>{if(frames.length){let old=frames.at(-1);old.raios=old.raios.map((r,k)=>r.map((x,i)=>Math.min(x,q.raios[k][i])));}frames.push({t,eixos:structuredClone(P),raios:structuredClone(q.raios),comprimidos:q.comprimidos,erro});};
 if(fs.length){store(0,A,ini);status=ini.truncado?'limite_auditoria':!ini.ok?'geometria_inicial_insegura':'concluido';if(!rigInicial.ok)status=rigInicial.truncado?'limite_auditoria':'obstaculo_inicial';if(ini.ok&&rigInicial.ok&&A.reduce((s,p)=>s+p.length,0)>1600)status='limite_movimento';}
 const pesos=fs.map(f=>f.arc.map((a,i)=>i===0||i===f.arc.length-1?0:pesoInducao(a/f.arc.at(-1),regiao)));
 const fixed=(k,i)=>i===0||i===A[k].length-1||(regiao!==null&&pesos[k][i]===0); // não deslocar material fora da região selecionada
 const fixos=pesos.map((p,k)=>p.flatMap((_,i)=>fixed(k,i)?[i]:[]));
 const tentar=(a,b,depth)=>{let B=structuredClone(A),d=amplitude*(modo==='pulso'?Math.sin(Math.PI*b)-Math.sin(Math.PI*a):fase(b)-fase(a));
 for(let k=0;k<B.length;k++)for(let i=1;i<B[k].length-1;i++)if(!fixed(k,i)){
  if(modo==='pulso')B[k][i][1]-=d*pesos[k][i];
  else if(semiespessura>EPS){
   const fator=(fs[k].pontos[i][eixo]-plano)/semiespessura;
   B[k][i][eixo]-=d*pesos[k][i]*fator;
  }
 }
 for(let j=0;j<iteracoes;j++)for(let k=0;k<B.length;k++)for(let i=0;i<B[k].length-1;i++){let p=B[k][i],q=B[k][i+1],L=dist(p,q),rest=fs[k].arc[i+1]-fs[k].arc[i],w=+!fixed(k,i),v=+!fixed(k,i+1);if(L<EPS||w+v===0)continue;let s=(L-rest)/L/(w+v),u=sub(q,p);for(let h=0;h<3;h++){p[h]+=w*s*u[h];q[h]-=v*s*u[h];}}
 let err=0;for(let k=0;k<B.length;k++)for(let i=1;i<B[k].length;i++){let rest=fs[k].arc[i]-fs[k].arc[i-1];err=Math.max(err,Math.abs(dist(B[k][i],B[k][i-1])-rest)/rest);}let q=certificarConjunto(fs,A,B,{limite});comparacoes+=q.comparacoes;
 const rq=q.ok&&err<=.05?rigid(A,B):null;if(rq){rigAvaliacoes+=rq.avaliacoes;if(!rq.ok){rigRecusas++;rigUltima=rq;}}
 if(q.ok&&err<=.05&&rq?.ok){A=B;aceitos++;erroMax=Math.max(erroMax,err);store(b,A,q,err);return true;}rejeitados++;if(q.truncado||rq?.truncado||depth>=3)return false;let m=(a+b)/2;return tentar(a,m,depth+1)&&tentar(m,b,depth+1);};
 if(status==='concluido')for(let j=1;j<=quadros;j++)if(!tentar((j-1)/quadros,j/quadros,0)){status='movimento_interrompido';break;}
 // Indicadores geométricos, não força em newtons nem pressão em pascals.
 const medir=P=>{let soma=0,peso=0;
 for(let k=0;k<P.length;k++)for(let i=0;i<P[k].length;i++){
  const w=pesos[k][i];soma+=w*Math.abs(P[k][i][eixo]-plano);peso+=w;
 }
 return peso?soma/peso:0;};
 const inicialDist=medir(fs.map(f=>f.pontos));
 for(const f of frames){
  f.distanciaMediaPlano=medir(f.eixos);
  f.compactacaoRelativa=inicialDist>EPS?1-f.distanciaMediaPlano/inicialDist:0;
  f.inducaoSolicitada=modo==='pulso'?Math.sin(Math.PI*f.t):fase(f.t);
 }
 const compactacaoMax=frames.reduce((m,f)=>Math.max(m,f.compactacaoRelativa),0);
 return {status,completo:status==='concluido',rigidos:{quantidade:obstaculos.length,ignorados,initial:rigInicial,avaliacoes:rigAvaliacoes,recusas:rigRecusas,ultimaRecusa:rigUltima},modo,eixo,plano,compactacaoMax,compactacaoFinal:frames.at(-1)?.compactacaoRelativa??0,regiao:regiao?{...regiao}:null,fixos,pesos,fios:fs.map(f=>({id:f.id,raio:f.raio,nucleo:f.nucleo,fechado:f.fechado,nos:f.pontos.length})),nos:fs.reduce((s,f)=>s+f.pontos.length,0),inicial:{...ini,raios:undefined},frames,aceitos,rejeitados,comparacoes,erroMax,escopo:'Cápsulas de eixos da receita, autocontato não local e contato entre fios. Exclui vizinhança por arco de repouso; não prova colisão de faces, contato com ferramentas móveis ou formas não suportadas, atrito ou material calibrado. Não altera o projeto.'};
}
