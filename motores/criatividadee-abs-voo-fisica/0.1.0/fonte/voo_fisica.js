// Física de voo do Studio (Claude, 30/10, versão 2). Corpo rígido em 6 graus de liberdade: posição, velocidade, atitude (quatérnio) e giro.
// A versão antiga era ponto de massa com a sustentação sempre "para cima": no alto de um looping a direção virava de repente e fazia ponta na trajetória.
// Aqui a força nasce do corpo do avião, então a curva é contínua. Coeficientes são estimados por geometria; o resultado é modelo, não túnel de vento.
(function(raiz){
"use strict";
var R_MUNDO=250;
// a.pts = metade da planta em mm, [x da ponta do nariz para trás, y do centro para a ponta da asa]
function corteY(pts,y){var xs=[];for(var i=0;i<pts.length;i++){var a=pts[i],b=pts[(i+1)%pts.length];if((a[1]<=y&&b[1]>y)||(b[1]<=y&&a[1]>y))xs.push(a[0]+(y-a[1])/(b[1]-a[1])*(b[0]-a[0]));}xs.sort(function(p,q){return p-q;});var c=0;for(var k=0;k+1<xs.length;k+=2)c+=xs[k+1]-xs[k];return xs.length>1?{le:xs[0],c:c}:{le:0,c:0};}
function geometria(a){var ym=0,xm=0;a.pts.forEach(function(q){ym=Math.max(ym,q[1]);xm=Math.max(xm,q[0]);});var N=48,dy=ym/N,S=0,c2=0,sx=0,sl=0;
    for(var i=0;i<N;i++){var s=corteY(a.pts,(i+.5)*dy);S+=s.c*dy;c2+=s.c*s.c*dy;sx+=s.c*(s.le+.5*s.c)*dy;sl+=s.c*s.le*dy;}
    S=Math.max(S,1);var area=2*S/1e6,b=2*ym/1000,mac=c2/S/1000,AR=b*b/area,f=.25+.25*Math.min(1,2/AR),xac=(sl+f*c2)/S/1000,xc=sx/S/1000,L=xm/1000;
    var dobra=dobraInversa(a,ym,xm),folha=dobra.folha,afolha=folha[0]*folha[1]/1e6,g=a.gsm||75,mPapel=afolha*g/1000,mResto=Math.max(0,afolha-area)*g/1000,mAsa=mPapel-mResto,lastro=(a.lastro||0)/1000,m=mPapel+lastro;
    var xcg=(mAsa*xc+mResto*.5*L+lastro*.08*L)/m,margem=(xac-xcg)/mac,cla=2*Math.PI*AR/(2+Math.sqrt(4+AR*AR)),aq=(a.quilha||0)*.6*L/1000;
    return {area:area,b:b,mac:mac,AR:AR,xac:xac,xcg:xcg,margem:margem,L:L,m:m,cla:cla,aq:aq,dobra:dobra,cm0:.01*(a.prof===undefined?5:a.prof),gama:(a.diedro||0)*Math.PI/180,cd0:a.cd0||.06};}
function cn(G,al){var s=Math.sin(al);return G.cla*s*Math.cos(al)+1.8*s*Math.abs(s);}
function alfaEquilibrio(G){if(G.margem<=.005)return null;var a=0;for(var i=0;i<60;i++){var f=G.cm0-G.margem*cn(G,a);a+=f*2;a=Math.max(-.6,Math.min(.9,a));}return a;}
function polar(G){var al=alfaEquilibrio(G);if(al===null)return null;var N=cn(G,al),L=N*Math.cos(al),s=Math.max(0,1-al*al/.25),A=G.cd0*Math.cos(al)-.5*N*Math.sin(al)*s,Dc=N*Math.sin(al)+A*Math.cos(al);return {alfa:al,cl:L,cd:Dc,planeio:L/Math.max(Dc,.001)};}
function mq(a,b){return [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];}
function rot(q,v){var c=[q[1]*v[2]-q[2]*v[1]+q[3]*v[0],q[2]*v[0]-q[0]*v[2]+q[3]*v[1],q[0]*v[1]-q[1]*v[0]+q[3]*v[2]];return [v[0]+2*(q[1]*c[2]-q[2]*c[1]),v[1]+2*(q[2]*c[0]-q[0]*c[2]),v[2]+2*(q[0]*c[1]-q[1]*c[0])];}
function vento(p){var f=p.w;return {contra:[-f,0,0],favor:[f,0,0],lado:[0,f,0],cima:[0,0,-f],baixo:[0,0,f],nenhum:[0,0,0]}[p.dir]||[0,0,0];}
function voar(a,p,sorte,lim){
    var A=Object.assign({},a,{gsm:p.gsm}),G=geometria(A),rho=353/(p.T+273.15),m=G.m,S=G.area,b=G.b,c=G.mac,dt=.002,t=0,g=p.g;
    var Ix=m*b*b/12+1e-7,Iy=m*G.L*G.L/12+1e-7,Iz=Ix+Iy,clb=.1+.7*G.gama,cnb=.04+2.2*G.aq/S*.5,cyb=.6+3*G.aq/S;
    var th=p.ang*Math.PI/180,pos=[0,0,p.alt],vel=[p.v*Math.cos(th),0,p.v*Math.sin(th)],q=[0,-Math.sin(th/2),0,Math.cos(th/2)],w=[0,0,0],W=vento(p),mx=p.alt,vmax=p.v,est=0,tr=[],n=0,bordo=false,r1=0,r2=0,r3=0;
    if(sorte){vel[0]*=1+.1*sorte();vel[2]+=.3*sorte();W=[W[0]*(1+.2*sorte()),W[1]*(1+.2*sorte()),W[2]*(1+.2*sorte())];var ba=sorte()*.12,qb=[Math.sin(ba/2),0,0,Math.cos(ba/2)];q=mq(q,qb);r1=sorte()*3;r2=sorte()*3;r3=sorte()*3;}
    var aj=p.raj/100*(.4+.5*Math.hypot(W[0],W[1],W[2])),term=(p.T-20)*.006,prim=[pos[0],pos[1]];
    while(pos[2]>0&&t<40){
        var gx=aj*(Math.sin(1.3*t+r1)+.5*Math.sin(3.1*t+r2)),gy=aj*.6*Math.sin(1.9*t+r3),gz=aj*.3*Math.sin(2.3*t+r2)+term;
        var ar=[vel[0]-W[0]-gx,vel[1]-W[1]-gy,vel[2]-W[2]-gz],qc=[-q[0],-q[1],-q[2],q[3]],vb=rot(qc,ar),V=Math.hypot(vb[0],vb[1],vb[2])||.01,al=Math.atan2(-vb[2],vb[0]),sb=vb[1]/V,dq=.5*rho*V*V;
        var N=cn(G,al),su=Math.max(0,1-al*al/.25),Fx=dq*S*(-G.cd0*Math.cos(al)+.5*N*Math.sin(al)*su),Fy=-dq*S*cyb*sb,Fz=dq*S*N;
        var F=rot(q,[Fx,Fy,Fz]),ac=[F[0]/m,F[1]/m,F[2]/m-g];
        if(lim){[0,1].forEach(function(e){var d=pos[e]-lim[e],ex=Math.abs(d)-(R_MUNDO-40);if(ex>0){ac[e]-=(d>0?1:-1)*ex*1.2;bordo=true;}});}
        vel[0]+=ac[0]*dt;vel[1]+=ac[1]*dt;vel[2]+=ac[2]*dt;pos[0]+=vel[0]*dt;pos[1]+=vel[1]*dt;pos[2]+=vel[2]*dt;
        var ml=dq*S*b*clb*sb,mm=-dq*S*c*(G.cm0-G.margem*N),mn=dq*S*b*cnb*sb,dv=.5*rho*V*S,Dp=dv*b*b*.25/Ix,Dq_=dv*c*c*6/Iy,Dr=dv*b*b*.1/Iz;
        w[0]=(w[0]+dt*ml/Ix)/(1+dt*Dp);w[1]=(w[1]+dt*mm/Iy)/(1+dt*Dq_);w[2]=(w[2]+dt*mn/Iz)/(1+dt*Dr);
        var qd=mq(q,[w[0],w[1],w[2],0]);q=[q[0]+.5*dt*qd[0],q[1]+.5*dt*qd[1],q[2]+.5*dt*qd[2],q[3]+.5*dt*qd[3]];var nq=Math.hypot(q[0],q[1],q[2],q[3]);q=[q[0]/nq,q[1]/nq,q[2]/nq,q[3]/nq];
        t+=dt;n++;mx=Math.max(mx,pos[2]);vmax=Math.max(vmax,V);if(Math.abs(al)>.45)est++;if(n%10===0)tr.push({t:t,p:pos.slice(),v:vel.slice(),V:V,q:q.slice(),al:al});
    }
    var po=polar(G),dx=pos[0]-prim[0],dy=pos[1]-prim[1];
    return {tempo:t,dist:(dx<0?-1:1)*Math.hypot(dx,dy),x:pos[0],y:pos[1],alt:mx,vmax:vmax,estol:est/Math.max(n,1),tr:tr,massa:m,planeio:po?po.planeio:0,rho:rho,G:G,bordo:bordo};
}
// mantém o voo dentro do mundo: primeiro centraliza; se ainda não couber, roda de novo com a borda de ar empurrando de volta
function voarNoMundo(a,p){var r=voar(a,p),xs=[0,r.x],ys=[0,r.y];r.tr.forEach(function(s){xs.push(s.p[0]);ys.push(s.p[1]);});var x0=Math.min.apply(0,xs),x1=Math.max.apply(0,xs),y0=Math.min.apply(0,ys),y1=Math.max.apply(0,ys),lim=2*(R_MUNDO-40),c=[(x0+x1)/2,(y0+y1)/2];
    if(x1-x0>lim||y1-y0>lim){r=voar(a,p,null,c);}
    r.tr.forEach(function(s){s.p=[s.p[0]-c[0],s.p[1]-c[1],s.p[2]];});r.inicio=[-c[0],-c[1]];return r;}
// processo inverso: da planta do avião até a folha, as dobras e o que só sai com recorte
function dobraInversa(a,ym,xm){var k=a.quilha===undefined?25:a.quilha;if(ym===undefined){ym=0;xm=0;a.pts.forEach(function(q){ym=Math.max(ym,q[1]);xm=Math.max(xm,q[0]);});}
    var pt=a.pts.filter(function(q){return q[1]>=ym-.5;})[0],xt=Math.max(pt[0],1),W=2*(ym+k),H=xm,N=[.5,H/W],E=[0,H/W-xt/W],kn=k/W,R=H/W;
    var S=0,dif=0,n=40,dy=ym/n;for(var i=0;i<n;i++){var y=(i+.5)*dy,s=corteY(a.pts,y),ideal={le:xt*y/ym,c:Math.max(0,xm-xt*y/ym)};S+=s.c*dy;dif+=(Math.abs(s.le-ideal.le)+Math.abs(s.le+s.c-(ideal.le+ideal.c)))*dy;}var erro=dif/Math.max(S,1);
    var passos=[{t:"Recorte a folha com "+Math.round(W)+" × "+Math.round(H)+" mm e dobre o canto esquerdo: a linha sai do bico e chega à borda a "+Math.round(xt)+" mm.",p:N,q:E,mover:[.01,R-.01]},
     {t:"Dobre o canto direito do mesmo jeito.",p:N,q:[1,E[1]],mover:[.99,R-.01]},
     {t:"Dobre tudo ao meio para trás, em montanha.",p:[.5,0],q:[.5,R],mover:[.9,.2],tipo:"montanha"},
     {t:"Dobre a asa a "+Math.round(k)+" mm do miolo. Repita do outro lado.",p:[.5-kn,0],q:[.5-kn,R],mover:[.1,.5],camadas:"cima"}];
    var extras=[];if(erro>.05)extras.push("Com o avião dobrado, recorte a asa pelo contorno desenhado: esse formato não sai só com dobras (diferença de "+Math.round(erro*100)+"%).");else extras.push("Esse formato sai só com dobras.");
    if(a.diedro)extras.push("Levante as duas asas "+a.diedro+"° em relação ao miolo.");if(a.prof)extras.push("Curve para cima a borda de trás das asas, cerca de "+a.prof+"°.");if(a.lastro)extras.push("Coloque "+a.lastro+" g no bico (um clipe pesa perto de 0,5 g).");
    return {folha:[W,H],passos:passos,extras:extras,soDobras:erro<=.05,erro:erro,receita:{nome:(a.nome||"Avião")+" (montagem)",w:1,h:R,passos:passos}};}
var api={geometria:geometria,polar:polar,voar:voar,voarNoMundo:voarNoMundo,dobraInversa:dobraInversa,vento:vento,R_MUNDO:R_MUNDO,rot:rot};
if(typeof module!=="undefined"&&module.exports)module.exports=api;raiz.vooFisica=api;
}(typeof window!=="undefined"?window:globalThis));
