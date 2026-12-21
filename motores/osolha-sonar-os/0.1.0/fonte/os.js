// OS · Olha Sonar — desenho das vistas do protótipo (Claude, 16/11/2026).
// Dados de EXEMPLO gerados por física simples (tempo de voo + feixe gaussiano + ruído), não por modelo de IA.
// Cena do exemplo (passada 0187): copo (cilindro Ø72 mm), caixa de madeira (face plana), papel dobrado em V e a parede do fundo.
const OS=(()=>{
const RAD=Math.PI/180, C_SOM=331.3+0.606*21.4; // 344,3 m/s a 21,4 °C
const VIR=[[68,1,84],[72,40,120],[62,74,137],[49,104,142],[38,130,142],[31,158,137],[53,183,121],[109,205,89],[180,222,44],[253,231,37]];
const CIV=[[0,32,77],[0,52,110],[57,72,108],[87,92,109],[113,113,120],[138,135,121],[166,157,117],[196,181,107],[228,207,89],[253,234,69]];
const CINZA=[[4,6,10],[255,255,255]];
function cmap(t,m){t=Math.max(0,Math.min(1,t));const n=m.length-1,i=Math.min(n-1,Math.floor(t*n)),f=t*n-i,a=m[i],b=m[i+1];return[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f]}
let semente=29;const rnd=()=>{semente=(semente*16807)%2147483647;return semente/2147483647};
// ---------- cena ----------
const CENA={copo:{cx:-85.3,cy:262.5,R:36},caixa:{c:[130,357]},v:{vert:[6.6,189.9]},parede:560};
const P=[];
(function montar(){
 const cp=CENA.copo;for(let k=0;k<120;k++){const a=k/120*2*Math.PI,x=cp.cx+cp.R*Math.cos(a),y=cp.cy+cp.R*Math.sin(a),d=Math.hypot(x,y),f=-(Math.cos(a)*x+Math.sin(a)*y)/d;if(f>0)P.push([x,y,.55*Math.pow(f,5)])}
 const u=[Math.sin(20*RAD),Math.cos(20*RAD)];let t=[u[1],-u[0]];const g=10*RAD;t=[t[0]*Math.cos(g)-t[1]*Math.sin(g),t[0]*Math.sin(g)+t[1]*Math.cos(g)];
 const c=CENA.caixa.c,a1=[c[0]-59*t[0],c[1]-59*t[1]],a2=[c[0]+59*t[0],c[1]+59*t[1]];CENA.caixa.a=a1;CENA.caixa.b=a2;
 seg(a1,a2,1.0,70);P.push([a1[0]+80*u[0],a1[1]+80*u[1],.12]);P.push([a2[0]+80*u[0],a2[1]+80*u[1],.1]);
 const V=CENA.v.vert,e1=[V[0]-55*Math.sin(-33*RAD),V[1]-55*Math.cos(-33*RAD)],e2=[V[0]-55*Math.sin(37*RAD),V[1]-55*Math.cos(37*RAD)];CENA.v.e1=e1;CENA.v.e2=e2;
 seg(V,e1,.25,30);seg(V,e2,.25,30);P.push([V[0],V[1],.95]);
 P.push([2*V[0],2*V[1],.13]); // eco fantasma: segunda volta entre o sensor e o vinco (2 × 190 mm)
 seg([-330,CENA.parede],[330,CENA.parede],.3,120);
 function seg(p,q,amp,n){const nx=-(q[1]-p[1]),ny=q[0]-p[0],L=Math.hypot(nx,ny);for(let k=0;k<=n;k++){const s=k/n,x=p[0]+(q[0]-p[0])*s,y=p[1]+(q[1]-p[1])*s,d=Math.hypot(x,y),f=Math.abs((nx*x+ny*y)/(L*d));P.push([x,y,amp*(.06+Math.pow(f,10))/(n/40)])}}
})();
const NA=181,NR=301,SR=5,SA=3.4;const F=new Float32Array(NA*NR),VAR=new Float32Array(NA*NR);
(function campo(){
 for(const[x,y,a]of P){const r=Math.hypot(x,y),th=Math.atan2(x,y)/RAD;const i0=Math.max(0,Math.floor((th+45-12)*2)),i1=Math.min(NA-1,Math.ceil((th+45+12)*2)),j0=Math.max(0,Math.floor((r-22)/2)),j1=Math.min(NR-1,Math.ceil((r+22)/2));
  for(let i=i0;i<=i1;i++){const dt=(i/2-45)-th,ea=Math.exp(-dt*dt/(2*SA*SA))+.04*Math.exp(-((Math.abs(dt)-9)**2)/4);for(let j=j0;j<=j1;j++){const dr=j*2-r;F[i*NR+j]+=a*ea*Math.exp(-dr*dr/(2*SR*SR))}}}
 for(let i=0;i<NA;i++)for(let j=0;j<NR;j++){const r=j*2,k=i*NR+j;F[k]=F[k]*(.72+.56*rnd())+.004+.006*rnd()+1.4*Math.exp(-r/9);
  const th=i/2-45;let h=0;for(const e of[CENA.v.e1,CENA.v.e2]){const rx=(Math.hypot(e[0],e[1])+190)/2,tx=Math.atan2(e[0],e[1])/RAD;h+=Math.exp(-((r-rx)**2)/200-((th-tx)**2)/18)}
  VAR[k]=.05*rnd()*Math.sqrt(F[k])+.55*h}
})();
let FMAX=0;for(let k=0;k<F.length;k++){const r=(k%NR)*2;if(r>30&&F[k]>FMAX)FMAX=F[k]}
const db=k=>20*Math.log10(F[k]/FMAX+1e-5);
const val=(i,j)=>Math.max(0,Math.min(1,(db(i*NR+j)+42)/42));
function amostra(th,r){const i=Math.round((th+45)*2),j=Math.round(r/2);if(i<0||i>=NA||j<0||j>=NR)return null;return i*NR+j}
// ---------- leque ----------
function leque(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),modo=cv.dataset.modo||'bscan';
 const sc=Math.min((W-24)/848,(H-28)/600),ox=W/2,oy=H-14;cv._g={sc,ox,oy};
 const img=ctx.createImageData(W,H),d=img.data;
 for(let py=0;py<H;py++)for(let px=0;px<W;px++){const x=(px-ox)/sc,y=(oy-py)/sc,r=Math.hypot(x,y),th=Math.atan2(x,y)/RAD,o=(py*W+px)*4;
  if(r>600||Math.abs(th)>45||y<0){d[o+3]=0;continue}const k=amostra(th,r);if(k==null){d[o+3]=0;continue}const i=Math.floor(k/NR),j=k%NR;let c;
  if(modo=='bscan'){c=cmap(val(i,j),VIR)}
  else if(modo=='densidade'){let s=0,n=0;for(let a=-6;a<=6;a+=2)for(let b=-8;b<=8;b+=2){const ii=i+a,jj=j+b;if(ii>=0&&ii<NA&&jj>=8&&jj<NR){n++;if(val(ii,jj)>.5)s++}}c=cmap(Math.pow(s/n,.6),CIV)}
  else if(modo=='bordas'||modo=='geometria'){const gx=(i>0&&i<NA-1)?val(i+1,j)-val(i-1,j):0,gy=(j>0&&j<NR-1)?val(i,j+1)-val(i,j-1):0;const g=Math.min(1,Math.hypot(gx,gy)*2.2);c=cmap(modo=='geometria'?g*.55:g,CINZA)}
  else if(modo=='variacao'){c=cmap(Math.min(1,VAR[k]*1.6),CIV)}
  else if(modo=='superficie'){c=cmap(val(i,j)*.55,VIR)}
  else c=cmap(val(i,j),VIR);
  d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}
 ctx.putImageData(img,0,0);
 if(cv.dataset.grade!=='0')grade(ctx,cv._g,W);
 if(modo=='geometria')geometria(ctx,cv._g);
 if(modo=='superficie')superficie(ctx,cv._g);
 if(cv.dataset.mascara)mascara(ctx,cv._g,cv.dataset.mascara);
 if(cv.dataset.feixe){const a=+cv.dataset.feixe*RAD,g=cv._g;ctx.strokeStyle='rgba(255,255,255,.75)';ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(g.ox,g.oy);ctx.lineTo(g.ox+600*g.sc*Math.sin(a),g.oy-600*g.sc*Math.cos(a));ctx.stroke();ctx.setLineDash([])}
}
const P2=(g,x,y)=>[g.ox+x*g.sc,g.oy-y*g.sc];
function grade(ctx,g,W){ctx.strokeStyle='rgba(186,230,253,.18)';ctx.fillStyle='rgba(186,230,253,.6)';ctx.lineWidth=1;ctx.font=(W>500?11:9)+'px Consolas,monospace';
 for(let r=100;r<=600;r+=100){ctx.beginPath();ctx.arc(g.ox,g.oy,r*g.sc,(-90-45)*RAD,(-90+45)*RAD);ctx.stroke();const[x,y]=P2(g,r*Math.sin(45*RAD),r*Math.cos(45*RAD));if(W>300)ctx.fillText(r+' mm',x+3,y+3)}
 for(let a=-45;a<=45;a+=15){ctx.beginPath();ctx.moveTo(g.ox,g.oy);const[x,y]=P2(g,600*Math.sin(a*RAD),600*Math.cos(a*RAD));ctx.lineTo(x,y);ctx.stroke();if(W>500)ctx.fillText(a+'°',x-10,y-4)}
 ctx.fillStyle='#2dd4bf';ctx.beginPath();ctx.arc(g.ox,g.oy,4,0,7);ctx.fill()}
function rotulo(ctx,x,y,t,cor,baixo){ctx.font='11.5px Segoe UI, sans-serif';const w=ctx.measureText(t).width+10;ctx.fillStyle='rgba(1,10,18,.82)';ctx.fillRect(x,y-13,w,17);ctx.strokeStyle=cor;ctx.lineWidth=1;if(baixo)ctx.setLineDash([3,2]);ctx.strokeRect(x,y-13,w,17);ctx.setLineDash([]);ctx.fillStyle='#fff';ctx.fillText(t,x+5,y)}
function linha(ctx,a,b,cor,larg,trac){ctx.strokeStyle=cor;ctx.lineWidth=larg||2;ctx.setLineDash(trac?[6,4]:[]);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();ctx.setLineDash([])}
function mascara(ctx,g,nivel){const cp=CENA.copo,[cx,cy]=P2(g,cp.cx,cp.cy),R=cp.R*g.sc,cheio=nivel!=='leve';
 // C1 cilindro
 ctx.strokeStyle='#fbbf24';ctx.lineWidth=2;ctx.beginPath();ctx.arc(cx,cy,R+3,0,7);ctx.stroke();
 if(cheio)rotulo(ctx,cx-R-150,cy-R-6,'C1 · cilindro Ø 72 mm · 82%','#fbbf24');
 // P1 plano
 const a=P2(g,...CENA.caixa.a),b=P2(g,...CENA.caixa.b);linha(ctx,a,b,'#f472b6',3);
 for(const p of[a,b]){ctx.fillStyle='#f472b6';ctx.fillRect(p[0]-3,p[1]-3,6,6)}
 if(cheio)rotulo(ctx,b[0]-20,b[1]-14,'P1 · plano 118 mm · 91%','#f472b6');
 // V1 vinco
 const V=P2(g,...CENA.v.vert),e1=P2(g,...CENA.v.e1),e2=P2(g,...CENA.v.e2);linha(ctx,V,e1,'#a78bfa',2);linha(ctx,V,e2,'#a78bfa',2);
 ctx.strokeStyle='#a78bfa';ctx.beginPath();const a1=Math.atan2(e1[1]-V[1],e1[0]-V[0]),a2=Math.atan2(e2[1]-V[1],e2[0]-V[0]);ctx.arc(V[0],V[1],16,Math.min(a1,a2),Math.max(a1,a2));ctx.stroke();
 if(cheio)rotulo(ctx,V[0]+22,V[1]-26,'V1 · vinco 70° · 64%','#a78bfa');
 if(!cheio)return;
 // distâncias
 const c2=P2(g,...CENA.caixa.c);linha(ctx,[cx,cy],c2,'#e2e8f0',1.3,true);rotulo(ctx,(cx+c2[0])/2-24,(cy+c2[1])/2-6,'235 mm','#e2e8f0');
 linha(ctx,[g.ox,g.oy],V,'#2dd4bf',1.3,true);rotulo(ctx,g.ox-150,(g.oy+V[1])/2+30,'190 mm · ida-volta 1,104 ms','#2dd4bf');
 // fantasma
 const fp=P2(g,2*CENA.v.vert[0],2*CENA.v.vert[1]);ctx.strokeStyle='#94a3b8';ctx.setLineDash([4,4]);ctx.beginPath();ctx.arc(fp[0],fp[1],14,0,7);ctx.stroke();ctx.setLineDash([]);
 rotulo(ctx,fp[0]-232,fp[1]-14,'eco fantasma? 2 × 190 mm · 18%','#94a3b8',true);
 // parede e zona cega
 const pw=P2(g,-60,CENA.parede);rotulo(ctx,pw[0],pw[1]-6,'fundo · 560 mm','#38bdf8');
 ctx.strokeStyle='rgba(248,113,113,.7)';ctx.setLineDash([2,3]);ctx.beginPath();ctx.arc(g.ox,g.oy,25*g.sc,(-135)*RAD,(-45)*RAD);ctx.stroke();ctx.setLineDash([]);
}
function geometria(ctx,g){const cp=CENA.copo,[cx,cy]=P2(g,cp.cx,cp.cy);ctx.strokeStyle='#fbbf24';ctx.lineWidth=1.6;ctx.beginPath();ctx.arc(cx,cy,cp.R*g.sc,0,7);ctx.stroke();
 const a=P2(g,...CENA.caixa.a),b=P2(g,...CENA.caixa.b);const dx=b[0]-a[0],dy=b[1]-a[1];linha(ctx,[a[0]-dx*.6,a[1]-dy*.6],[b[0]+dx*.6,b[1]+dy*.6],'#f472b6',1.4);
 const V=P2(g,...CENA.v.vert),e1=P2(g,...CENA.v.e1),e2=P2(g,...CENA.v.e2);for(const e of[e1,e2])linha(ctx,[V[0]+(V[0]-e[0])*.4,V[1]+(V[1]-e[1])*.4],[e[0]-(V[0]-e[0])*.5,e[1]-(V[1]-e[1])*.5],'#a78bfa',1.4);
 const w1=P2(g,-200,CENA.parede),w2=P2(g,200,CENA.parede);linha(ctx,w1,w2,'#38bdf8',1.2,true)}
function superficie(ctx,g){ctx.strokeStyle='#e0f2fe';ctx.lineWidth=1.2;const seta=(p,ang)=>{const[x,y]=P2(g,...p),L=14,ex=x+L*Math.cos(ang),ey=y+L*Math.sin(ang);linha(ctx,[x,y],[ex,ey],'#e0f2fe',1.2)};
 const cp=CENA.copo;for(let k=0;k<7;k++){const a=(200+k*15)*RAD;const p=[cp.cx+cp.R*Math.cos(a),cp.cy+cp.R*Math.sin(a)];seta(p,-a)}
 const A=CENA.caixa.a,B=CENA.caixa.b;for(let k=0;k<6;k++){const s=k/5,p=[A[0]+(B[0]-A[0])*s,A[1]+(B[1]-A[1])*s];seta(p,Math.atan2(-(B[0]-A[0]),-(B[1]-A[1]))+Math.PI)}
 const[a,b]=[P2(g,...CENA.caixa.a),P2(g,...CENA.caixa.b)];rotulo(ctx,b[0]-30,b[1]-14,'plana · rugosidade baixa','#f472b6');
 const[cx,cy]=P2(g,cp.cx,cp.cy);rotulo(ctx,cx-150,cy-50,'curva · raio 36 mm','#fbbf24');const V=P2(g,...CENA.v.vert);rotulo(ctx,V[0]+14,V[1]-18,'canto côncavo (vinco)','#a78bfa')}
// ---------- gráficos de linha ----------
function eixo(ctx,W,H,m,xs,ys,tx,ty){ctx.strokeStyle='rgba(186,230,253,.2)';ctx.fillStyle='rgba(186,230,253,.65)';ctx.font='10px Consolas,monospace';ctx.lineWidth=1;
 for(const[v,t]of xs){const x=m.x(v);ctx.beginPath();ctx.moveTo(x,m.t);ctx.lineTo(x,H-m.b);ctx.stroke();ctx.fillText(t,x-8,H-m.b+12)}
 for(const[v,t]of ys){const y=m.y(v);ctx.beginPath();ctx.moveTo(m.l,y);ctx.lineTo(W-m.r,y);ctx.stroke();ctx.fillText(t,2,y+3)}
 if(tx)ctx.fillText(tx,W-m.r-ctx.measureText(tx).width,H-2);if(ty)ctx.fillText(ty,m.l+4,m.t+9)}
function ascan(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),ang=+(cv.dataset.ang||2),i=Math.round((ang+45)*2);
 const m={l:30,r:8,t:8,b:16};m.x=v=>m.l+(v/600)*(W-m.l-m.r);m.y=v=>m.t+(-v/48)*(H-m.t-m.b);
 eixo(ctx,W,H,m,[[0,'0'],[200,'200'],[400,'400'],[600,'600']],[[0,'0'],[-24,'-24'],[-48,'-48']],'mm','dB');
 ctx.strokeStyle='rgba(251,191,36,.8)';ctx.setLineDash([4,3]);ctx.beginPath();for(let j=8;j<NR;j++){let s=0;for(let q=-12;q<=12;q++){const jj=Math.max(0,Math.min(NR-1,j+q));s+=F[i*NR+jj]}const v=Math.max(-48,20*Math.log10(s/25/FMAX*4+1e-5));j==8?ctx.moveTo(m.x(j*2),m.y(v)):ctx.lineTo(m.x(j*2),m.y(v))}ctx.stroke();ctx.setLineDash([]);
 ctx.strokeStyle='#2dd4bf';ctx.lineWidth=1.4;ctx.beginPath();for(let j=0;j<NR;j++){const v=Math.max(-48,db(i*NR+j));j==0?ctx.moveTo(m.x(j*2),m.y(v)):ctx.lineTo(m.x(j*2),m.y(v))}ctx.stroke();
 ctx.fillStyle='rgba(248,113,113,.12)';ctx.fillRect(m.x(0),m.t,m.x(25)-m.x(0),H-m.t-m.b);
 if(cv.dataset.picos){ctx.font='10.5px Segoe UI';ctx.fillStyle='#fff';for(const[r,t]of[[190,'190 vinco'],[380,'380 fantasma?'],[560,'560 fundo']]){const v=Math.max(-48,db(i*NR+Math.round(r/2)));ctx.beginPath();ctx.arc(m.x(r),m.y(v),3,0,7);ctx.fill();ctx.fillText(t,m.x(r)+4,m.y(v)-4)}}}
