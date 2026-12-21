
// Motores de cálculo de áreas e arestas (Claude, 10/11, pedido do Douglas). Valem para qualquer malha de faces planas: máscaras de
// papercraft, formas geométricas, poliedros. Tudo em cm.
//  - areas(m): área de cada face, total, por peça
//  - arestas(m): cada aresta com comprimento, as faces dos dois lados, ângulo diedro, montanha/vale, borda (corte) ou dobra
//  - topologia(m): vértices, arestas, faces, característica de Euler, quantos furos/bordas (olhos, boca, borda da máscara)
//  - planificar(m): desdobra a malha em peças planas SEM sobreposição (busca em largura + teste de cruzamento de triângulos),
//    mantendo o comprimento de cada aresta; o que não cabe vira outra peça, unida por aba numerada
//  - conferir(m,pl): erro de comprimento de cada aresta na planificação, sobreposição dentro das peças, abas sem par
//  - folhas(pl,opc): arruma as peças em folhas A4 (prateleiras), conta folhas, aproveitamento e massa do papel
//  - moldeSVG(pl,opc): molde para imprimir (corte contínuo, montanha traço-ponto, vale tracejado, abas numeradas)
(function(raiz){
"use strict";
function sub(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];}function add(a,b){return [a[0]+b[0],a[1]+b[1],a[2]+b[2]];}function mul(a,k){return [a[0]*k,a[1]*k,a[2]*k];}
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}function cruz(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
function len(a){return Math.sqrt(dot(a,a));}function unit(a){var l=len(a)||1;return [a[0]/l,a[1]/l,a[2]/l];}
function d3(a,b){return len(sub(a,b));}function d2(a,b){return Math.hypot(a[0]-b[0],a[1]-b[1]);}
function chave(a,b){return a<b?a+"-"+b:b+"-"+a;}
function normal(m,f){var F=m.F[f],a=m.V[F[0]],b=m.V[F[1]],c=m.V[F[2]];return unit(cruz(sub(b,a),sub(c,a)));}
function centro(m,f){var F=m.F[f],s=[0,0,0];F.forEach(function(i){s=add(s,m.V[i]);});return mul(s,1/F.length);}
// --- áreas
function areaFace(m,f){var F=m.F[f],a=m.V[F[0]],b=m.V[F[1]],c=m.V[F[2]];return len(cruz(sub(b,a),sub(c,a)))/2;}
function areas(m){var faces=m.F.map(function(_,f){return areaFace(m,f);}),total=faces.reduce(function(s,a){return s+a;},0),min=Math.min.apply(0,faces),max=Math.max.apply(0,faces);
    return {faces:faces,total:total,min:min,max:max,media:total/Math.max(1,faces.length)};}
// --- arestas
function arestas(m){var E={},lista=[];m.F.forEach(function(F,f){for(var k=0;k<3;k++){var a=F[k],b=F[(k+1)%3],ch=chave(a,b);if(!E[ch]){E[ch]={a:Math.min(a,b),b:Math.max(a,b),faces:[],comp:d3(m.V[a],m.V[b])};lista.push(E[ch]);}E[ch].faces.push(f);}});
    lista.forEach(function(e){if(e.faces.length!==2){e.tipo="borda";return;}var f1=e.faces[0],f2=e.faces[1],n1=normal(m,f1),n2=normal(m,f2),c=Math.max(-1,Math.min(1,dot(n1,n2)));
        e.diedro=180-Math.acos(c)*180/Math.PI; /* ângulo entre as faces: 180 = plano */e.convexa=dot(n1,sub(centro(m,f2),centro(m,f1)))<0;e.tipo=e.diedro>179.5?"plana":e.convexa?"montanha":"vale";});
    var tot=lista.reduce(function(s,e){return s+e.comp;},0),borda=lista.filter(function(e){return e.tipo==="borda";});
    return {lista:lista,mapa:E,total:tot,borda:borda.length,comprimentoBorda:borda.reduce(function(s,e){return s+e.comp;},0),montanha:lista.filter(function(e){return e.tipo==="montanha";}).length,vale:lista.filter(function(e){return e.tipo==="vale";}).length,
        menor:Math.min.apply(0,lista.map(function(e){return e.comp;})),maior:Math.max.apply(0,lista.map(function(e){return e.comp;})),agudo:Math.min.apply(0,lista.filter(function(e){return e.diedro!=null;}).map(function(e){return e.diedro;}).concat([180]))};}
// --- topologia: Euler e laços de borda (cada furo — olho, boca — e a borda de fora é um laço)
function topologia(m,ar){ar=ar||arestas(m);var usados={};m.F.forEach(function(F){F.forEach(function(i){usados[i]=1;});});var V=Object.keys(usados).length,E=ar.lista.length,F=m.F.length;
    var viz={};ar.lista.filter(function(e){return e.tipo==="borda";}).forEach(function(e){(viz[e.a]=viz[e.a]||[]).push(e.b);(viz[e.b]=viz[e.b]||[]).push(e.a);});var vis={},lacos=0;
    Object.keys(viz).forEach(function(v){if(vis[v])return;lacos++;var pilha=[v];while(pilha.length){var x=pilha.pop();if(vis[x])continue;vis[x]=1;viz[x].forEach(function(y){if(!vis[y])pilha.push(y);});}});
    return {V:V,E:E,F:F,euler:V-E+F,lacosDeBorda:lacos,fechada:lacos===0};}
// --- planificação
function triCruza(A,B){var e=1e-7;function eixo(P,Q){for(var i=0;i<3;i++){var p=P[i],q=P[(i+1)%3],n=[q[1]-p[1],p[0]-q[0]],a0=1e9,a1=-1e9,b0=1e9,b1=-1e9;P.forEach(function(v){var s=v[0]*n[0]+v[1]*n[1];a0=Math.min(a0,s);a1=Math.max(a1,s);});
        Q.forEach(function(v){var s=v[0]*n[0]+v[1]*n[1];b0=Math.min(b0,s);b1=Math.max(b1,s);});var l=Math.hypot(n[0],n[1])||1;if(a1<=b0+e*l||b1<=a0+e*l)return true;}return false;}
    return !(eixo(A,B)||eixo(B,A));}
function encolhe(t,k){var c=[(t[0][0]+t[1][0]+t[2][0])/3,(t[0][1]+t[1][1]+t[2][1])/3];return t.map(function(p){return [c[0]+(p[0]-c[0])*k,c[1]+(p[1]-c[1])*k];});}
// terceiro ponto do triângulo (P,Q conhecidos no plano) com as distâncias da malha, do lado oposto a "longe"
function terceiro(P,Q,dp,dq,longe){var L=d2(P,Q),a=(dp*dp-dq*dq+L*L)/(2*L),h=Math.sqrt(Math.max(0,dp*dp-a*a)),u=[(Q[0]-P[0])/L,(Q[1]-P[1])/L],M=[P[0]+u[0]*a,P[1]+u[1]*a],n=[-u[1],u[0]],
        c1=[M[0]+n[0]*h,M[1]+n[1]*h],c2=[M[0]-n[0]*h,M[1]-n[1]*h],s=function(X){return (X[0]-P[0])*n[1]*-1+(X[1]-P[1])*n[0];};
    if(!longe)return c1;var sl=(longe[0]-P[0])*n[0]+(longe[1]-P[1])*n[1];return sl>0?c2:c1;}
function planificar(m,opc){opc=opc||{};var lim=opc.limite||null;var ar=arestas(m),nF=m.F.length,feito=new Array(nF),pecas=[],porFace={};
    var vizinhos=m.F.map(function(F,f){var r=[];for(var k=0;k<3;k++){var e=ar.mapa[chave(F[k],F[(k+1)%3])];e.faces.forEach(function(g){if(g!==f)r.push({g:g,a:F[k],b:F[(k+1)%3]});});}return r;});
    // semente: face maior que ainda não está em peça
    var A=areas(m).faces;
    while(true){var sem=-1,best=-1;for(var f=0;f<nF;f++)if(!feito[f]&&A[f]>best){best=A[f];sem=f;}if(sem<0)break;
        var pc={faces:[],pos:{}},F=m.F[sem],p0=[0,0],p1=[d3(m.V[F[0]],m.V[F[1]]),0],p2=terceiro(p0,p1,d3(m.V[F[0]],m.V[F[2]]),d3(m.V[F[1]],m.V[F[2]]),null);
        var tri={};tri[sem]={[F[0]]:p0,[F[1]]:p1,[F[2]]:p2};var bb=[Math.min(p0[0],p1[0],p2[0]),Math.min(p0[1],p1[1],p2[1]),Math.max(p0[0],p1[0],p2[0]),Math.max(p0[1],p1[1],p2[1])];pc.faces.push(sem);feito[sem]=true;porFace[sem]=pecas.length;var fila=[sem],tris2=[[p0,p1,p2]];
        while(fila.length){var f0=fila.shift();vizinhos[f0].forEach(function(v){var g=v.g;if(feito[g]||pc.faces.length>=(opc.maxFaces||Infinity))return;var G=m.F[g],c=G.filter(function(i){return i!==v.a&&i!==v.b;})[0],Pa=tri[f0][v.a],Pb=tri[f0][v.b],
                outro=m.F[f0].filter(function(i){return i!==v.a&&i!==v.b;})[0],Pc=terceiro(Pa,Pb,d3(m.V[v.a],m.V[c]),d3(m.V[v.b],m.V[c]),tri[f0][outro]),T=[Pa,Pb,Pc],Ts=encolhe(T,.995);
            if(tris2.some(function(t){return triCruza(T,t);}))return; /* sobrepõe: esta aresta vira corte, a face vai para outra peça */
            if(lim){var x0=Math.min(bb[0],Pc[0]),y0=Math.min(bb[1],Pc[1]),x1=Math.max(bb[2],Pc[0]),y1=Math.max(bb[3],Pc[1]),w=x1-x0,h=y1-y0;if(w>lim.w||h>lim.h)return;bb=[x0,y0,x1,y1];} /* a peça tem de caber na folha */
            var o={};o[v.a]=Pa;o[v.b]=Pb;o[c]=Pc;tri[g]=o;tris2.push(T);pc.faces.push(g);feito[g]=true;porFace[g]=pecas.length;fila.push(g);});}
        pc.tri=tri;pecas.push(pc);}
    // classificar arestas: dentro de uma peça = dobra; entre peças ou borda = corte. Abas: uma de cada par entre peças, numeradas
    var num=0,abas=[];ar.lista.forEach(function(e){if(e.faces.length===2){var p1=porFace[e.faces[0]],p2=porFace[e.faces[1]];
            var dentro=p1===p2&&(function(){var t1=pecas[p1].tri[e.faces[0]],t2=pecas[p1].tri[e.faces[1]];return d2(t1[e.a],t2[e.a])<1e-6&&d2(t1[e.b],t2[e.b])<1e-6;})();
            if(dentro){e.plan="dobra";e.peca=p1;}else{e.plan="cola";e.num=++num;abas.push({num:num,face:e.faces[0],peca:p1,par:p2,faceParceira:e.faces[1],a:e.a,b:e.b});}}else{e.plan="corte";e.peca=porFace[e.faces[0]];}});
    return {pecas:pecas,arestas:ar,abas:abas,porFace:porFace,malha:m};}
function conferir(pl){var m=pl.malha,erro=0,sobre=0;pl.pecas.forEach(function(pc){var ts=[];pc.faces.forEach(function(f){var t=pc.tri[f],F=m.F[f];for(var k=0;k<3;k++){var a=F[k],b=F[(k+1)%3];erro=Math.max(erro,Math.abs(d2(t[a],t[b])-d3(m.V[a],m.V[b])));}ts.push(encolhe(F.map(function(i){return t[i];}),.99));});
        for(var i=0;i<ts.length;i++)for(var j=i+1;j<ts.length;j++)if(triCruza(ts[i],ts[j]))sobre++;});
    return {erroComprimento:erro,sobreposicoes:sobre,abas:pl.abas.length,ok:erro<1e-6&&sobre===0};}
// --- folhas A4 (prateleiras) com escala e margem; devolve posição de cada peça
function caixaPeca(pc){var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;pc.faces.forEach(function(f){Object.keys(pc.tri[f]).forEach(function(k){var p=pc.tri[f][k];x0=Math.min(x0,p[0]);y0=Math.min(y0,p[1]);x1=Math.max(x1,p[0]);y1=Math.max(y1,p[1]);});});return {x0:x0,y0:y0,x1:x1,y1:y1,w:x1-x0,h:y1-y0};}
function folhas(pl,opc){opc=opc||{};var W=opc.largura||19,H=opc.altura||27.7,aba=opc.aba||.8,gsm=opc.gramatura||180,lst=pl.pecas.map(function(pc,i){var b=caixaPeca(pc);return {i:i,b:b,w:b.w+2*aba,h:b.h+2*aba};}).sort(function(a,b){return b.h-a.h;});
    var fl=[],x=0,y=0,lh=0,cur=null;function nova(){cur={pecas:[]};fl.push(cur);x=0;y=0;lh=0;}nova();
    lst.forEach(function(p){if(p.w>W||p.h>H){p.grande=true;}if(x+p.w>W){x=0;y+=lh;lh=0;}if(y+p.h>H&&cur.pecas.length){nova();}cur.pecas.push({i:p.i,x:x+aba-p.b.x0,y:y+aba-p.b.y0,grande:!!p.grande});x+=p.w;lh=Math.max(lh,p.h);});
    var areaPapel=areas(pl.malha).total,areaFolhas=fl.length*W*H;return {folhas:fl,n:fl.length,aproveitamento:areaPapel/areaFolhas,massa:fl.length*.0623*gsm/1000*1000/1000,massaG:fl.length*(21*29.7/1e4)*gsm,largura:W,altura:H,grandes:lst.filter(function(p){return p.grande;}).length};}
// --- molde SVG
function moldeSVG(pl,fo,opc){opc=opc||{};var m=pl.malha,W=fo.largura,H=fo.altura,out=[],nAba={},corte=[],dob=[],ab=[];pl.abas.forEach(function(a){nAba[chave(a.a,a.b)]=a;});
    fo.folhas.forEach(function(fl,k){var oy=k*(H+2),g=[];fl.pecas.forEach(function(pp){var pc=pl.pecas[pp.i],T=function(p){return [(p[0]+pp.x).toFixed(2),(p[1]+pp.y+oy).toFixed(2)];};
        pc.faces.forEach(function(f){var t=pc.tri[f],F=m.F[f];for(var q=0;q<3;q++){var a=F[q],b=F[(q+1)%3],e=pl.arestas.mapa[chave(a,b)],A=T(t[a]),B=T(t[b]);
            if(e.plan==="dobra"){if(e.faces[0]!==f||e.tipo==="plana")continue;g.push('<line x1="'+A[0]+'" y1="'+A[1]+'" x2="'+B[0]+'" y2="'+B[1]+'" stroke="'+(e.tipo==="montanha"?"#c2410c":"#2563eb")+'" stroke-width=".12" stroke-dasharray="'+(e.tipo==="montanha"?".6 .25 .1 .25":".4 .3")+'"/>');continue;}
            g.push('<line x1="'+A[0]+'" y1="'+A[1]+'" x2="'+B[0]+'" y2="'+B[1]+'" stroke="#111" stroke-width=".15"/>');
            if(e.plan==="cola"){var ap=nAba[chave(a,b)],dono=ap.face===f,c=F.filter(function(i){return i!==a&&i!==b;})[0],P=t[a],Q=t[b],C=t[c],mx=(P[0]+Q[0])/2,my=(P[1]+Q[1])/2,
                    n=[Q[1]-P[1],P[0]-Q[0]],l=Math.hypot(n[0],n[1])||1;n=[n[0]/l,n[1]/l];if((C[0]-mx)*n[0]+(C[1]-my)*n[1]>0)n=[-n[0],-n[1]];
                var tl=tamAba(d2(P,Q)),u=[(Q[0]-P[0])/d2(P,Q),(Q[1]-P[1])/d2(P,Q)],k1=Math.min(tl,d2(P,Q)*.25),
                    p3=[Q[0]-u[0]*k1+n[0]*tl,Q[1]-u[1]*k1+n[1]*tl],p4=[P[0]+u[0]*k1+n[0]*tl,P[1]+u[1]*k1+n[1]*tl],tx=T([mx+n[0]*(dono?tl*.55:-.35),my+n[1]*(dono?tl*.55:-.35)]);
                if(dono){var a3=T(p3),a4=T(p4),fk=k1*.2/tl,f0=T([P[0]+u[0]*fk+n[0]*.2,P[1]+u[1]*fk+n[1]*.2]),f1=T([Q[0]-u[0]*fk+n[0]*.2,Q[1]-u[1]*fk+n[1]*.2]);g.push('<path d="M'+A[0]+" "+A[1]+"L"+a4[0]+" "+a4[1]+"L"+a3[0]+" "+a3[1]+"L"+B[0]+" "+B[1]+'" fill="#e5e7eb" stroke="#111" stroke-width=".12"/>');g.push('<line x1="'+f0[0]+'" y1="'+f0[1]+'" x2="'+f1[0]+'" y2="'+f1[1]+'" stroke="#94a3b8" stroke-width=".06" stroke-dasharray=".15 .12"/>');}
                g.push('<text x="'+tx[0]+'" y="'+tx[1]+'" font-size=".45" text-anchor="middle" dominant-baseline="middle" fill="'+(dono?"#111":"#b91c1c")+'">'+ap.num+'</text>');}
            else if(m.colaBase&&m.colaBase[chave(a,b)]){var c2=F.filter(function(i){return i!==a&&i!==b;})[0];g.push(abaBase(t[a],t[b],t[c2],T,m.colaBase[chave(a,b)]));}}});
        if(m.marcas)m.marcas.forEach(function(mc){var pts=mc.pts,nn=pts.length,seg=[];for(var q=0;q<(mc.aberta?nn-1:nn);q++){var p1=pts[q],p2=pts[(q+1)%nn];if(!p1||!p2||pl.porFace[p1.f]!==pp.i||pl.porFace[p2.f]!==pp.i)continue;
                var A=T(pBar(pc,m,p1)),B=T(pBar(pc,m,p2));seg.push('<line x1="'+A[0]+'" y1="'+A[1]+'" x2="'+B[0]+'" y2="'+B[1]+'" stroke="#7c3aed" stroke-width=".07" stroke-dasharray=".25 .15"/>');}
            if(seg.length){var cx=0,cy=0,k2=0;pts.forEach(function(p1){if(p1&&pl.porFace[p1.f]===pp.i){var X=T(pBar(pc,m,p1));cx+=+X[0];cy+=+X[1];k2++;}});g.push(seg.join("")+'<text x="'+(cx/k2).toFixed(2)+'" y="'+(cy/k2).toFixed(2)+'" font-size=".42" fill="#7c3aed" text-anchor="middle" dominant-baseline="middle">'+mc.rot+'</text>');}});
        var b=caixaPeca(pc),tc=T([(b.x0+b.x1)/2,(b.y0+b.y1)/2]);g.push('<text x="'+tc[0]+'" y="'+tc[1]+'" font-size=".8" fill="#64748b" text-anchor="middle">P'+(pp.i+1)+'</text>');});
        out.push('<g><rect x="0" y="'+oy+'" width="'+W+'" height="'+H+'" fill="#fff" stroke="#cbd5e1" stroke-width=".05"/>'+g.join("")+'<text x=".3" y="'+(oy+H-.3)+'" font-size=".45" fill="#64748b">'+(opc.titulo||"Origami Studio")+' · folha '+(k+1)+' de '+fo.n+' · corte: linha cheia · montanha: laranja traço-ponto · vale: azul tracejado · aba cinza cola na aresta de mesmo número'+(m.colaBase?' · aba com letra cola na máscara dentro da linha roxa de mesma letra':'')+'</text></g>');});
    var tot=fo.n*(H+2);return '<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'cm" height="'+tot+'cm" viewBox="0 0 '+W+" "+tot+'">'+out.join("")+"</svg>";}
// tamanho da aba (enciclopédia de máscaras, 06/12): T = mín(12, máx(4, 0,15·L)) mm, e nunca mais que 45% da aresta
function tamAba(L){return Math.min(1.2,Math.max(.4,.15*L),L*.45);}
// ponto de uma marca (face + coordenadas baricêntricas) dentro da peça planificada
function pBar(pc,m,p){var t=pc.tri[p.f],F=m.F[p.f];return [p.b[0]*t[F[0]][0]+p.b[1]*t[F[1]][0]+p.b[2]*t[F[2]][0],p.b[0]*t[F[0]][1]+p.b[1]*t[F[1]][1]+p.b[2]*t[F[2]][1]];}
// aba da base de um módulo (focinho, orelha, chifre): cola na máscara, dentro da marca roxa de mesma letra
function abaBase(P,Q,C,T,rot){var L=d2(P,Q);if(L<1e-6)return "";var u=[(Q[0]-P[0])/L,(Q[1]-P[1])/L],n=[u[1],-u[0]],mx=(P[0]+Q[0])/2,my=(P[1]+Q[1])/2;if((C[0]-mx)*n[0]+(C[1]-my)*n[1]>0)n=[-n[0],-n[1]];
    var tl=tamAba(L),k1=Math.min(tl,L*.25),p3=T([Q[0]-u[0]*k1+n[0]*tl,Q[1]-u[1]*k1+n[1]*tl]),p4=T([P[0]+u[0]*k1+n[0]*tl,P[1]+u[1]*k1+n[1]*tl]),A=T(P),B=T(Q),tx=T([mx+n[0]*tl*.5,my+n[1]*tl*.5]);
    return '<path d="M'+A[0]+" "+A[1]+"L"+p4[0]+" "+p4[1]+"L"+p3[0]+" "+p3[1]+"L"+B[0]+" "+B[1]+'" fill="#ede9fe" stroke="#111" stroke-width=".12"/><line x1="'+A[0]+'" y1="'+A[1]+'" x2="'+B[0]+'" y2="'+B[1]+'" stroke="#2563eb" stroke-width=".1" stroke-dasharray=".4 .3"/><text x="'+tx[0]+'" y="'+tx[1]+'" font-size="'+Math.min(.42,tl*.7).toFixed(2)+'" text-anchor="middle" dominant-baseline="middle" fill="#6d28d9">'+rot+'</text>';}
// --- escala: leva a malha para uma largura alvo (cm)
function escalar(m,largura){var x0=1e9,x1=-1e9;m.V.forEach(function(v){x0=Math.min(x0,v[0]);x1=Math.max(x1,v[0]);});var k=largura/Math.max(1e-9,x1-x0);return {V:m.V.map(function(v){return mul(v,k);}),F:m.F.map(function(f){return f.slice();}),cor:m.cor};}
// relatório de tudo num objeto só
function relatorio(m,opc){opc=opc||{};var ar=arestas(m),A=areas(m),T=topologia(m,ar),pl=planificar(m,{limite:{w:(opc.largura||19)-1.8,h:(opc.altura||27.7)-1.8}}),cf=conferir(pl),fo=folhas(pl,opc);
    var corte=0,dobra=0;pl.arestas.lista.forEach(function(e){if(e.plan==="dobra"){if(e.tipo!=="plana")dobra+=e.comp;}else corte+=e.comp;}); /* as arestas classificadas são as da planificação */
    return {areas:A,arestas:ar,topologia:T,plan:pl,conf:cf,folhas:fo,corte:corte,dobra:dobra};}
var API={tamAba:tamAba,areas:areas,arestas:arestas,topologia:topologia,planificar:planificar,conferir:conferir,folhas:folhas,moldeSVG:moldeSVG,escalar:escalar,relatorio:relatorio,normal:normal};
if(typeof module!=="undefined"&&module.exports)module.exports=API;else raiz.geoCalculosV16=API;
}(typeof window!=="undefined"?window:this));