function camadas(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d');const m={l:32,r:10,t:10,b:18};m.x=v=>m.l+((v-60)/180)*(W-m.l-m.r);m.y=v=>m.t+(-v/54)*(H-m.t-m.b);
 eixo(ctx,W,H,m,[[60,'60'],[90,'90'],[120,'120'],[150,'150'],[180,'180'],[210,'210'],[240,'240 mm']],[[0,'0 dB'],[-18,'-18'],[-36,'-36'],[-54,'-54']]);
 const picos=[[120,0],[145,-31],[170,-45]];semente=7;
 const env=[];for(let r=60;r<=240;r+=.5){let s=0;for(const[p,a]of picos)s+=Math.pow(10,a/20)*Math.exp(-((r-p)**2)/(2*5.5*5.5));s+=Math.pow(10,-49/20)*(.6+.8*rnd());env.push([r,20*Math.log10(s)])}
 ctx.fillStyle='rgba(148,163,184,.12)';ctx.fillRect(m.l,m.y(-46),W-m.l-m.r,m.y(-54)-m.y(-46));ctx.fillStyle='rgba(186,230,253,.6)';ctx.font='10px Consolas';ctx.fillText('ruído medido −49 ± 3 dB',m.l+6,m.y(-50)+3);
 ctx.strokeStyle='rgba(251,191,36,.85)';ctx.setLineDash([5,4]);ctx.beginPath();ctx.moveTo(m.l,m.y(-40));ctx.lineTo(W-m.r,m.y(-40));ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#fde68a';ctx.fillText('limiar CFAR (ruído + 9 dB)',W-m.r-150,m.y(-40)-4);
 ctx.strokeStyle='#2dd4bf';ctx.lineWidth=1.6;ctx.beginPath();env.forEach(([r,v],k)=>{v=Math.max(-54,v);k?ctx.lineTo(m.x(r),m.y(v)):ctx.moveTo(m.x(r),m.y(v))});ctx.stroke();
 ctx.strokeStyle='rgba(248,113,113,.7)';ctx.setLineDash([2,3]);ctx.beginPath();ctx.moveTo(m.x(120),m.y(-30));ctx.lineTo(W-m.r,m.y(-30));ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#fecaca';ctx.fillText('previsto pela lei da massa p/ 2ª folha: −30 dB',W-m.r-262,m.y(-30)-4);
 const ls=[[120,0,'camada 1 · 120 mm · 96%',0,14,22],[145,-31,'camada 2 · 145 mm · 71%',0,12,-10],[170,-45,'camada 3? · 170 mm · 22% (eco múltiplo provável)',1,10,30]];
 for(const[r,v,t,bx,dx,dy]of ls){const x=m.x(r),y=m.y(v);ctx.strokeStyle=bx?'#94a3b8':'#fff';ctx.setLineDash(bx?[3,3]:[]);ctx.beginPath();ctx.arc(x,y,6,0,7);ctx.stroke();ctx.setLineDash([]);rotulo(ctx,x+dx,y+dy,t,bx?'#94a3b8':'#2dd4bf',bx)}}
function stft(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),img=ctx.createImageData(W,H),d=img.data,i=Math.round(47*2);
 for(let px=0;px<W;px++){const j=Math.floor(px/W*NR),e=Math.max(0,(db(i*NR+j)+42)/42);for(let py=0;py<H;py++){const f=60-py/H*40,banda=Math.exp(-((f-40)**2)/(2*2.2*2.2))+.25*Math.exp(-((f-40)**2)/40);const t=e*banda*.95+.05*rnd(),c=cmap(t,VIR),o=(py*W+px)*4;d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}}
 ctx.putImageData(img,0,0);ctx.fillStyle='rgba(255,255,255,.75)';ctx.font='9.5px Consolas';ctx.fillText('60 kHz',W-42,32);ctx.fillText('40',W-18,H/2+3);ctx.fillText('20',W-18,H-22)}
function retang(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),img=ctx.createImageData(W,H),d=img.data;
 for(let py=0;py<H;py++)for(let px=0;px<W;px++){const i=Math.floor(px/W*NA),j=Math.floor((H-1-py)/H*NR),c=cmap(val(i,j),VIR),o=(py*W+px)*4;d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}ctx.putImageData(img,0,0)}
function mprof(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d');semente=11;const m={l:26,r:6,t:8,b:14};m.x=v=>m.l+v/300*(W-m.l-m.r);m.y=v=>m.t+(1-v/3)*(H-m.t-m.b);
 eixo(ctx,W,H,m,[[0,'0'],[100,'100'],[200,'200'],[300,'300']],[[0,'0'],[3,'3']],'janela','dist.');
 ctx.strokeStyle='#a78bfa';ctx.lineWidth=1.3;ctx.beginPath();for(let k=0;k<300;k++){let v=1.6+.5*Math.sin(k/9)+.35*rnd();if(k>92&&k<104)v=.35+.1*rnd();if(k>208&&k<220)v=.4+.1*rnd();if(k>148&&k<156)v=2.85;k?ctx.lineTo(m.x(k),m.y(v)):ctx.moveTo(m.x(k),m.y(v))}ctx.stroke();
 ctx.fillStyle='#fff';ctx.font='10px Segoe UI';ctx.fillText('motivo A',m.x(86),m.y(.2));ctx.fillText('motivo A′',m.x(200),m.y(.2));ctx.fillStyle='#fca5a5';ctx.fillText('discordância',m.x(130),m.y(2.95))}
function hist(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),enc=cv.dataset.caso=='enc';const m={l:26,r:6,t:10,b:16};m.x=v=>m.l+(v+40)/40*(W-m.l-m.r);m.y=v=>m.t+(1-v/30)*(H-m.t-m.b);
 eixo(ctx,W,H,m,[[-40,'-40'],[-30,'-30'],[-20,'-20'],[-10,'-10'],[0,'0 dB']],[[0,'0'],[15,'15'],[30,'30']]);
 const g=(x,mu,s)=>Math.exp(-((x-mu)**2)/(2*s*s));const c1=enc?-12:-38,c2=enc?-11.2:-8,s=enc?3.2:2.6;
 for(let x=-40;x<0;x+=1.25){const a=26*g(x,c1,s),b=26*g(x,c2,s);ctx.fillStyle='rgba(56,189,248,.55)';ctx.fillRect(m.x(x),m.y(a),m.x(1.1)-m.x(0),m.y(0)-m.y(a));ctx.fillStyle='rgba(251,191,36,.5)';ctx.fillRect(m.x(x)+2,m.y(b),m.x(1.1)-m.x(0),m.y(0)-m.y(b))}
 ctx.font='10.5px Segoe UI';ctx.fillStyle='#7dd3fc';ctx.fillText('1 folha',m.x(c1)-14,m.t+10);ctx.fillStyle='#fde68a';ctx.fillText('2 folhas',m.x(c2)-8,m.t+(enc?24:10))}
function sim(cv){const W=cv.width,H=cv.height,ctx=cv.getContext('2d'),f=+cv.dataset.f,N=3,res=C_SOM*1000*N/(2*f*1000),gap=3;
 const X=Math.PI*f*1000*.075/413,perda=2*20*Math.log10(1/Math.sqrt(1+X*X));const m={l:24,r:6,t:8,b:14};m.x=v=>m.l+(v+6)/16*(W-m.l-m.r);m.y=v=>m.t+(1-v)*(H-m.t-m.b);
 eixo(ctx,W,H,m,[[-5,'-5'],[0,'0'],[5,'5'],[10,'10 mm']],[[0,''],[1,'']]);
 const s=res/2.355;const um=r=>Math.exp(-(r*r)/(2*s*s));const a2=Math.pow(10,perda/20);
 ctx.lineWidth=1.5;ctx.strokeStyle='#38bdf8';ctx.beginPath();for(let r=-6;r<=10;r+=.02){const v=um(r);r==-6?ctx.moveTo(m.x(r),m.y(v)):ctx.lineTo(m.x(r),m.y(v))}ctx.stroke();
 ctx.strokeStyle='#fbbf24';ctx.setLineDash([4,3]);ctx.beginPath();for(let r=-6;r<=10;r+=.02){const v=Math.min(1,um(r)+a2*um(r-gap)*30);r==-6?ctx.moveTo(m.x(r),m.y(v*.98)):ctx.lineTo(m.x(r),m.y(v*.98))}ctx.stroke();ctx.setLineDash([])}
function grafo(cv){/* desenhado em SVG na própria tela */}
// ---------- 50 varreduras ----------
const V=[
['Envelope do eco (Hilbert)','fis','pulso',.4],['Filtro casado com o pulso','fis','pulso',.9],['Limiar adaptativo CFAR','fis','pulso',.3],['Tempo de voo multi-eco','fis','pulso',.2],['Espectro por janela (STFT)','fis','pulso',2.1],
['Relação sinal/ruído por feixe','fis','pulso',.1],['Atenuação por distância','fis','passada',.6],['Reverberação / ecos múltiplos','fis','passada',1.4],['Frequência do eco (cruzamentos de zero)','fis','pulso',.2],['Deconvolução simples','fis','passada',6.8],
['Soma com atraso (DAS) — imagem base','fis','passada',9.5],['Correção de temperatura (c = 331,3 + 0,606·T)','fis','pulso',.05],['Bordas (gradiente)','geo','passada',3.2],['Bordas finas (Canny)','geo','passada',5.4],['Retas (Hough)','geo','passada',7.9],
['Círculos (Hough)','geo','passada',11.2],['Regiões conectadas','geo','passada',2.6],['Abrir/fechar (morfologia)','geo','passada',2.0],['Esqueleto das formas','geo','passada',4.1],['Contorno e curvatura','geo','passada',3.7],
['Convexidade','geo','passada',1.1],['Simetria espelhada','geo','passada',3.9],['Textura local (variância)','geo','passada',2.3],['Densidade de ecos','geo','passada',2.9],['Superfícies (normal estimada)','geo','passada',4.6],
['Sombra acústica (o que fica atrás)','geo','passada',1.8],['Crescimento de região','geo','passada',5.0],['Camadas por picos no mesmo feixe','fis','pulso',.7],['Distâncias entre centros','prop','passada',.3],['Razão de aspecto','prop','passada',.2],
['Ângulos entre retas','prop','passada',.2],['Razões simples (1:1, 1:2, 1:√2, áurea)','prop','passada',.3],['Paralelismo e perpendicularidade','prop','passada',.4],['Cantos e vincos','prop','passada',1.6],['Área e perímetro','prop','passada',.5],
['Rugosidade da superfície','prop','passada',2.2],['Histograma geral da passada','m15','passada',.4],['Agrupamento de pontos (k-médias)','m15','passada',6.1],['Componentes principais das características','m15','fim',8.4],['Assinatura do objeto (64 números)','m15','passada',1.9],
['Vizinho mais parecido na memória do grafo','m15','fim',3.3],['Deriva entre sessões','m15','fim',2.7],['Motivos repetidos (perfil de matriz)','m16','fim',14.5],['Discordância / anomalia','m16','fim',14.5],['Mudança mínima entre repetições','m16','passada',1.2],
['Microvariação de amplitude','m16','pulso',.3],['Periodicidade fina (autocorrelação)','m16','passada',2.5],['Eco cruzado entre emissores','m16','pulso',.4],['Correlação com a temperatura','m16','fim',.6],['Consistência das 3 repetições (esbarrão)','m16','passada',.9]];
const ROT={fis:'física',geo:'geometria',prop:'proporção',m15:'massivo (15)',m16:'sutil (16)'};
const TELA={11:'grande',24:'tela 1',13:'tela 2',15:'tela 3',50:'tela 4',2:'tela 5'};
const ALERTA={16:'av',15:'av',34:'av',48:'av',44:'ruim',50:'ok',8:'av'};
function lista(el){const f=el.dataset.filtro||'';let h='';V.forEach(([n,fam,rit,ms],k)=>{const id=k+1;if(f=='ocultas'&&TELA[id])return;
 const est=ALERTA[id]||'ok';h+=`<div class="it"><span class="n">V${String(id).padStart(2,'0')}</span><span>${n} <span class="tag ${fam=='m15'?'m15':fam=='m16'?'m16':'fis'}">${ROT[fam]}</span>${TELA[id]?' <b style="color:#7dd3fc">· '+TELA[id]+'</b>':''}</span><span class="ms">${ms.toFixed(1)} ms</span><span class="ponto ${est}"></span></div>`});el.innerHTML=h}
function tabela(el){let h='<table><tr><th>#</th><th>Varredura (análise)</th><th>Família</th><th>Roda a cada</th><th>Custo</th><th>Onde aparece</th><th>Último achado</th><th></th></tr>';
 const ach={2:'pico 190 mm, SNR 31 dB',11:'imagem 181×301',13:'4 contornos',15:'3 retas: face 118 mm, braços do V',16:'1 círculo r 36 mm',24:'3 núcleos densos',28:'1 pico por feixe (exceto 2°: 3)',29:'C1↔P1 235 mm',31:'V1 70°',34:'1 vinco côncavo',44:'eco em 380 mm sem objeto',48:'nenhum (disparo em turnos)',50:'3/3 iguais (±0,8 mm)',12:'c = 344,3 m/s',8:'2ª volta do vinco',37:'pico em −31 dB'};
 V.forEach(([n,fam,rit,ms],k)=>{const id=k+1;h+=`<tr class="${TELA[id]?'on':''}"><td class="num">V${String(id).padStart(2,'0')}</td><td>${n}</td><td><span class="tag ${fam=='m15'?'m15':fam=='m16'?'m16':'fis'}">${ROT[fam]}</span></td><td>${rit=='pulso'?'cada pulso':rit=='passada'?'cada passada':'fim da sessão'}</td><td class="num">${ms.toFixed(1)} ms</td><td>${TELA[id]||'lista'}</td><td style="color:var(--sub)">${ach[id]||'—'}</td><td><span class="ponto ${ALERTA[id]||'ok'}"></span></td></tr>`});el.innerHTML=h+'</table>'}
function tudo(){document.querySelectorAll('canvas[data-vista]').forEach(cv=>{const v=cv.dataset.vista;({leque,ascan,camadas,stft,retang,mprof,hist,sim,grafo})[v]?.(cv)});
 document.querySelectorAll('[data-lista]').forEach(lista);document.querySelectorAll('[data-tabela]').forEach(tabela)}
document.addEventListener('DOMContentLoaded',tudo);
return{C_SOM,V,CENA}})();
