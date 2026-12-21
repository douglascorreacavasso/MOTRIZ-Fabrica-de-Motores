// Motor de dobras por camadas (Claude, 08/11). Separado da tela para poder ser testado no Node (node testar_dobras.js).
// Cada face guarda p = [[x, y, u, v, z?], ...]: (x, y) é a posição dobrada, (u, v) é o ponto de origem no papel aberto,
// z só existe nas formas 3D finais. c = camada (quem está por cima), virada = mostra o verso, k = passo em que a face se moveu.
// Tipos de passo:
//   dobra simples   {p,q,mover} ou {leva:[A,B]}; tipo "vale"/"montanha"; filtros camadas:"cima"/"baixo", acima, abaixo, de, xmin..ymax
//   vinco           igual à dobra simples + vinco:true (dobra e desdobra: só deixa a marca)
//   virar           {virar:true} vira o modelo de lado (esquerda <-> direita)
//   bolso           dobra simples + bolso:true (a ponta entra por baixo da camada de cima, em vez de ficar por cima de tudo)
//   colapso         {grupos:[...]} várias dobras ao mesmo tempo: cada grupo leva um pedaço (triângulo r) para o triângulo "para"
//   forma 3D        {pose3d:function(u){...}} posição rígida em 3D (u de 0 a 1 anima a abertura); a função pode devolver escalaGap (0 a 1) para encolher o afastamento entre camadas
//   inflar          {inflar:{h,borda}} enche de ar (aproximação visual: o papel real estica e enruga)
//   invertida       {invertida:"dentro"|"fora", p,q ou leva, mover} dobra invertida (pescoço, rabo, cabeça); só a aba segura
//   pétala          {petala:true, ponta, topo, esq, dir} dobra pétala num losango (base pássaro)
//   esmagada        {esmagar:true, v, a, h, camadas?, acima?} aba de 2 camadas no triângulo h-v-a (dobradiça h-v, beirada v-a) é
//                   aberta e esmagada até a beirada deitar em cima da dobradiça (25/11; exemplo: Base preliminar por esmagamento)
//   composta        {composta:[...]} vários movimentos num passo; atalhos: prega {prega,a,b,mover}, zigue-zague {zigue,a,b,mover},
//                   afundar aberto {afundar:"aberto",p,q,mover}
// Física (19/11): papel preso à aba vai junto (nunca rasga); a altura das camadas é resolvida pelo próprio motor (acomodar) para
// papel não atravessar papel (camadasOk). Se não existe arrumação possível, o passo fica marcado s._semLugar ("impossivel" ou
// "limite") e a tela pode avisar. Conferência: node testar_dobras_novas.js e node tests/ataque_dobras.js 10000.
(function(raiz){
"use strict";
var EPS=1e-9,SOBE_K=typeof DOBRA_SOBE_K!=="undefined"?DOBRA_SOBE_K:1; // 19/11: subir para a altura final mais cedo (antes de encostar no resto do papel)
function lado(p,a,d){return (p[0]-a[0])*d[1]-(p[1]-a[1])*d[0];}
function refletir(p,a,d){var t=((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/(d[0]*d[0]+d[1]*d[1]);var q=[a[0]+t*d[0],a[1]+t*d[1]];return [2*q[0]-p[0],2*q[1]-p[1]];}
function mix(p,q,t){var r=[];for(var i=0;i<p.length;i++)r.push(p[i]+t*(q[i]-p[i]));return r;}
// corta um polígono por uma reta; i0 = índice da coordenada usada (0 = dobrado, 2 = papel aberto)
function cortarEm(poli,a,d,i0){var A=[],B=[],n=poli.length;
    for(var i=0;i<n;i++){var p=poli[i],q=poli[(i+1)%n],lp=lado([p[i0],p[i0+1]],a,d),lq=lado([q[i0],q[i0+1]],a,d);
        if(lp>=-EPS)A.push(p); if(lp<=EPS)B.push(p);
        if((lp>EPS&&lq<-EPS)||(lp<-EPS&&lq>EPS)){var x=mix(p,q,lp/(lp-lq));A.push(x);B.push(x);}}
    return [A.length>=3?A:null,B.length>=3?B:null];}
function cortar(poli,a,d){return cortarEm(poli,a,d,0);}
function areaEm(p,i0){var s=0;for(var i=0;i<p.length;i++){var q=p[(i+1)%p.length];s+=p[i][i0]*q[i0+1]-q[i0]*p[i][i0+1];}return s/2;}
function area(p){return Math.abs(areaEm(p,0));}
function areaUV(p){return Math.abs(areaEm(p,2));}
function papel(w,h){return [{p:[[0,0,0,0],[w,0,w,0],[w,h,w,h],[0,h,0,h]],c:0,virada:false,k:0}];}
function copiar(f){return f.map(function(x){return {p:x.p.map(function(v){return v.slice();}),c:x.c,virada:x.virada,k:x.k||0,d3:x.d3};});}
function faixaC(faces){var a=1e9,b=-1e9;faces.forEach(function(f){if(f.c<a)a=f.c;if(f.c>b)b=f.c;});return [a,b];}
function centro(p){var x=0,y=0;p.forEach(function(v){x+=v[0];y+=v[1];});return [x/p.length,y/p.length];}
// recorta pelo polígono convexo (em xy se i0 = 0, no papel aberto se i0 = 2)
function recortar(p,poli,i0){var ccw=areaEm(poli.map(function(q){return [q[0],q[1]];}),0)>0,out=p;
    for(var i=0;i<poli.length&&out;i++){var a=poli[i],b=poli[(i+1)%poli.length],d=[b[0]-a[0],b[1]-a[1]],c=cortarEm(out,a,d,i0);out=ccw?c[1]:c[0];}
    return out;}
function resolver(s){
    if(s.leva){var A=s.leva[0],B=s.leva[1],m=[(A[0]+B[0])/2,(A[1]+B[1])/2];return {a:m,d:[-(B[1]-A[1]),B[0]-A[0]],mover:A};}
    return {a:s.p,d:[s.q[0]-s.p[0],s.q[1]-s.p[1]],mover:s.mover};
}
function escolhida(f,s,meio){
    if(s._sel&&!s._sel(f))return false; // 19/11: seleção por origem no papel aberto (dobras compostas)
    if(s.de!==undefined&&f.k!==s.de)return false;
    if(s.acima!==undefined&&!(f.c>s.acima))return false;
    if(s.abaixo!==undefined&&!(f.c<s.abaixo))return false;
    if(s.camadas==="cima"&&f.c<meio)return false;
    if(s.camadas==="baixo"&&f.c>=meio)return false; // só as camadas de baixo (ex.: a segunda asa do avião, dobrada para trás)
    if(s.xmin!==undefined||s.xmax!==undefined||s.ymin!==undefined||s.ymax!==undefined){var c=centro(f.p);
        if(s.xmin!==undefined&&c[0]<s.xmin)return false;if(s.xmax!==undefined&&c[0]>s.xmax)return false;
        if(s.ymin!==undefined&&c[1]<s.ymin)return false;if(s.ymax!==undefined&&c[1]>s.ymax)return false;}
    return true;}
function dobrar(faces,s){
    // "cima"/"baixo" = metade das FOLHAS da pilha (mediana das camadas), não o meio do intervalo de números: com o avião dobrado ao
    // meio, o meio do intervalo (-8..4 → -2) punha as duas metades grandes do papel (camadas -1 e 0) na mesma asa (erro apontado pelo Douglas, 09/11)
    var r=resolver(s),sinal=lado(r.mover,r.a,r.d)>=0?1:-1,saida=[],moveis=[],vincos=[],pend=[],cs=faces.map(function(f){return f.c;}).filter(function(c,i,l){return l.indexOf(c)===i;}).sort(function(a,b){return a-b;}),n=cs.length,meio=n?(cs[Math.floor((n-1)/2)]+cs[Math.floor(n/2)])/2:0;
    faces.forEach(function(f){
        var alvo=escolhida(f,s,meio),cc=alvo?cortar(f.p,r.a,r.d):[null,null];
        var vc=null;if(cc[0]&&cc[1]){var es=cc[0].filter(function(v){return Math.abs(lado(v,r.a,r.d))<1e-9;});if(es.length>=2){vc={a:es[0].slice(2,4),b:es[es.length-1].slice(2,4),m:(s.tipo==="montanha")!==f.virada};vincos.push(vc);}}
        if(!alvo){saida.push(f);if(cc[0]&&cc[1])pend.push({f:f,i:saida.length-1,mv:sinal>0?cc[0]:cc[1],fx:sinal>0?cc[1]:cc[0]});else{var so=cc[0]||cc[1];if(!so){var c2=cortar(f.p,r.a,r.d);if(c2[0]&&c2[1])pend.push({f:f,i:saida.length-1,mv:sinal>0?c2[0]:c2[1],fx:sinal>0?c2[1]:c2[0]});else if(c2[sinal>0?0:1])pend.push({f:f,i:saida.length-1,mv:c2[sinal>0?0:1],fx:null});}}return;}
        var mv=sinal>0?cc[0]:cc[1],fx=sinal>0?cc[1]:cc[0],nfx=null;
        if(fx&&area(fx)>1e-9){nfx={p:fx,c:f.c,virada:f.virada,k:f.k};saida.push(nfx);}
        if(mv&&area(mv)>1e-9)moveis.push({p:mv,c:f.c,virada:f.virada,k:f.k,_orig:f,_fx:nfx,_vc:vc});
    });
    if(s.aba||(s.invertida&&s.aba!==false)){var sel=abaSegura(moveis,r.mover);if(sel.length<moveis.length){
        // as partes que ficam voltam inteiras (sem o corte da linha) e o vinco delas sai da lista
        moveis.forEach(function(f,i){if(sel.indexOf(i)>=0)return;var k=f._fx?saida.indexOf(f._fx):-1;if(k>=0)saida[k]=f._orig;else saida.push(f._orig);
            if(f._vc){var j=vincos.indexOf(f._vc);if(j>=0)vincos.splice(j,1);}});
        moveis=sel.map(function(i){return moveis[i];});}}
    moveis.forEach(function(f){delete f._orig;delete f._fx;delete f._vc;});
    // PAPEL PRESO VAI JUNTO (Claude, 19/11): os filtros (só a camada de cima, só o passo k...) escolhem a aba, mas papel de verdade não
    // rasga. Toda parte do lado que dobra que esteja presa (mesmo ponto do papel aberto, fora da linha) a uma parte que dobra vai junto.
    // Achado no balão: "enfie a pontinha no bolso" dobrava só a pontinha e rasgava a dobradiça dela (0,18 de rasgo).
    var puxadas=0;if(!s.semFechar&&moveis.length&&pend.length){var mud=true;while(mud){mud=false;
        for(var pi=0;pi<pend.length;pi++){var P=pend[pi];if(P.feito||!P.mv||area(P.mv)<1e-9)continue;
            if(moveis.some(function(g){return presas(P.mv,g.p,r);})){P.feito=true;mud=true;puxadas++;
                if(P.fx&&area(P.fx)>1e-9)saida[P.i]={p:P.fx,c:P.f.c,virada:P.f.virada,k:P.f.k};else saida[P.i]=null;
                moveis.push({p:P.mv,c:P.f.c,virada:P.f.virada,k:P.f.k});
                var es2=(P.fx||[]).filter(function(v){return Math.abs(lado(v,r.a,r.d))<1e-9;});if(P.fx&&es2.length>=2)vincos.push({a:es2[0].slice(2,4),b:es2[es2.length-1].slice(2,4),m:(s.tipo==="montanha")!==P.f.virada});}}}
        saida=saida.filter(function(f){return f;});}
    return {fixas:saida,moveis:moveis,linha:r,sinal:sinal,vale:s.tipo!=="montanha",vincos:vincos,puxadas:puxadas};
}
// duas partes estão presas se têm um mesmo ponto do papel aberto (vértice de uma na borda da outra, em u,v) fora da linha de dobra
function presas(A,B,r){var naB=function(P,v){for(var i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length],dx=b[2]-a[2],dy=b[3]-a[3],l2=dx*dx+dy*dy;
        if(l2<1e-14){if(Math.abs(a[2]-v[2])<1e-7&&Math.abs(a[3]-v[3])<1e-7)return true;continue;}var t=((v[2]-a[2])*dx+(v[3]-a[3])*dy)/l2;if(t<-1e-7||t>1+1e-7)continue;
        var ex=a[2]+t*dx-v[2],ey=a[3]+t*dy-v[3];if(ex*ex+ey*ey<1e-12)return true;}return false;};
    var fora=function(v){return Math.abs(lado(v,r.a,r.d))>1e-7;};
    for(var i=0;i<A.length;i++)if(fora(A[i])&&naB(B,A[i]))return true;
    for(var j=0;j<B.length;j++)if(fora(B[j])&&naB(A,B[j]))return true;return false;}
// ABA SEGURA (Claude, 19/11): a linha de dobra é infinita e cortava também partes do modelo longe da mão (na cabeça do cisne, a
// linha passava pelo corpo e o corpo dobrava junto). Papel de verdade só mexe na aba que você segura: as partes do lado que
// dobra ligadas pelo papel (aresta comum no papel aberto, u,v) às camadas que estão debaixo do ponto "mover".
function abaSegura(pecas,m){var K=function(v){return Math.round(v[2]*1e6)+"_"+Math.round(v[3]*1e6);},chaves=pecas.map(function(f){return f.p.map(K);});
    var naBorda=function(f,v){for(var i=0;i<f.p.length;i++){var a=f.p[i],b=f.p[(i+1)%f.p.length],dx=b[2]-a[2],dy=b[3]-a[3],l2=dx*dx+dy*dy;if(l2<1e-14)continue;
        var t=((v[2]-a[2])*dx+(v[3]-a[3])*dy)/l2;if(t<-1e-7||t>1+1e-7)continue;var ex=a[2]+t*dx-v[2],ey=a[3]+t*dy-v[3];if(ex*ex+ey*ey<1e-12)return true;}return false;};
    var ligadas=function(i,j){var n=0;chaves[i].forEach(function(k,a){if(chaves[j].indexOf(k)>=0||naBorda(pecas[j],pecas[i].p[a]))n++;});
        if(n<2)pecas[j].p.forEach(function(v,b){if(chaves[i].indexOf(chaves[j][b])<0&&naBorda(pecas[i],v))n++;});return n>=2;};
    var fila=[],visto={};pecas.forEach(function(f,i){if(dentro(f.p,m)){fila.push(i);visto[i]=1;}});
    if(!fila.length)return pecas.map(function(f,i){return i;});
    for(var q=0;q<fila.length;q++)for(var j=0;j<pecas.length;j++)if(!visto[j]&&ligadas(fila[q],j)){visto[j]=1;fila.push(j);}
    return fila.sort(function(a,b){return a-b;});}
function aplicar(m,s,idx){ // estado final depois da dobra simples
    if(!m.moveis.length)return copiar(m.fixas);
    var cs=m.fixas.concat(m.moveis).map(function(f){return f.c;}),maxC=Math.max.apply(0,cs),minC=Math.min.apply(0,cs);
    var ms=m.moveis.map(function(f){return f.c;}),mx=Math.max.apply(0,ms),mn=Math.min.apply(0,ms),n=mx-mn+1;
    var bolso=s&&s.bolso,topoLocal=null,baseLocal=null;
    var novas=m.moveis.map(function(f){return f.p.map(function(v){var q=refletir(v,m.linha.a,m.linha.d),r=v.slice();r[0]=q[0];r[1]=q[1];return r;}).reverse();});
    if(bolso){ // a ponta entra no bolso: fica logo abaixo da camada mais alta (vale) ou logo acima da mais baixa (montanha) do lugar onde cai
        topoLocal=-1e9;baseLocal=1e9;novas.forEach(function(p){var c0=centro(p);m.fixas.forEach(function(g){if(dentro(g.p,c0)){topoLocal=Math.max(topoLocal,g.c);baseLocal=Math.min(baseLocal,g.c);}});});
        if(topoLocal<-1e8){topoLocal=maxC;baseLocal=minC;}}
    var res=copiar(m.fixas).concat(m.moveis.map(function(f,i){
        var c=bolso?(m.vale?topoLocal-.5+(mx-f.c)/(n+1)*.4:baseLocal+.5-(f.c-mn)/(n+1)*.4):(m.vale?maxC+1+(mx-f.c):minC-1-(f.c-mn));
        return {p:novas[i],virada:!f.virada,c:c,k:idx||0};}));
    if(s&&s.semLugar)return res;
    // LUGAR FÍSICO DAS CAMADAS (Claude, 19/11): se o lugar pedido faz papel atravessar papel (conferido por camadasOk), procura o vão
    // mais perto do pedido onde a aba cabe, com a ordem dela invertida (giro de 180°). Achado no balão ("enfie no bolso").
    var nf=m.fixas.length;if(camadasOk(res).ok)return res;
    var quer=res.slice(nf).map(function(f){return f.c;}),cs=acomodar(m.fixas,res.slice(nf),quer);
    if(cs){if(s)s._lugar={resolvido:true};return copiar(m.fixas).concat(res.slice(nf).map(function(f,i){return {p:f.p,c:cs[i],virada:f.virada,k:f.k};}));}
    if(s)s._semLugar=acomodar.motivo||true;return res;
}
function dentro(p,q){var s=0;for(var i=0;i<p.length;i++){var a=p[i],b=p[(i+1)%p.length],l=lado(q,a,[b[0]-a[0],b[1]-a[1]]);if(Math.abs(l)<1e-12)continue;if(!s)s=l>0?1:-1;else if((l>0?1:-1)!==s)return false;}return true;}
function caixa(faces){var x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;faces.forEach(function(f){f.p.forEach(function(v){x0=Math.min(x0,v[0]);x1=Math.max(x1,v[0]);y0=Math.min(y0,v[1]);y1=Math.max(y1,v[1]);});});return {x0:x0,x1:x1,y0:y0,y1:y1,cx:(x0+x1)/2,cy:(y0+y1)/2};}
function virar(faces,idx){var b=caixa(faces);
    return faces.map(function(f){return {p:f.p.map(function(v){var r=v.slice();r[0]=2*b.cx-v[0];return r;}).reverse(),c:-f.c,virada:!f.virada,k:f.k};});}
// --- afins
function base2(a,b,c){var e1=[b[0]-a[0],b[1]-a[1]],e2=[c[0]-a[0],c[1]-a[1]],det=e1[0]*e2[1]-e1[1]*e2[0];return {a:a,e1:e1,e2:e2,det:det};}
function coords(B,q){var x=q[0]-B.a[0],y=q[1]-B.a[1];return [(x*B.e2[1]-y*B.e2[0])/B.det,(B.e1[0]*y-B.e1[1]*x)/B.det];}
function aplicarAfim(de,para,q){var B=base2(de[0],de[1],de[2]),st=coords(B,q),A=para[0],P=para[1],C=para[2],out=[];
    for(var i=0;i<A.length;i++)out.push(A[i]+st[0]*(P[i]-A[i])+st[1]*(C[i]-A[i]));return out;}
function inverte(de,para){var a=base2(de[0],de[1],de[2]).det,b=base2(para[0],para[1],para[2]).det;return (a>0)!==(b>0);}
// colapso: cada grupo pega as faces do lado indicado dentro do triângulo r e as leva para "para"
function remapear(faces,s,idx,comOrigem){
    var fc=faixaC(faces),t=s.limite!==undefined?s.limite:(fc[0]+fc[1])/2,saida=[];
    s.grupos.forEach(function(g){var poli=g.poli||g.r,flip=inverte(g.r,g.para);
        faces.forEach(function(f){
            var frente=f.c>t;if(g.lado==="frente"&&!frente)return;if(g.lado==="tras"&&frente)return;
            if(g.so&&!escolhida(f,g.so,t))return;
            var p=recortar(f.p,poli,0);if(!p||area(p)<1e-10)return;
            var np=p.map(function(v){var q=aplicarAfim(g.r,g.para,[v[0],v[1]]),r=v.slice();r[0]=q[0];r[1]=q[1];return r;});
            var c;if(g.c!==undefined)c=g.c+(f.c-fc[0])*.001;else{var d=frente?f.c-t:t-f.c,topo=(g.lado!=="tras")!==flip;c=topo?d:-d;}
            var nf={p:flip?np.reverse():np,c:c,virada:flip?!f.virada:f.virada,k:idx||0};
            if(comOrigem){nf.o=(flip?p.slice().reverse():p).map(function(v){return v.slice();});nf.oc=f.c;nf.oi=faces.indexOf(f);}
            saida.push(nf);});});
    return saida;}
// forma 3D rígida: regiões em xy (padrão) ou no papel aberto (em:"uv")
function sub3(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];}function cruz(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
function unit(a){var l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];}
function posar(faces,def,gap){var fc=faixaC(faces),meio=def.meio==="baixo"?fc[0]:def.meio==="cima"?fc[1]:def.meio!==undefined?def.meio:(fc[0]+fc[1])/2, /* 30/11: meio "baixo"/"cima" = a dobradiça na face de trás/da frente da pilha (dobra para trás sem a frente passar pelas camadas de trás) */i0=def.em==="uv"?2:0,saida=[];
    // 25/11: a pilha ainda deitada (zMundo) usa a ALTURA LOCAL, a mesma do desenho do passo anterior; sem isso o primeiro quadro da tigela
    // (48 camadas) pulava 13% do tamanho, porque o passo anterior já é desenhado com a altura local desde 23/11
    var hL=(def.zMundo||def.alturaLocal)&&faces.some(function(f){return !f.d3;})?alturas(faces):null; /* 06/12: forma 3D já traz a altura em f.h (não recalcula a cada quadro) */ /* 30/11: def.alturaLocal = a espessura das camadas pela altura local (só as folhas empilhadas ali), não pela numeração do modelo inteiro */
    def.regioes.forEach(function(g){var poli=g.poli||g.de,o=areaEm(g.de.map(function(q){return [q[0],q[1]];}),0)>0?1:-1,
        n=unit(cruz(sub3(g.para[1],g.para[0]),sub3(g.para[2],g.para[0]))).map(function(x){return x*o;});
        faces.forEach(function(f,fi){if(g.filtro&&!g.filtro(f))return; /* 26/11 (tsuru): região escolhe as placas pela origem no papel aberto (u,v), não pela camada */
            if(g.lado==="frente"&&f.c<=meio)return;if(g.lado==="tras"&&f.c>meio)return;if(g.cmin!==undefined&&f.c<g.cmin)return;if(g.cmax!==undefined&&f.c>g.cmax)return;
            var p=recortar(f.p,poli,i0);if(!p||(i0?areaUV(p):area(p))<1e-10)return;var hF=def.alturaLocal?(!f.d3?(hL?hL[fi]:undefined):f.h):undefined,off=(hF!==undefined?hF+(def.desempate||0)*(f.c-meio) /* 06/12: altura local (a forma 3D herda a do papel deitado em f.h; desempate = camadas que só se encostam no 3D não ficam no mesmo lugar) */:(f.c-meio))*gap*(def.escalaGap!==undefined?def.escalaGap:1)*(i0&&f.virada?-1:1); // escalaGap: forma com muitas camadas empilhadas (ex.: tigela, 48) não precisa do afastamento inteiro entre camadas
            var zm=def.zMundo||0,wL=hL&&!f.d3?Math.pow(zm,typeof DOBRA_PILHA_K==="undefined"?4:DOBRA_PILHA_K):0,oz=((f.c-meio)*(1-wL)+(wL?hL[fi]*wL:0))*gap*(def.escalaGap!==undefined?def.escalaGap:1); /* zMundo: camadas empilhadas em z do mundo (pilha ainda deitada) */
            saida.push({p:p.map(function(v){var Q=aplicarAfim(g.de,g.para,[v[i0],v[i0+1]]);return [Q[0]+n[0]*off*(1-zm),Q[1]+n[1]*off*(1-zm),v[2],v[3],Q[2]+n[2]*off*(1-zm)+oz*zm];}),c:f.c,virada:f.virada,k:f.k,d3:true,sub:g.sub,h:hF});});}); /* g.sub: malha fina (barco), sem riscar as arestas internas */
    return saida;}
// inflar: o ar empurra as camadas da frente para cima e as de trás para baixo (perfil de almofada quase cúbica)
function casco(pts){pts=pts.slice().sort(function(a,b){return a[0]-b[0]||a[1]-b[1];});var cr=function(o,a,b){return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);},lo=[],hi=[],i;
    for(i=0;i<pts.length;i++){while(lo.length>=2&&cr(lo[lo.length-2],lo[lo.length-1],pts[i])<=0)lo.pop();lo.push(pts[i]);}
    for(i=pts.length-1;i>=0;i--){while(hi.length>=2&&cr(hi[hi.length-2],hi[hi.length-1],pts[i])<=0)hi.pop();hi.push(pts[i]);}
    hi.pop();lo.pop();return lo.concat(hi);}
function distBorda(h,q){var m=1e9;for(var i=0;i<h.length;i++){var a=h[i],b=h[(i+1)%h.length],d=[b[0]-a[0],b[1]-a[1]],L=Math.hypot(d[0],d[1]);m=Math.min(m,-lado(q,a,d)/L);}return m;}
function triangular(p,niv){var tris=[];for(var i=1;i<p.length-1;i++)tris.push([p[0],p[i],p[i+1]]);
    for(var k=0;k<niv;k++){var nt=[];tris.forEach(function(t){var a=mix(t[0],t[1],.5),b=mix(t[1],t[2],.5),c=mix(t[2],t[0],.5);nt.push([t[0],a,c],[a,t[1],b],[c,b,t[2]],[a,b,c]);});tris=nt;}return tris;}
function inflar(faces,def,u,gap){var pts=[];faces.forEach(function(f){f.p.forEach(function(v){pts.push([v[0],v[1]]);});});
    var h=casco(pts),fc=faixaC(faces),meio=def.meio!==undefined?def.meio:(fc[0]+fc[1])/2,saida=[],borda=def.borda||.06,H=(def.h||.12)*u,encolhe=def.encolhe||0,cy=caixa(faces).cy;
    faces.forEach(function(f){var sg=f.c>meio?1:-1;triangular(f.p,def.niveis||2).forEach(function(t){
        saida.push({p:t.map(function(v){var d=Math.max(0,distBorda(h,v)),x=Math.min(1,d/borda),pr=x*x*(3-2*x);return [v[0],cy+(v[1]-cy)*(1-encolhe*u),v[2],v[3],(f.c-meio)*gap*(1-u*.6)+sg*H*pr];}),c:f.c,virada:f.virada,k:f.k,d3:true,sub:true});});});
    return saida;}
// movimento rígido entre dois triângulos (ou polígonos) congruentes no espaço, interpolado em u: rotação por quatérnio + translação
function frame3(P){var a=P[0],b=P[1],c=P[2],e1=unit(sub3(b,a)),n=unit(cruz(sub3(b,a),sub3(c,a))),e2=cruz(n,e1);return [e1,e2,n];}
function matQuat(m){var tr=m[0][0]+m[1][1]+m[2][2],q;if(tr>0){var S=Math.sqrt(tr+1)*2;q=[.25*S,(m[2][1]-m[1][2])/S,(m[0][2]-m[2][0])/S,(m[1][0]-m[0][1])/S];}
    else if(m[0][0]>m[1][1]&&m[0][0]>m[2][2]){S=Math.sqrt(1+m[0][0]-m[1][1]-m[2][2])*2;q=[(m[2][1]-m[1][2])/S,.25*S,(m[0][1]+m[1][0])/S,(m[0][2]+m[2][0])/S];}
    else if(m[1][1]>m[2][2]){S=Math.sqrt(1+m[1][1]-m[0][0]-m[2][2])*2;q=[(m[0][2]-m[2][0])/S,(m[0][1]+m[1][0])/S,.25*S,(m[1][2]+m[2][1])/S];}
    else{S=Math.sqrt(1+m[2][2]-m[0][0]-m[1][1])*2;q=[(m[1][0]-m[0][1])/S,(m[0][2]+m[2][0])/S,(m[1][2]+m[2][1])/S,.25*S];}return q;}
function quatRot(q,v){var w=q[0],x=q[1],y=q[2],z=q[3],ix=w*v[0]+y*v[2]-z*v[1],iy=w*v[1]+z*v[0]-x*v[2],iz=w*v[2]+x*v[1]-y*v[0],iw=-x*v[0]-y*v[1]-z*v[2];
    return [ix*w+iw*-x+iy*-z-iz*-y,iy*w+iw*-y+iz*-x-ix*-z,iz*w+iw*-z+ix*-y-iy*-x];}
function slerp(q,u){var d=q[0];if(d<0){q=q.map(function(x){return -x;});d=-d;}if(d>.9995){var r=[1-u+u*q[0],u*q[1],u*q[2],u*q[3]],l=Math.hypot(r[0],r[1],r[2],r[3]);return r.map(function(x){return x/l;});}
    var th=Math.acos(Math.min(1,d)),s0=Math.sin((1-u)*th)/Math.sin(th),s1=Math.sin(u*th)/Math.sin(th);return [s0+s1*q[0],s1*q[1],s1*q[2],s1*q[3]];}
// movimento de parafuso (Chasles): o pedaço gira em volta do seu eixo de rotação e anda só ao longo dele. Quando o pedaço tem um
// ponto fixo (ex.: a ponta do chapéu, que fica no mesmo lugar), ele gira em volta dessa ponta, como o papel de verdade na mão.
function movRigido(P0,P1,u){if(P0.length<3)return function(q){return q;};var A=frame3(P0),B=frame3(P1),R=[[0,0,0],[0,0,0],[0,0,0]];
    for(var i=0;i<3;i++)for(var j=0;j<3;j++){var s0=0;for(var k=0;k<3;k++)s0+=B[k][i]*A[k][j];R[i][j]=s0;}
    var q=matQuat(R);if(q[0]<0)q=q.map(function(x){return -x;});var Rp=function(p){return quatRot(q,p);},t=sub3(P1[0],Rp(P0[0])),sn=Math.hypot(q[1],q[2],q[3]),ax=sn>1e-9?[q[1]/sn,q[2]/sn,q[3]/sn]:[0,0,1],
        ta=t[0]*ax[0]+t[1]*ax[1]+t[2]*ax[2],tp=[t[0]-ax[0]*ta,t[1]-ax[1]*ta,t[2]-ax[2]*ta],x0=[0,0,0];
    if(sn>1e-6){/* ponto do eixo: resolve (I−R)x = tp no plano perpendicular ao eixo (média de iterações de ponto fixo) */var th=2*Math.atan2(sn,q[0]),c=Math.cos(th),si=Math.sin(th),w=cruz(ax,tp);
        x0=[tp[0]/2+w[0]*(1+c)/(2*si),tp[1]/2+w[1]*(1+c)/(2*si),tp[2]/2+w[2]*(1+c)/(2*si)];}
    var qu=slerp(q,u);return function(p){if(sn<=1e-6)return [p[0]+t[0]*u,p[1]+t[1]*u,p[2]+t[2]*u];var r=quatRot(qu,sub3(p,x0));return [r[0]+x0[0]+ax[0]*ta*u,r[1]+x0[1]+ax[1]*ta*u,r[2]+x0[2]+ax[2]*ta*u];};}
// ===================== DOBRAS COMPOSTAS (Claude, 19/11/2026, pedidos STU-006 e STU-008 do Origami Studio) =====================
// DOBRA INVERTIDA {invertida:"dentro"|"fora", p,q ou leva, mover, + os filtros da dobra simples (camadas, acima, abaixo, xmin...)}:
// a ponta de uma aba de várias camadas troca de lado em volta da linha, entrando entre as camadas (por dentro) ou abraçando a aba
// por fora. É o pescoço, o rabo e a cabeça do tsuru. Ordem das camadas: as dobradiças de cada camada (na linha) não podem se cruzar.
// Com as camadas da aba numeradas de baixo para cima, isso dá, nos dois casos, as pontas que mudam de lado empilhadas de cima para
// baixo na MESMA ordem crescente (metade de cima da aba primeiro, depois a de baixo). Por dentro elas ficam entre a metade de cima e a
// de baixo da própria aba; por fora, a metade de cima vai por cima de tudo e a de baixo por baixo de tudo.
// AFUNDAR (aberto) é a invertida por dentro com todas as camadas da ponta escolhidas.
function camadasDaAba(m){var cs=m.moveis.concat(m.fixas.filter(function(f){return f._aba;})).map(function(f){return f.c;});
    var u=cs.filter(function(c,i,l){return l.indexOf(c)===i;}).sort(function(a,b){return a-b;}),n=u.length;return {u:u,meio:n?(u[Math.floor((n-1)/2)]+u[Math.floor(n/2)])/2:0};}
function aplicarInvertida(m,s,idx){
    if(!m.moveis.length)return copiar(m.fixas);
    var A=camadasDaAba(m),u=A.u,meio=A.meio;
    if(u.length<2){m.vale=s.invertida!=="fora";return aplicar(m,{tipo:s.invertida==="fora"?"montanha":"vale"},idx);} // aba de uma camada só: vira dobra simples (vale por dentro, montanha por fora)
    var dentro=s.invertida!=="fora",cima=[],baixo=[];
    m.moveis.forEach(function(f,i){(f.c>meio?cima:baixo).push(i);});
    var porC=function(a,b){return m.moveis[a].c-m.moveis[b].c;};cima.sort(porC);baixo.sort(porC);
    var todos=m.fixas.concat(m.moveis).map(function(f){return f.c;}),maxC=Math.max.apply(0,todos),minC=Math.min.apply(0,todos),novoC={};
    var topoBaixo=u.filter(function(c){return c<meio;}),baseCima=u.filter(function(c){return c>meio;});
    if(dentro){var lo=topoBaixo.length?topoBaixo[topoBaixo.length-1]:minC,hi=baseCima.length?baseCima[0]:maxC,seq=cima.concat(baixo),N=seq.length;
        seq.forEach(function(i,k){novoC[i]=hi-(k+1)*(hi-lo)/(N+1);});}
    else{cima.forEach(function(i,k){novoC[i]=maxC+(cima.length-k);});baixo.forEach(function(i,k){novoC[i]=minC-(k+1);});}
    var novas=m.moveis.map(function(f){return f.p.map(function(v){var q=refletir(v,m.linha.a,m.linha.d),r=v.slice();r[0]=q[0];r[1]=q[1];return r;}).reverse();});
    var monta=function(cs){return copiar(m.fixas).concat(m.moveis.map(function(f,i){return {p:novas[i],c:cs[i],virada:!f.virada,k:idx||0};}));};
    var res=monta(m.moveis.map(function(f,i){return novoC[i];}));if(s.semLugar||camadasOk(res).ok)return res;
    // LUGAR FÍSICO (Claude, 19/11): no afundar (ponta de 4 camadas da base preliminar) a regra acima punha todas as pontas no meio da
    // pilha e o papel atravessava papel. Cada ponta que entra fica colada na camada de onde saiu, por cima ou por baixo dela:
    // procura a combinação (por camada de origem) que o papel aceita, preferindo "para dentro da aba" (para o meio).
    var nf2=m.fixas.length,cs2=acomodar(m.fixas,res.slice(nf2),res.slice(nf2).map(function(f){return f.c;}));
    if(cs2){s._lugar={resolvido:true};return monta(cs2);}
    s._semLugar=acomodar.motivo||true;return res;}
// animação: cada ponta gira rígida em volta da linha (o papel não estica); por dentro a metade de cima desce e a de baixo sobe (entram
// na aba), por fora a de cima sobe e a de baixo desce; a altura vai da camada de antes à de depois junto com o giro.
function quadroInvertidaRigida(faces,s,idx,u,gap,m,fin){
    var meio=camadasDaAba(m).meio,dentro=s.invertida!=="fora",us=u*u*(3-2*u),th=us*Math.PI,c=Math.cos(th),sn=Math.sin(th);
    var L=Math.hypot(m.linha.d[0],m.linha.d[1])||1,dx=m.linha.d[0]/L,dy=m.linha.d[1]/L,nx=dy*m.sinal,ny=-dx*m.sinal,nfx=m.fixas.length;
    // ALTURA LOCAL (23/11): alturas de antes (pela face de origem) e de depois (estado final); as partes paradas se ajeitam junto com o giro
    var a0f=alturasDe(faces,m.fixas),a0m=alturasDe(faces,m.moveis),A1=fin&&fin.length===nfx+m.moveis.length?alturas(fin):null,pf=(1-c)/2;
    var out=poligonos(m.fixas,gap,a0f.map(function(h0,i){return A1?h0+(A1[i]-h0)*pf:h0;}));
    m.moveis.forEach(function(f,i){var z0=a0m[i]*gap,z1=A1?A1[nfx+i]*gap:z0,emCima=f.c>meio,sg=dentro?(emCima?-1:1):(emCima?1:-1),sm=0;
        f.p.forEach(function(v){sm+=(v[0]-m.linha.a[0])*nx+(v[1]-m.linha.a[1])*ny;});var sgd=sm<0?-1:1;
        out.push({pts:f.p.map(function(v){var rx=v[0]-m.linha.a[0],ry=v[1]-m.linha.a[1],ao=rx*dx+ry*dy,a0=(rx*nx+ry*ny)*sgd,s1=a0*c,z=z0+(z1-z0)*(1-c)/2+sg*a0*sn;
            return [m.linha.a[0]+ao*dx+sgd*s1*nx,m.linha.a[1]+ao*dy+sgd*s1*ny,z,v[2],v[3]];}),virada:f.virada});});
    return out;}
// MOVIMENTO DA DOBRA INVERTIDA POR DENTRO COMO PAPEL DE VERDADE (Claude, 19/11): a ponta não pode atravessar o resto. No papel, a aba
// (duas metades ligadas pela lombada) se ABRE como um livro em volta da lombada, a ponta vira para dentro e o livro fecha. É o
// movimento rígido do vértice de 4 vincos (lombada antes e depois do vértice + as duas linhas da invertida): com a metade de cima da
// ponta girando ψ em volta da linha da invertida, a lombada da ponta só fica no plano do meio (sem atravessar a outra metade) se o
// livro estiver aberto φ = atan(cot(ψ/2)/cos α), α = ângulo entre a lombada e a linha. Fase 1 (u até 0,25): o livro abre;
// fase 2: a ponta vira (ψ de 0 a 180°) e o livro fecha junto (φ volta a 0, encaixa no estado final).
function quadroInvertida(faces,s,idx,u,gap){var m=dobrar(faces,s);if(!m.moveis.length)return poligonos(faces,gap);
    var CA=camadasDaAba(m);if(CA.u.length<2){var sim={p:m.linha.a,q:[m.linha.a[0]+m.linha.d[0],m.linha.a[1]+m.linha.d[1]],mover:m.linha.mover||resolver(s).mover,tipo:s.invertida==="fora"?"montanha":"vale",aba:true};
        return quadro(faces,sim,idx,u,gap);} // aba de uma camada: a invertida vira dobra simples (igual a aplicarInvertida)
    var dentro=s.invertida!=="fora",R=rigidez();
    // AJUSTE (não desfaz): o 1º candidato é o movimento que já estava certo; os outros só entram se deixam MENOS papel atravessando
    var cands=dentro?[{esc:1,A:.25},{esc:1,A:.15},{esc:.7,A:.25},{esc:1.25,A:.3},{esc:.45,A:.2},{esc:1,A:.25,corpo:1},{esc:1.5,A:.3,corpo:1},{esc:2.5,A:.35,corpo:1},{esc:.7,A:.25,corpo:1}]
                    :[{fora:0},{fora:.35},{fora:-.35},{fora:.7},{fora:-.7},{fora:1.1},{fora:-1.1}];
    // a escolha é medida (papel atravessando), então a lista é a mesma para todo papel; o tipo de papel muda a espessura e o motor escolhe
    // quando o motor teve de arrumar as camadas de outro jeito (s._lugar), o resultado pode ser na prática uma dobra simples (tudo por
    // cima ou tudo por baixo): então o motor da dobra simples também concorre, sem tirar o lugar do motor da invertida
    if(s._lugar)cands=cands.concat([{simples:"vale"},{simples:"montanha"}]);
    // 01/12 (tsuru, pescoço): a dobra simples do lugar da invertida atravessava o corpo em 9 de 21 quadros. Novos candidatos: a mesma
    // dobra com a parte que gira afastada da pilha no meio do caminho (como a mão que puxa a perna para fora antes de enfiar)
    if(s._lugar&&(typeof INV_SIMPLES_Z==="undefined"||INV_SIMPLES_Z))cands=cands.concat([{simples:"montanha",z:4},{simples:"montanha",z:-4},{simples:"montanha",z:10},{simples:"montanha",z:-10},{simples:"vale",z:4},{simples:"vale",z:-4},{simples:"vale",z:10},{simples:"vale",z:-10}]);
    var gera=function(c,uu){if(c.simples){var sim={p:m.linha.a,q:[m.linha.a[0]+m.linha.d[0],m.linha.a[1]+m.linha.d[1]],mover:resolver(s).mover,tipo:c.simples,aba:true};
        var qc=quadroCru(faces,sim,idx,uu,gap);if(c.z&&uu>0&&uu<1){var q0=quadroCru(faces,sim,idx,0,gap),dz=c.z*gap*Math.sin(Math.PI*uu);if(q0.length===qc.length)qc.forEach(function(P,i){var mov=P.pts.some(function(v,j){var w=q0[i].pts[j];return w&&Math.hypot(v[0]-w[0],v[1]-w[1],v[2]-w[2])>1e-6;});if(mov)P.pts.forEach(function(v){v[2]+=dz;});});}
        return qc;}return quadroInvertidaP(faces,s,idx,uu,gap,m,CA,c);};
    var par=typeof DOBRA_INV!=="undefined"?DOBRA_INV:ajustar("invertida",faces,s,idx,gap,cands,gera); /* DOBRA_INV: só para teste (força um motor) */
    return gera(par,u);}
function quadroInvertidaP(faces,s,idx,u,gap,m,CA,par){
    var fin=aplicarInvertida(m,s,idx),meio=CA.meio,dentro=s.invertida!=="fora";
    var lom=dentro&&typeof INVERTIDA_LIVRO!=="undefined"&&!INVERTIDA_LIVRO?null:lombada(m,meio);
    if(!lom)return quadroInvertidaRigida(faces,s,idx,u,gap,m,fin);
    var A=dentro?par.A:0,ps=u<=A?0:(u-A)/(1-A),psi=Math.PI*ps*ps*(3-2*ps),ca=Math.max(.05,Math.cos(lom.alfa)),pm=Math.min(Math.PI/2,lom.phiMax*(par.esc||1)),phi;
    if(!dentro)phi=0;else if(u<=A){var w=u/A;phi=pm*w*w*(3-2*w);}else{phi=psi<1e-6?pm:Math.min(pm,Math.atan2(Math.sin(psi),ca*(1-Math.cos(psi))));}
    var out=quadroInvertidaRigida(faces,s,idx,ps,gap,m,fin),nfx=m.fixas.length;
    // ALTURA LOCAL (23/11): a lombada fica no meio entre a metade de baixo e a de cima da aba, nas alturas do lugar
    var a0m=alturasDe(faces,m.moveis),hLo=-1e9,hHi=1e9;m.moveis.forEach(function(f,i){if(f.c>meio)hHi=Math.min(hHi,a0m[i]);else hLo=Math.max(hLo,a0m[i]);});
    var zm=(hLo<-1e8?(hHi>1e8?meio:hHi-.5):hHi>1e8?hLo+.5:(hLo+hHi)/2)*gap;
    var V=lom.V,es=lom.es,n=lom.n;
    function gira(P,ang){var rx=P[0]-V[0],ry=P[1]-V[1],al=rx*es[0]+ry*es[1],w=rx*n[0]+ry*n[1],z=P[2]-zm,c=Math.cos(ang),sn=Math.sin(ang),w2=w*c-z*sn,z2=w*sn+z*c;
        return [V[0]+al*es[0]+w2*n[0],V[1]+al*es[1]+w2*n[1],zm+z2,P[3],P[4]];}
    // por dentro: o corpo e a ponta abrem como livro em volta da lombada. Por fora (motor próprio): só as metades da PONTA se abrem
    // (a de cima para um lado, a de baixo para o outro), com a abertura escolhida pelo ajuste; o corpo fica fechado.
    var phiF=dentro?0:(par.fora||0)*Math.sin(Math.PI*u);
    out.forEach(function(q,i){var f=i<nfx?m.fixas[i]:m.moveis[i-nfx],sg=f.c>meio?1:-1;
        if(dentro){if(i<nfx&&!lom.abre[i]&&!par.corpo)return;if(Math.abs(phi)<1e-9)return;q.pts=q.pts.map(function(P){return gira(P,sg*phi);});}
        else{if(i<nfx||Math.abs(phiF)<1e-9)return;q.pts=q.pts.map(function(P){return gira(P,sg*phiF);});}});
    return out;}
// lombada da aba: aresta comum (no papel aberto) entre uma parte de cima e uma de baixo da ponta que dobra; e quais partes paradas
// abrem junto (as do mesmo lado da lombada, encostadas nela)
function lombada(m,meio){var pc=m.moveis,mel=null;
    var E=emendas(pc);E.forEach(function(e){if((pc[e.f].c>meio)===(pc[e.g].c>meio))return;var L=Math.hypot(e.q[0]-e.p[0],e.q[1]-e.p[1]);if(!mel||L>mel.L)mel={p:e.p,q:e.q,L:L};});
    if(!mel){ // ponta de bordas soltas (sem lombada nela): a lombada é a dobra que liga as metades de cima e de baixo no resto do modelo
        var todas=m.fixas.concat(pc),E2=emendas(todas);E2.forEach(function(e){if((todas[e.f].c>meio)===(todas[e.g].c>meio))return;if(orientada(todas[e.f])===orientada(todas[e.g]))return;
            var L=Math.hypot(e.q[0]-e.p[0],e.q[1]-e.p[1]);if(!mel||L>mel.L)mel={p:e.p,q:e.q,L:L};});}
    if(!mel||mel.L<1e-6)return null;var es=[(mel.q[0]-mel.p[0])/mel.L,(mel.q[1]-mel.p[1])/mel.L],ld=m.linha.d,Ld=Math.hypot(ld[0],ld[1]),r=[ld[0]/Ld,ld[1]/Ld];
    var cr=es[0]*r[1]-es[1]*r[0],V;
    if(Math.abs(cr)<1e-6){var tt=(m.linha.a[0]-mel.p[0])*es[0]+(m.linha.a[1]-mel.p[1])*es[1];V=[mel.p[0]+es[0]*tt,mel.p[1]+es[1]*tt];} // linha paralela à lombada
    else{var t=((m.linha.a[0]-mel.p[0])*r[1]-(m.linha.a[1]-mel.p[1])*r[0])/cr;V=[mel.p[0]+es[0]*t,mel.p[1]+es[1]*t];}
    var cx=0,cy=0,k=0;pc.forEach(function(f){var c=centro(f.p);cx+=c[0];cy+=c[1];k++;});cx/=k;cy/=k;
    if((cx-V[0])*es[0]+(cy-V[1])*es[1]<0)es=[-es[0],-es[1]]; // es aponta para a ponta
    var n=[-es[1],es[0]],lad=function(P){return (P[0]-V[0])*n[0]+(P[1]-V[1])*n[1];};
    var ladoAba=0;pc.forEach(function(f){ladoAba+=lad(centro(f.p));});if(ladoAba<0)n=[-n[0],-n[1]];
    if(r[0]*n[0]+r[1]*n[1]<0)r=[-r[0],-r[1]];var alfa=Math.acos(Math.max(-1,Math.min(1,r[0]*es[0]+r[1]*es[1])));
    var abre=m.fixas.map(function(f){var c=centro(f.p);if(lad(c)<=1e-9)return false;return f.p.some(function(v){return Math.abs(lad(v))<1e-7;});});
    return {V:V,es:es,n:n,alfa:alfa,abre:abre,phiMax:Math.min(Math.PI/2,Math.atan2(Math.sin(.15),Math.max(.05,Math.cos(alfa))*(1-Math.cos(.15))))};}
// DOBRA PÉTALA {petala:true, ponta:B, topo:T, esq:L, dir:R, acima:c} (aba em losango B-L-T-R, B é a ponta solta de baixo; só as
// camadas acima de "acima" entram; sem "acima", entra só a camada de cima). Resultado plano = dobrar as bordas B-L e B-R até a linha
// do meio B-T (dobras de pipa) e levantar o triângulo de baixo pela linha E-F que passa pelo alto das pipas: as abas da pipa ficam
// por baixo do triângulo levantado. Na base preliminar a ponta B sobe além do topo T: é a base pássaro (feita dos dois lados).
// E e F: onde a bissetriz do ângulo em B (entre a borda e a linha do meio) corta as bordas de cima T-L e T-R.
function petalaGeo(s){var B=s.ponta,T=s.topo,L=s.esq,R=s.dir;
    function bis(X){var a=[X[0]-B[0],X[1]-B[1]],b=[T[0]-B[0],T[1]-B[1]],la=Math.hypot(a[0],a[1]),lb=Math.hypot(b[0],b[1]),d=[a[0]/la+b[0]/lb,a[1]/la+b[1]/lb];
        // corte da reta B + t·d com o segmento T-X
        var e=[X[0]-T[0],X[1]-T[1]],den=d[0]*e[1]-d[1]*e[0],w=[T[0]-B[0],T[1]-B[1]],t=(w[0]*e[1]-w[1]*e[0])/den;return [B[0]+d[0]*t,B[1]+d[1]*t];}
    return {B:B,T:T,L:L,R:R,E:bis(L),F:bis(R)};}
// faces cujo pedaço de papel (u,v) veio de uma das faces da lista (a camada de cima da aba antes da pétala)
function origemEm(lista){var polis=lista.map(function(f){return f.p.map(function(v){return [v[2],v[3]];});});
    return function(f){var c=[0,0];f.p.forEach(function(v){c[0]+=v[2]/f.p.length;c[1]+=v[3]/f.p.length;});return polis.some(function(P){return dentro(P,c);});};}
function petalaPassos(faces,s){var G=petalaGeo(s),noLosango=function(f){var c=centro(f.p);return dentro([G.B,G.R,G.T,G.L],c)||dentro([G.B,G.L,G.T,G.R],c);},aqui=faces.filter(noLosango);
    var cs=aqui.map(function(f){return f.c;}).filter(function(c,i,l){return l.indexOf(c)===i;}).sort(function(a,b){return b-a;});
    var topo=s.acima!==undefined?s.acima:(cs.length?cs[0]-.5:0),pipa=s.acimaPipa!==undefined?s.acimaPipa:(cs.length>1?cs[1]-.5:topo);
    // as pipas levam a camada de cima e a de baixo dela, presas pelo vinco do canto (sem isso o papel rasga no vinco T-L);
    // o triângulo que sobe leva só o papel que era da camada de cima
    var sel=origemEm(aqui.filter(function(f){return f.c>topo;})),extra={};["xmin","xmax","ymin","ymax"].forEach(function(k){if(s[k]!==undefined)extra[k]=s[k];});
    function f(o){return Object.assign({},extra,o);}
    return [f({p:G.B,q:G.E,mover:G.L,acima:pipa}),f({p:G.B,q:G.F,mover:G.R,acima:pipa}),f({p:G.E,q:G.F,mover:G.B,_sel:sel})];}
function petalaEstados(faces,s,idx){var ps=petalaPassos(faces,s),e=[faces],vin=[],G=petalaGeo(s);
    var topoV=null;faces.forEach(function(f){var c=centro(f.p);if((dentro([G.B,G.R,G.T,G.L],c)||dentro([G.B,G.L,G.T,G.R],c))&&(topoV===null||f.c>topoV.c))topoV=f;});
    ps.forEach(function(q,i){var m=dobrar(e[e.length-1],q);vin=vin.concat(m.vincos);var r=aplicar(m,q,idx);
        if(i===2&&topoV){ // no triângulo levantado as metades da pipa (viradas duas vezes: mostram o lado de antes) ficam POR CIMA do
            // triângulo do meio (virado uma vez): é a linha do meio da base pássaro, onde as duas bordas se encontram
            var nf=m.fixas.length,n=r.length-nf;for(var k=nf;k<r.length;k++)if(r[k].virada===topoV.virada)r[k].c+=n+1;}
        e.push(r);});
    return {passos:ps,estados:e,fim:e[e.length-1],vincos:vin};}
// animação: pipa esquerda, pipa direita e o triângulo sobe pela linha E-F (como se faz na mão)
function quadroPetala(faces,s,idx,u,gap){var P=petalaEstados(faces,s,idx);
    // dois motores da pétala concorrem (o de antes primeiro): em sequência (pipa, pipa, sobe) ou o movimento de verdade, tudo junto
    // (os lados entram enquanto a ponta sobe: no papel os vincos da pipa são só marcados, não ficam dobrados antes)
    var gera=function(c,uu){return c.junto?petalaJunto(faces,s,idx,uu,gap,P,c.tempo):petalaSeq(P,idx,uu,gap);};
    var par=typeof DOBRA_PETALA!=="undefined"?DOBRA_PETALA:ajustar("petala",faces,s,idx,gap,[{seq:1},{junto:1},{junto:1,tempo:[[0,.5],[.5,1]]},{junto:1,tempo:[[0,.4],[.4,1]]}],gera) /* 30/11: os lados entram primeiro e depois a ponta sobe (0 papel atravessando na base pássaro, antes 7) */;return gera(par,u);} /* DOBRA_PETALA: só para teste (força um motor) */
function petalaSeq(P,idx,u,gap){
    if(u<.25)return quadro(P.estados[0],P.passos[0],idx,u/.25,gap);
    if(u<.5)return quadro(P.estados[1],P.passos[1],idx,(u-.25)/.25,gap);
    return quadro(P.estados[2],P.passos[2],idx,(u-.5)/.5,gap);}
// pétala "tudo junto": cada pedaço do estado final sabe quais das 3 dobras o moveram (comparando onde o meio dele está em cada estado)
// e gira em volta das linhas B-E, B-F e E-F ao mesmo tempo (E e F ficam parados nas pipas, então o eixo E-F não se mexe)
function petalaJunto(faces,s,idx,u,gap,P,tempo){var G=petalaGeo(s),E=P.estados,pol=E.map(function(e){return poligonos(e,gap);}),fim=E[3],us=u*u*(3-2*u),th=Math.PI*us;
    // 30/11: cada dobra pode ter o seu tempo (tempo = [[ini,fim] dos lados, [ini,fim] do triângulo]): ex. os lados entram antes de a ponta passar do meio
    var thK=function(k){if(!tempo)return th;var t=k<2?tempo[0]:tempo[1],x=Math.max(0,Math.min(1,(us-t[0])/(t[1]-t[0])));return Math.PI*x*x*(3-2*x);};
    var eixos=[[G.B,G.E],[G.B,G.F],[G.E,G.F]];
    function rot(Pt,A,B,ang,z0){var d=[B[0]-A[0],B[1]-A[1],0],L=Math.hypot(d[0],d[1]);d=[d[0]/L,d[1]/L,0];var v=[Pt[0]-A[0],Pt[1]-A[1],Pt[2]-z0],c=Math.cos(ang),sn=Math.sin(ang),
        cr=[d[1]*v[2]-d[2]*v[1],d[2]*v[0]-d[0]*v[2],d[0]*v[1]-d[1]*v[0]],dv=d[0]*v[0]+d[1]*v[1]+d[2]*v[2];
        return [A[0]+v[0]*c+cr[0]*sn+d[0]*dv*(1-c),A[1]+v[1]*c+cr[1]*sn+d[1]*dv*(1-c),z0+v[2]*c+cr[2]*sn+d[2]*dv*(1-c)];}
    var AF=alturas(fim);return fim.map(function(f,fi){var cu=0,cv=0;f.p.forEach(function(v){cu+=v[2];cv+=v[3];});cu/=f.p.length;cv/=f.p.length;
        var onde=pol.map(function(q){return acharUV(q,cu,cv);}),mov=[0,1,2].map(function(k){if(!onde[k]||!onde[k+1])return false;var a=afimUV(onde[k],cu,cv),b=afimUV(onde[k+1],cu,cv);return Math.hypot(a[0]-b[0],a[1]-b[1])>1e-6;});
        var f0=onde[0];if(!f0)return {pts:f.p.map(function(v){return [v[0],v[1],AF[fi]*gap,v[2],v[3]];}),virada:f.virada};
        var z0=afimUV(f0,cu,cv)[2];
        return {pts:f.p.map(function(v){var Pt=afimUV(f0,v[2],v[3]);for(var k=0;k<3;k++)if(mov[k]){
                // sentido do giro: o que leva o ponto, depois de 180°, para o lado de lá da linha (vale: por cima)
                var A=eixos[k][0],B=eixos[k][1],sgn=1;var tst=rot(Pt,A,B,Math.PI/2,z0);if(tst[2]<z0)sgn=-1;Pt=rot(Pt,A,B,sgn*thK(k),z0);}
            return [Pt[0],Pt[1],Pt[2],v[2],v[3]];}),virada:us>.5?f.virada:(onde[0]?f.virada!==(mov.filter(Boolean).length%2===1):f.virada)};});}
// DOBRAS COMPOSTAS (Claude, 19/11): vários movimentos num passo só, aplicados um depois do outro; a animação faz um de cada vez.
//  {composta:[passo, passo...]}  qualquer sequência (cada um com seus filtros)
//  {prega:true, a:[P,Q], b:[P,Q], mover}  prega (dobra em sanfona): vale na linha a e montanha na linha b (linhas do estado atual;
//      a linha b e o "mover" são levados junto pela primeira dobra)
//  {zigue:"dentro"|"fora", a, b, mover}  dobra em zigue-zague (crimp): duas dobras invertidas seguidas, a ponta muda de direção duas vezes
//  {afundar:"aberto", p,q ou leva, mover}  afundar aberto: a ponta inteira (todas as camadas) entra para dentro na linha
function expandir(s){if(s.composta)return;var ref=function(P,A){var d=[A[1][0]-A[0][0],A[1][1]-A[0][1]];return refletir(P,A[0],d);};
    if(s.prega){var mv2=ref(s.mover,s.a);s.composta=[{p:s.a[0],q:s.a[1],mover:s.mover,aba:true},{p:ref(s.b[0],s.a),q:ref(s.b[1],s.a),mover:mv2,tipo:"montanha",aba:true}];}
    else if(s.zigue){var mv3=ref(s.mover,s.a),o=s.zigue==="fora"?"fora":"dentro";s.composta=[{invertida:o,p:s.a[0],q:s.a[1],mover:s.mover},{invertida:o==="fora"?"dentro":"fora",p:ref(s.b[0],s.a),q:ref(s.b[1],s.a),mover:mv3}];}
    else if(s.afundar){var sub={invertida:"dentro",mover:s.mover,aba:true};if(s.leva)sub.leva=s.leva;else{sub.p=s.p;sub.q=s.q;}s.composta=[sub];}}
function compostaEstados(faces,s,idx,gap){expandir(s);var e=[faces],vin=[];s.composta.forEach(function(q){vin=vin.concat(vincos(e[e.length-1],q));e.push(passo(e[e.length-1],q,idx,gap));});return {estados:e,fim:e[e.length-1],vincos:vin};}
// --- um passo inteiro
function tipoPasso(s){if(s.prega||s.zigue||s.afundar)expandir(s);return s.composta?"composta":s.esmagar?"esmagar":s.invertida?"invertida":s.petala?"petala":s.virar?"virar":s.grupos?"colapso":typeof s.pose3d==="function"?"pose3d":s.inflar?"inflar":s.linhas?"vinco":(!s.p&&!s.leva)?"nada":s.vinco?"vinco":"dobra";} // "nada": passo salvo sem a parte 3D (funções não vão para o JSON)
// ======================= DOBRA ESMAGADA (Claude, 25/11/2026; o documento de Domingo dizia que faltava) =======================
// {esmagar:true, v:V1, a:A, h:V0, acima:t?}  Aba de duas camadas (ou mais) em triângulo V0-V1-A, presa ao resto pela dobra V0-V1
// (a dobradiça H) e com as camadas unidas pela beirada V1-A (o espinho S). A mão levanta a aba, abre as camadas pelo espinho e
// esmaga: o espinho desce até ficar deitado em cima da dobradiça (de V1 para V0). Resultado plano (conferido pela base preliminar):
//  - metade de baixo das camadas da aba (f2): fica do seu lado; a parte depois da bissetriz entre S e H (vinco novo saindo de V1)
//    dobra por cima da parte de perto da dobradiça;
//  - metade de cima (f1): passa para o outro lado da dobradiça (espelho em H) e dobra do mesmo jeito na bissetriz espelhada.
// Só entram as camadas da aba acima de "acima" (padrão: o meio da pilha) que estão dentro do triângulo. Movimento: a ponta A do
// espinho sobe da posição de antes, passa por cima (em pé) e desce até a dobradiça; cada metade de cada camada é placa dura que
// gira na dobradiça H e no vinco novo (papel sem esticar).
function esmGeo(s){var V1=s.v,A=s.a,V0=s.h,hd=[V0[0]-V1[0],V0[1]-V1[1]],sd=[A[0]-V1[0],A[1]-V1[1]],lh=Math.hypot(hd[0],hd[1]),ls=Math.hypot(sd[0],sd[1]);
    var uh=[hd[0]/lh,hd[1]/lh],us=[sd[0]/ls,sd[1]/ls],b=[uh[0]+us[0],uh[1]+us[1]],D=[V1[0]+uh[0]*ls,V1[1]+uh[1]*ls];
    var Q=[V1[0]+b[0]*ls/2,V1[1]+b[1]*ls/2],Qr=refletir(Q,V1,hd),Ar=refletir(A,V1,hd),br=[Qr[0]-V1[0],Qr[1]-V1[1]];
    return {V1:V1,A:A,V0:V0,D:D,hd:hd,b:b,br:br,Q:Q,Qr:Qr,Ar:Ar,ls:ls,ladoS:lado(A,V1,b)>0?1:-1,ladoSr:lado(Ar,V1,br)>0?1:-1,tri:[V0,V1,A]};}
// a aba = as "camadas" (padrão 2) de cima dentro do triângulo (acima de "acima", se vier); camadas por baixo dela (ex.: o que outra
// esmagada já deitou ali) ficam paradas
function esmPartes(faces,s){var G=esmGeo(s),N=s.camadas||2,cand=[],aba=[],resto=[];
    faces.forEach(function(f,i){var c=centro(f.p);if(!f.d3&&(s.acima===undefined||f.c>s.acima)&&(dentro(G.tri,c)||dentro([G.V0,G.A,G.V1],c)))cand.push(i);});
    var todas=cand.map(function(i){return faces[i].c;}).filter(function(c,i,l){return l.indexOf(c)===i;}).sort(function(a,b){return b-a;}).slice(0,N);
    faces.forEach(function(f,i){if(cand.indexOf(i)>=0&&todas.indexOf(f.c)>=0)aba.push(i);else resto.push(i);});
    var t=todas.length?Math.min.apply(0,todas)-.5:0;
    var cs=todas.slice().sort(function(a,b){return a-b;}),meio=cs.length?cs[Math.floor(cs.length/2)]:0;
    return {G:G,t:t,aba:aba,resto:resto,f2:aba.filter(function(i){return faces[i].c<meio;}),f1:aba.filter(function(i){return faces[i].c>=meio;}),cs:cs};}
// vincos novos da esmagada (no papel aberto, no formato de dobrar: {a,b,m}): a bissetriz que sai de V1 em cada camada da aba
function esmVincos(faces,s){var P=esmPartes(faces,s),G=P.G,out=[];P.aba.forEach(function(i){var f=faces[i],pr=cortarEm(f.p,G.V1,G.b,0);if(!pr[0]||!pr[1])return;
    var es=pr[0].filter(function(v){return Math.abs(lado(v,G.V1,G.b))<1e-9;});if(es.length>=2)out.push({a:es[0].slice(2,4),b:es[es.length-1].slice(2,4),m:!!f.virada});});return out;}
function aplicarEsmagar(faces,s,idx){var P=esmPartes(faces,s),G=P.G,out=P.resto.map(function(i){var f=faces[i];return {p:f.p.map(function(v){return v.slice();}),c:f.c,virada:f.virada,k:f.k||0};});
    if(!P.f1.length||!P.f2.length){s._semLugar="sem aba de duas camadas no triângulo";return copiar(faces);}
    var fc=faixaC(faces),top=fc[1],c2max=Math.max.apply(0,P.f2.map(function(i){return faces[i].c;})),c1max=Math.max.apply(0,P.f1.map(function(i){return faces[i].c;})),c1min=Math.min.apply(0,P.f1.map(function(i){return faces[i].c;}));
    var ref=function(poli,a,d){return poli.map(function(v){var q=refletir([v[0],v[1]],a,d),r=v.slice();r[0]=q[0];r[1]=q[1];return r;}).reverse();};
    P.f2.forEach(function(i){var f=faces[i],pr=cortarEm(f.p,G.V1,G.b,0),perto=G.ladoS>0?pr[1]:pr[0],longe=G.ladoS>0?pr[0]:pr[1];
        if(perto&&area(perto)>1e-12)out.push({p:perto,c:f.c,virada:f.virada,k:f.k||0});
        if(longe&&area(longe)>1e-12)out.push({p:ref(longe,G.V1,G.b),c:top+1+(c2max-f.c),virada:!f.virada,k:idx});});
    var base1=top+2+(c2max-Math.min.apply(0,P.f2.map(function(i){return faces[i].c;})));
    P.f1.forEach(function(i){var f=faces[i],r=ref(f.p,G.V1,G.hd),pr=cortarEm(r,G.V1,G.br,0),perto=G.ladoSr>0?pr[1]:pr[0],longe=G.ladoSr>0?pr[0]:pr[1];
        if(perto&&area(perto)>1e-12)out.push({p:perto,c:base1+(c1max-f.c),virada:!f.virada,k:idx});
        if(longe&&area(longe)>1e-12)out.push({p:ref(longe,G.V1,G.br),c:base1+(c1max-c1min)+1+(f.c-c1min),virada:f.virada,k:idx});});
    if(!camadasOk(out).ok)s._semLugar="limite";
    return out;}
// movimento: ponta A(t) do espinho na esfera de raio |S| em volta de V1, de A (deitada) até o alto e depois até D (em cima da dobradiça)
function esmPonta(G,u){var V=[G.V1[0],G.V1[1],0],d0=[G.A[0]-G.V1[0],G.A[1]-G.V1[1],0],d1=[G.D[0]-G.V1[0],G.D[1]-G.V1[1],0],z=[0,0,G.ls],w=u*u*(3-2*u);
    var sl=function(a,b,t){var la=Math.hypot(a[0],a[1],a[2]),lb=Math.hypot(b[0],b[1],b[2]),c=(a[0]*b[0]+a[1]*b[1]+a[2]*b[2])/(la*lb),om=Math.acos(Math.max(-1,Math.min(1,c)));if(om<1e-9)return a.slice();
        var k1=Math.sin((1-t)*om)/Math.sin(om),k2=Math.sin(t*om)/Math.sin(om);return [a[0]*k1+b[0]*k2,a[1]*k1+b[1]*k2,a[2]*k1+b[2]*k2];};
    var d=w<.5?sl(d0,z,w*2):sl(z,d1,w*2-1);return [V[0]+d[0],V[1]+d[1],d[2]];}
function esmGira(p,G,al){var hx=G.hd[0],hy=G.hd[1],L=Math.hypot(hx,hy),k=[hx/L,hy/L,0],v=[p[0]-G.V1[0],p[1]-G.V1[1],p[2]||0],c=Math.cos(al),s=Math.sin(al);
    var kx=[k[1]*v[2]-k[2]*v[1],k[2]*v[0]-k[0]*v[2],k[0]*v[1]-k[1]*v[0]],kd=k[0]*v[0]+k[1]*v[1]+k[2]*v[2];
    return [G.V1[0]+v[0]*c+kx[0]*s+k[0]*kd*(1-c),G.V1[1]+v[1]*c+kx[1]*s+k[1]*kd*(1-c),v[2]*c+kx[2]*s+k[2]*kd*(1-c)];}
// ângulos da placa perto da dobradiça para a ponta estar em A3. Girando em volta de H, o ponto Q fica à distância certa de A3 em
// dois ângulos simétricos em volta do ângulo de A3 (gama ± delta): o de baixo é a metade f2 (sobe e volta), o de cima é f1 (passa
// para o outro lado). No começo os dois são 0; no fim, com a ponta deitada na dobradiça, 0 e 180°.
function esmAngulos(G,A3){var L=Math.hypot(G.hd[0],G.hd[1]),k=[G.hd[0]/L,G.hd[1]/L,0],per=function(X){var v=[X[0]-G.V1[0],X[1]-G.V1[1],X[2]||0],d=v[0]*k[0]+v[1]*k[1]+v[2]*k[2];return {p:[v[0]-d*k[0],v[1]-d*k[1],v[2]-d*k[2]],ax:d};};
    var q=per([G.Q[0],G.Q[1],0]),a=per(A3),lq=Math.hypot(q.p[0],q.p[1],q.p[2]),la=Math.hypot(a.p[0],a.p[1],a.p[2]),alvo=Math.hypot(G.A[0]-G.Q[0],G.A[1]-G.Q[1]);
    if(la<1e-9||lq<1e-9)return {f2:0,f1:Math.PI};
    var cr=[q.p[1]*a.p[2]-q.p[2]*a.p[1],q.p[2]*a.p[0]-q.p[0]*a.p[2],q.p[0]*a.p[1]-q.p[1]*a.p[0]],sn=cr[0]*k[0]+cr[1]*k[1]+cr[2]*k[2],cs=q.p[0]*a.p[0]+q.p[1]*a.p[1]+q.p[2]*a.p[2],gama=Math.atan2(sn,cs);
    var ax=a.ax-q.ax,cd=(la*la+lq*lq+ax*ax-alvo*alvo)/(2*la*lq),delta=Math.acos(Math.max(-1,Math.min(1,cd)));
    var r1=gama-delta,r2=gama+delta,nm=function(x){while(x>Math.PI)x-=2*Math.PI;while(x<-Math.PI)x+=2*Math.PI;return x;};r1=nm(r1);r2=nm(r2);
    return Math.abs(r1)<=Math.abs(r2)?{f2:r1,f1:r2}:{f2:r2,f1:r1};} // f2 = a raiz mais perto de 0 (fica do seu lado), f1 = a outra
function quadroEsmagar(faces,s,idx,u,gap){var P=esmPartes(faces,s),G=P.G;if(!P.f1.length||!P.f2.length)return poligonos(faces,gap);
    var h=alturas(faces),out=[],A3=esmPonta(G,u),ang=esmAngulos(G,A3),zH=0;P.aba.forEach(function(i){zH+=h[i]*gap/P.aba.length;});
    P.resto.forEach(function(i){var f=faces[i],z=f.d3?null:h[i]*gap;out.push({pts:f.p.map(function(v){return [v[0],v[1],f.d3?v[4]:z,v[2],v[3]];}),virada:f.virada,sub:f.sub});});
    // placa perto (gira na dobradiça) e placa longe (presa à de perto pelo vinco V1-Q e à ponta A3): transformação rígida por 3 pontos
    function rigida(de,para){var a=de[0],b=de[1],c=de[2],e1=[b[0]-a[0],b[1]-a[1]],e2=[c[0]-a[0],c[1]-a[1]],det=e1[0]*e2[1]-e1[1]*e2[0],
        f1=[para[1][0]-para[0][0],para[1][1]-para[0][1],para[1][2]-para[0][2]],f2=[para[2][0]-para[0][0],para[2][1]-para[0][1],para[2][2]-para[0][2]],
        n=[f1[1]*f2[2]-f1[2]*f2[1],f1[2]*f2[0]-f1[0]*f2[2],f1[0]*f2[1]-f1[1]*f2[0]],ln=Math.hypot(n[0],n[1],n[2])||1;n=[n[0]/ln,n[1]/ln,n[2]/ln];
        return function(x,y,off){var s1=((x-a[0])*e2[1]-(y-a[1])*e2[0])/det,s2=(e1[0]*(y-a[1])-e1[1]*(x-a[0]))/det;
            return [para[0][0]+f1[0]*s1+f2[0]*s2+n[0]*off,para[0][1]+f1[1]*s1+f2[1]*s2+n[1]*off,para[0][2]+f1[2]*s1+f2[2]*s2+n[2]*off+zH];};}
    [["f2",P.f2,ang.f2],["f1",P.f1,ang.f1]].forEach(function(L){var al=L[2],V=[G.V1[0],G.V1[1],0],Qa=esmGira([G.Q[0],G.Q[1],0],G,al),V0a=esmGira([G.V0[0],G.V0[1],0],G,al);
        var Tperto=rigida([G.V1,G.V0,G.Q],[V,V0a,Qa]),Tlonge=rigida([G.V1,G.Q,G.A],[V,Qa,A3]),cs=L[1].map(function(i){return faces[i].c;}),cm=(Math.min.apply(0,cs)+Math.max.apply(0,cs))/2;
        L[1].forEach(function(i){var f=faces[i],pr=cortarEm(f.p,G.V1,G.b,0),off=(f.c-cm)*gap;
            [[G.ladoS>0?pr[1]:pr[0],Tperto],[G.ladoS>0?pr[0]:pr[1],Tlonge]].forEach(function(q){if(!q[0]||area(q[0])<1e-12)return;
                out.push({pts:q[0].map(function(v){var r=q[1](v[0],v[1],off);return [r[0],r[1],r[2],v[2],v[3]];}),virada:f.virada});});});});
    return out;}
function passo(faces,s,idx,gap){var t=tipoPasso(s);gap=gap||.004;
    if(t==="esmagar")return aplicarEsmagar(faces,s,idx);
    if(t==="virar")return virar(faces,idx);
    if(t==="invertida")return aplicarInvertida(dobrar(faces,s),s,idx);
    if(t==="composta")return compostaEstados(faces,s,idx,gap).fim;
    if(t==="petala"){var PF=petalaEstados(faces,s,idx).fim;if(!camadasOk(PF).ok){var fx=PF.filter(function(f){return f.k!==idx;}),mv=PF.filter(function(f){return f.k===idx;}),pc=acomodar(fx,mv,mv.map(function(f){return f.c;}));
        if(pc){PF=fx.concat(mv.map(function(f,i){return {p:f.p,c:pc[i],virada:f.virada,k:f.k};}));}else s._semLugar=acomodar.motivo||true;}return PF;} // pétala onde não há bordas soltas: o motor diz que não dá // pétala onde não há bordas soltas: o motor diz que não dá
    if(t==="colapso")return remapear(faces,s,idx,false);
    if(t==="pose3d")return posar(faces,s.pose3d(1),gap);
    if(t==="inflar")return inflar(faces,s.inflar,1,gap);
    if(t==="vinco"||t==="nada")return copiar(faces);
    return aplicar(dobrar(faces,s),s,idx);}
function estados(r,gap){var e=[papel(r.w,r.h)];if(r.corParaBaixo)e[0][0].virada=true;r.passos.forEach(function(s,i){e.push(passo(e[e.length-1],s,i+1,gap));});return e;}
// polígonos 3D de um estado parado
// vincos de várias linhas animados (ERRO apontado pelo Douglas, 10/11: na torre os passos de marcar não mexiam o papel).
// O tempo do passo é dividido entre as linhas; em cada uma o papel dobra até quase 180° e volta (dobre e desdobre).
// Linha que atravessa o papel: dobra o lado menor inteiro. Trecho curto (diagonal de uma parede): dobra só o triângulo da casa
// cuja diagonal é esse trecho, como se faz no papel de verdade (vinco local).
function girarEixo(v,a,d,th,sg){var L=Math.hypot(d[0],d[1])||1,u=[d[0]/L,d[1]/L],n=[-u[1],u[0]],rx=v[0]-a[0],ry=v[1]-a[1],t=rx*u[0]+ry*u[1],w=rx*n[0]+ry*n[1];
    return [a[0]+u[0]*t+n[0]*w*Math.cos(th),a[1]+u[1]*t+n[1]*w*Math.cos(th),v[2]+sg*Math.abs(w)*Math.sin(th)];}
function areaP(p){var s=0;for(var i=0;i<p.length;i++){var q=p[(i+1)%p.length];s+=p[i][0]*q[1]-q[0]*p[i][1];}return Math.abs(s/2);}
function vincoLinhas(faces,s,u,gap){var ps=poligonos(faces,gap),n=s.linhas.length;if(u<=0||u>=1||!n)return ps;
    var j=Math.min(n-1,Math.floor(u*n)),t=u*n-j,th=Math.PI*.94*(1-Math.cos(2*Math.PI*Math.min(1,Math.max(0,t))))/2,l=s.linhas[j],a=l[0],d=[l[1][0]-l[0][0],l[1][1]-l[0][1]],sg=s.tipo==="montanha"?-1:1;
    var b=caixa(faces),Ll=Math.hypot(d[0],d[1]),cheia=Math.abs(d[0])<1e-9||Math.abs(d[1])<1e-9||Ll>=Math.max(b.x1-b.x0,b.y1-b.y0)*.98,out=[],z0=0;ps.forEach(function(q){q.pts.forEach(function(v){z0=Math.max(z0,v[2]);});});
    function sobe(p){return p.map(function(v){var r=girarEixo(v,a,d,th,sg);r[2]+=sg*.002;r.push(v[3],v[4]);return r;});}
    if(cheia){var A0=0,B0=0,cs=ps.map(function(q){var c=cortar(q.pts,a,d);if(c[0])A0+=areaP(c[0]);if(c[1])B0+=areaP(c[1]);return c;}),move=A0<=B0?0:1;
        ps.forEach(function(q,i){var c=cs[i];if(c[1-move])out.push({pts:c[1-move],virada:q.virada});if(c[move])out.push({pts:sobe(c[move]),virada:!q.virada});});return out;}
    // trecho: casa com essa diagonal; o triângulo do lado do canto escolhido dobra, o resto fica
    var x0=Math.min(l[0][0],l[1][0]),x1=Math.max(l[0][0],l[1][0]),y0=Math.min(l[0][1],l[1][1]),y1=Math.max(l[0][1],l[1][1]),c3=[[x0,y1],[x1,y1],[x0,y0],[x1,y0]].filter(function(c){return Math.abs(lado(c,a,d))>1e-9;})[0],sgC=lado(c3,a,d)>=0?0:1;
    var meios=[[[x0,0],[0,1],0],[[x1,0],[0,1],1],[[0,y0],[1,0],1],[[0,y1],[1,0],0]];
    ps.forEach(function(q){var c=cortar(q.pts,a,d),lv=c[sgC],fx=c[1-sgC];if(fx&&areaP(fx)>1e-12)out.push({pts:fx,virada:q.virada});
        for(var k=0;k<4&&lv;k++){var m=meios[k],cc=cortar(lv,m[0],m[1]),fora=cc[1-m[2]];if(fora&&areaP(fora)>1e-12)out.push({pts:fora,virada:q.virada});lv=cc[m[2]];}
        if(lv&&areaP(lv)>1e-12)out.push({pts:sobe(lv),virada:!q.virada});});
    return out;}
// Colapso de uma folha aberta em volta de UM vértice (bases bomba d'água e preliminar), refeito 10/11: cada triângulo do papel gira
// rígido, preso aos vizinhos pelos vincos. As direções dos vincos (raios) começam no plano e terminam nas do resultado; no caminho
// os vincos vale vêm para a frente e os montanha vão para trás, e a cada quadro o ângulo de cada setor do papel é restaurado
// (projeção), então nenhum pedaço estica. Os quadros são calculados em sequência e guardados (cada um parte do anterior).
function slerp3(a,b,t){var d=Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2])),th=Math.acos(d);if(th<1e-6)return a.slice();var s0=Math.sin((1-t)*th)/Math.sin(th),s1=Math.sin(t*th)/Math.sin(th);return n3([a[0]*s0+b[0]*s1,a[1]*s0+b[1]*s1,a[2]*s0+b[2]*s1]);}
var cacheV={};if(typeof globalThis!=="undefined")globalThis._cacheV=cacheV;
function colapsoVertice(faces,s,u,gap){var G=s.grupos;if(!G||!G.length||G.some(function(g){return g.lado||g.c===undefined;}))return null;
    var O=G[0].r[0],O2=G[0].para[0];if(G.some(function(g){return Math.hypot(g.r[0][0]-O[0],g.r[0][1]-O[1])>1e-9||Math.hypot(g.para[0][0]-O2[0],g.para[0][1]-O2[1])>1e-9;}))return null;
    var key=JSON.stringify(G.map(function(g){return g.r.concat(g.para);})),C=cacheV[key];
    if(!C){var raios=[];function idR(P){var a=Math.atan2(P[1]-O[1],P[0]-O[0]);for(var i=0;i<raios.length;i++)if(Math.abs(Math.atan2(Math.sin(raios[i].a-a),Math.cos(raios[i].a-a)))<1e-6)return i;raios.push({a:a,L:Math.hypot(P[0]-O[0],P[1]-O[1]),fim:null});return raios.length-1;}
        var setor=G.map(function(g){var i=idR(g.r[1]),j=idR(g.r[2]);raios[i].fim=n3([g.para[1][0]-O2[0],g.para[1][1]-O2[1],0]);raios[j].fim=n3([g.para[2][0]-O2[0],g.para[2][1]-O2[1],0]);return {i:i,j:j,g:g,flip:inverte(g.r,g.para)};});
        var n=raios.length,ini=raios.map(function(r){return [Math.cos(r.a),Math.sin(r.a),0];}),ang=setor.map(function(S){var a=ini[S.i],b=ini[S.j];return Math.acos(Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1])));});
        // vale ou montanha: o setor virado termina por cima (vale) ou por baixo (montanha) do vizinho
        var sinal=raios.map(function(r,k){var ss=setor.filter(function(S){return S.i===k||S.j===k;});if(ss.length<2)return 0;var A=ss[0],B=ss[1],vir=A.flip?A:B,nv=A.flip?B:A;if(A.flip===B.flip)return 0;return vir.g.c>nv.g.c?1:-1;});
        if(s.sinais)sinal=s.sinais.slice(); /* sinais escolhidos pela busca (testar_animacao): o caminho mais suave */
        // simetria esquerda-direita (quando o começo e o fim são simétricos): cada raio tem o seu espelho, e o movimento fica simétrico
        var espelho=raios.map(function(r,k){var am=Math.PI-r.a;for(var j=0;j<raios.length;j++)if(Math.abs(Math.atan2(Math.sin(raios[j].a-am),Math.cos(raios[j].a-am)))<1e-6)return j;return -1;});
        if(espelho.some(function(j,k){var e=raios[k].fim,f=j>=0?raios[j].fim:null;return j<0||!e||!f||Math.abs(e[0]+f[0])>1e-6||Math.abs(e[1]-f[1])>1e-6;}))espelho=null;
        var N=s.Nv||360,Q=[ini.map(function(v){return v.slice();})],cur=ini.map(function(v){return v.slice();});
        for(var f=1;f<=N;f++){var t=f/N,bul=Math.sin(Math.PI*t)*.9;
            var alvo=ini.map(function(v,k){var e=raios[k].fim||v,m=n3([(v[0]+e[0])/2,(v[1]+e[1])/2,sinal[k]*.9]);return t<.5?slerp3(v,m,t*2):slerp3(m,e,t*2-1);});
            for(var it=0;it<200;it++){cur=cur.map(function(v,k){var a=it<20?.1:.01;return n3([v[0]+(alvo[k][0]-v[0])*a,v[1]+(alvo[k][1]-v[1])*a,v[2]+(alvo[k][2]-v[2])*a]);});
                if(espelho)cur=cur.map(function(v,k){var m=cur[espelho[k]];return n3([(v[0]-m[0])/2,(v[1]+m[1])/2,(v[2]+m[2])/2]);});
                for(var rep=0;rep<6;rep++)setor.forEach(function(S,si){var a=cur[S.i],b=cur[S.j],dd=Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2])),th=Math.acos(dd),er=(th-ang[si])/2;if(Math.abs(er)<1e-12)return;
                    var ax=n3([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]);if(!isFinite(ax[0])||Math.hypot(ax[0],ax[1],ax[2])<.5)return;cur[S.i]=rodar(a,ax,er);cur[S.j]=rodar(b,ax,-er);});}
            if(f===N)cur=raios.map(function(r,k){return r.fim||cur[k];});
            Q.push(cur.map(function(v){return v.slice();}));}
        var erro=0;Q.forEach(function(R){setor.forEach(function(S,si){var a=R[S.i],b=R[S.j];erro=Math.max(erro,Math.abs(Math.acos(Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2])))-ang[si]));});});
        C=cacheV[key]={raios:raios,setor:setor,Q:Q,N:N,erro:erro,sinal:sinal};}
    if(C.erro>.02)return null; /* não achou caminho rígido: fica a animação antiga */
    var w=u*u*(3-2*u),x=w*C.N,k0=Math.min(C.N-1,Math.floor(x)),fr=x-k0,R=C.Q[k0].map(function(v,k){var b=C.Q[k0+1][k];return n3([v[0]+(b[0]-v[0])*fr,v[1]+(b[1]-v[1])*fr,v[2]+(b[2]-v[2])*fr]);}),fc=faixaC(faces),out=[];
    var O3=[O[0]+(O2[0]-O[0])*w,O[1]+(O2[1]-O[1])*w,0];
    var FIN=remapear(faces,s,0,false),A0=alturas(faces),A1=alturas(FIN); /* ALTURA LOCAL (23/11): da altura de antes à do estado final */
    C.setor.forEach(function(S){var g=S.g,P3=[O3,[O3[0]+R[S.i][0]*C.raios[S.i].L,O3[1]+R[S.i][1]*C.raios[S.i].L,R[S.i][2]*C.raios[S.i].L],[O3[0]+R[S.j][0]*C.raios[S.j].L,O3[1]+R[S.j][1]*C.raios[S.j].L,R[S.j][2]*C.raios[S.j].L]];
        faces.forEach(function(f,fi){var pp=recortar(f.p,g.poli||g.r,0);if(!pp||area(pp)<1e-10)return;var ko=origemIdx(FIN,{p:pp}),h0=A0[fi],c1=ko<0?g.c+(f.c-fc[0])*.001:A1[ko];
            out.push({pts:pp.map(function(v){var q=aplicarAfim(g.r,P3,[v[0],v[1]]);q[2]+=(h0*(1-w)+c1*w)*gap;q.push(v[2],v[3]);return q;}),virada:S.flip&&w>.5?!f.virada:f.virada});});});
    return out;}
// Colapso do chapéu (abrir e achatar no outro sentido), refeito 10/11 depois da bronca do Douglas ("deformou tudo, o papel não sabe
// para onde cada ponta vai"). Os 4 pedaços (frente-esquerda, frente-direita, trás-esquerda, trás-direita) são triângulos presos na
// ponta de cima e ligados pelos 4 vincos que saem dela: o meio da frente (mf), a borda esquerda (ce), o meio de trás (mb) e a borda
// direita (cd). É um vértice de 4 vincos com ângulos iguais (alfa = 45°) e ele se move RÍGIDO: as direções dos vincos ficam num
// losango esférico de lado alfa, com cos alfa = cos(p/2)·cos(q/2) (p = abertura entre mf e mb, q = entre ce e cd).
// Chapéu: p = 0 (frente e trás juntas), q = 2 alfa. Losango: q = 0 (as pontas da aba juntas embaixo), p = 2 alfa. No caminho a frente
// vem para você e a de trás vai para trás; no fim o modelo gira 90° em pé para o losango ficar de frente (como a mão vira o papel).
function n3(v){var l=Math.hypot(v[0],v[1],v[2])||1;return [v[0]/l,v[1]/l,v[2]/l];}
function rodar(v,k,b){var c=Math.cos(b),s=Math.sin(b),d=v[0]*k[0]+v[1]*k[1]+v[2]*k[2],x=[k[1]*v[2]-k[2]*v[1],k[2]*v[0]-k[0]*v[2],k[0]*v[1]-k[1]*v[0]];return [v[0]*c+x[0]*s+k[0]*d*(1-c),v[1]*c+x[1]*s+k[1]*d*(1-c),v[2]*c+x[2]*s+k[2]*d*(1-c)];}
function colapsoRombo(faces,s,u,gap){var R=s.rombo,ap=R.ap,w=u*u*(3-2*u),fc=faixaC(faces),lim=s.limite!==undefined?s.limite:(fc[0]+fc[1])/2;
    var D=n3([R.mid[0]-ap[0],R.mid[1]-ap[1],0]),ce=n3([R.ce[0]-ap[0],R.ce[1]-ap[1],0]),al=Math.acos(Math.max(-1,Math.min(1,D[0]*ce[0]+D[1]*ce[1]))),Xe=n3([ce[0]-D[0]*Math.cos(al),ce[1]-D[1]*Math.cos(al),0]),Z=[0,0,1];
    var p=2*al*w,q=2*Math.acos(Math.min(1,Math.cos(al)/Math.cos(p/2))),esq=n3([R.esq[0]-ap[0],R.esq[1]-ap[1],0]),DxZ=[D[1]*Z[2]-D[2]*Z[1],D[2]*Z[0]-D[0]*Z[2],D[0]*Z[1]-D[1]*Z[0]],sb=(DxZ[0]*esq[0]+DxZ[1]*esq[1])>=0?1:-1,beta=sb*Math.PI/2*w;
    var comb=function(a,va,b,vb){return rodar(n3([va[0]*a+vb[0]*b,va[1]*a+vb[1]*b,va[2]*a+vb[2]*b]),D,beta);};
    var ray={mf:comb(Math.cos(p/2),D,Math.sin(p/2),Z),mb:comb(Math.cos(p/2),D,-Math.sin(p/2),Z),ce:comb(Math.cos(q/2),D,Math.sin(q/2),Xe),cd:comb(Math.cos(q/2),D,-Math.sin(q/2),Xe)};
    var Lm=Math.hypot(R.mid[0]-ap[0],R.mid[1]-ap[1]),Lc=Math.hypot(R.ce[0]-ap[0],R.ce[1]-ap[1]),A3=[ap[0],ap[1],0],out=[];
    var FIN=remapear(faces,s,0,false),A0=alturas(faces),A1=alturas(FIN); /* ALTURA LOCAL (23/11): da altura de antes à do estado final */
    s.grupos.forEach(function(g,gi){var frenteG=g.lado!=="tras",bordaE=gi%2===0,rm=frenteG?ray.mf:ray.mb,rc=bordaE?ray.ce:ray.cd,flip=inverte(g.r,g.para),topo=(g.lado!=="tras")!==flip;
        var P3=[A3,[A3[0]+rm[0]*Lm,A3[1]+rm[1]*Lm,rm[2]*Lm],[A3[0]+rc[0]*Lc,A3[1]+rc[1]*Lc,rc[2]*Lc]],nrm=n3([0,0,0].map(function(_,k){var a=[P3[1][0]-A3[0],P3[1][1]-A3[1],P3[1][2]],b=[P3[2][0]-A3[0],P3[2][1]-A3[1],P3[2][2]];return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]][k];})),
            r0=[[R.ap[0],R.ap[1]],[R.mid[0],R.mid[1]],bordaE?[R.ce[0],R.ce[1]]:[R.cd[0],R.cd[1]]],n0=base2(r0[0],r0[1],r0[2]).det>0?1:-1;
        faces.forEach(function(f,fi){var frente=f.c>lim;if(frenteG!==frente)return;var pp=recortar(f.p,g.poli||g.r,0);if(!pp||area(pp)<1e-10)return;
            var d=frente?f.c-lim:lim-f.c,ko=origemIdx(FIN,{p:pp}),c1=ko<0?(topo?d:-d):A1[ko],c0=A0[fi];
            out.push({pts:pp.map(function(v){var Q=aplicarAfim(r0,P3,[v[0],v[1]]),o0=c0*gap*n0,o1=c1*gap;return [Q[0]+nrm[0]*o0*(1-w),Q[1]+nrm[1]*o0*(1-w),Q[2]+nrm[2]*o0*(1-w)+o1*w,v[2],v[3]];}),virada:flip&&w>.5?!f.virada:f.virada});});});
    return out;}
// cada ponto leva junto a sua posição no papel aberto (u, v): [x, y, z, u, v] — é o que permite medir se o papel estica (10/11)
// ===================== ALTURA LOCAL DAS CAMADAS (Claude, 23/11/2026 — defeito "pedaço cortado" apontado pelo doug) =====================
// c numera as camadas no MODELO INTEIRO (no barquinho vai de -15 a +15) e continua mandando na LÓGICA (quem está por cima de quem, os
// filtros acima/abaixo/camadas das receitas, camadasOk, acomodar, formas 3D). O que mudou foi só a ALTURA DO DESENHO: antes era
// z = c*gap, então duas partes vizinhas no papel (mesma aresta u,v, ligadas por uma dobra) ficavam muitas camadas afastadas mesmo
// quando ali só havia 2 folhas empilhadas — o mesmo ponto do papel aparecia em dois lugares (até 5 cm no barquinho) e parecia papel
// cortado. Agora a altura conta só as folhas de fato empilhadas naquele lugar:
//   1) folha: partes emendadas planas (mesma orientação e mesmo c) são uma folha só, com uma altura só (não cria degrau no meio do papel);
//   2) ordem: se duas partes se sobrepõem no plano e c_a < c_b, então altura_a + 1 <= altura_b (a ordem das camadas não muda);
//   3) dentro dessa regra, as alturas são escolhidas para a fresta nas dobras ficar a menor possível: primeiro o pior caso entre partes
//      que dividem uma aresta do papel, depois o pior caso entre partes que só dividem uma ponta, depois a soma (acabamento);
//   4) o meio da pilha fica em z = 0 (âncora "meio", igual à conta das formas 3D, que usam c - meio).
// O que NÃO dá para tirar: uma dobra que abraça k folhas tem os dois lados k+1 alturas afastados (é a espessura do papel desenhado).
// alturas(faces) devolve a altura de cada face, em camadas (multiplicar por gap); faces 3D (d3) ficam com o z próprio (v[4]).
// Para comparar com o desenho antigo: DOBRA_ALTURA_LOCAL=false (global) antes de carregar o motor.
var MEIO_COMUM=typeof DOBRA_MEIO_COMUM==="undefined"||!!DOBRA_MEIO_COMUM,ALT_LADO=typeof DOBRA_ALTURA_LADO==="undefined"||!!DOBRA_ALTURA_LADO,ALT_LOCAL=typeof DOBRA_ALTURA_LOCAL==="undefined"||!!DOBRA_ALTURA_LOCAL,ALT_ANCORA=typeof DOBRA_ALTURA_ANCORA==="undefined"?"meio":DOBRA_ALTURA_ANCORA,ALT_ORDEM=typeof DOBRA_ALTURA_ORDEM==="undefined"?"aresta":DOBRA_ALTURA_ORDEM,altMemo={},altMemoN=0;
// ALTURA POR PASSO (Claude, 25/11/2026, conferência da altura local): em 3 passos de 15 receitas a altura local deixou papel atravessando
// papel na ANIMAÇÃO onde a altura antiga não deixava (balão 11 e 19, enfiar no bolso: 0 -> 6 quadros; tigela 9: 0 -> 2). Para não piorar
// o que já estava certo, cada passo animado (dobra, invertida, pétala, composta) mede os dois jeitos em quadros de amostra e só usa a
// altura antiga no MEIO do movimento se ela deixar estritamente menos papel atravessando. O começo e o fim continuam encaixando nos
// estados desenhados com a altura local (encaixar), então não há salto. ALT_FORCA_GLOBAL só vale durante essa conta.
var ALT_FORCA_GLOBAL=false;
function alturas(faces){
    if(!ALT_LOCAL||ALT_FORCA_GLOBAL)return faces.map(function(f){return f.c;});
    // guardado pelo conteúdo do estado (posição, origem no papel e camada de cada face): o mesmo estado dá sempre as mesmas alturas
    var k=[],i,j;for(i=0;i<faces.length;i++){var f=faces[i],P=f.p;k.push(f.d3?"d":"p",Math.round(f.c*1e5));for(j=0;j<P.length;j++)k.push(Math.round(P[j][0]*1e7),Math.round(P[j][1]*1e7),Math.round(P[j][2]*1e6),Math.round(P[j][3]*1e6));}
    k=k.join(",");var r=altMemo[k];if(r)return r;
    if(altMemoN>=200){altMemo={};altMemoN=0;}altMemoN++;return altMemo[k]=calcularAlturas(faces);}
function calcularAlturas(faces){
    var n=faces.length,h=faces.map(function(f){return f.c;}),ids=[],i,j,k;for(i=0;i<n;i++)if(!faces[i].d3)ids.push(i);
    var m=ids.length;if(!m)return h;if(m===1){h[ids[0]]=0;return h;}
    var F=ids.map(function(q){return faces[q];}),pai=F.map(function(f,q){return q;});
    function raiz(a){while(pai[a]!==a){pai[a]=pai[pai[a]];a=pai[a];}return a;}
    // 1) folhas (emendas planas com o mesmo c) e vizinhas por dobra (aresta comum no papel aberto)
    var Em=emendas(F),ori=F.map(orientada),ligA=[],ligV=[];
    Em.forEach(function(e){if(ori[e.f]===ori[e.g]&&Math.abs(F[e.f].c-F[e.g].c)<1e-9){var a=raiz(e.f),b=raiz(e.g);if(a!==b)pai[Math.max(a,b)]=Math.min(a,b);}else ligA.push([e.f,e.g]);});
    // vizinhas só pela ponta (o mesmo ponto do papel aberto)
    var porV={};F.forEach(function(f,fi){f.p.forEach(function(v){var kk=Math.round(v[2]*1e5)+"_"+Math.round(v[3]*1e5),L=porV[kk]=porV[kk]||[];if(L.indexOf(fi)<0)L.push(fi);});});
    Object.keys(porV).forEach(function(kk){var L=porV[kk];for(var a=0;a<L.length;a++)for(var b=a+1;b<L.length;b++)ligV.push([L[a],L[b]]);});
    var no=[],nNo=0,idNo={};for(i=0;i<m;i++){var r=raiz(i);if(idNo[r]===undefined)idNo[r]=nNo++;no.push(idNo[r]);}
    var cNo=[];for(i=0;i<m;i++)cNo[no[i]]=F[i].c;
    // 2) quem fica em cima de quem: partes que se sobrepõem no plano e têm c diferente (a de c menor fica embaixo)
    var cx=F.map(function(f){return caixa([f]);}),sob=[],visto={};
    for(i=0;i<m;i++)for(j=i+1;j<m;j++){var a=cx[i],b=cx[j];if(a.x1<b.x0+1e-9||b.x1<a.x0+1e-9||a.y1<b.y0+1e-9||b.y1<a.y0+1e-9)continue;
        var dc=F[i].c-F[j].c;if(Math.abs(dc)<1e-9||no[i]===no[j])continue;var lo=dc<0?no[i]:no[j],hi=dc<0?no[j]:no[i],kk=lo*nNo+hi;if(visto[kk])continue;
        var ip=recortar(F[i].p,F[j].p,0);if(ip&&area(ip)>1e-9){visto[kk]=1;sob.push([lo,hi]);}}
    // 2b) vizinhas de lado (encostam numa beirada no plano, sem se sobrepor): a de c menor não pode ficar MAIS ALTA que a outra (pode
    // ficar na mesma altura). Mantém, entre pilhas encostadas, o encaixe limpo que a numeração única dava: uma aba que desce ao lado
    // de outra pilha não passa rente por dentro da altura dela.
    var toc=[];if(ALT_LADO){var vt={};emendas(F.map(function(f){return {p:f.p.map(function(v){return [v[0],v[1],v[0],v[1]];})};})).forEach(function(e){var dc=F[e.f].c-F[e.g].c;if(Math.abs(dc)<1e-9||no[e.f]===no[e.g])return;
        var lo=dc<0?no[e.f]:no[e.g],hi=dc<0?no[e.g]:no[e.f],kk=lo*nNo+hi;if(visto[kk]||vt[kk])return;vt[kk]=1;toc.push([lo,hi]);});}
    sob.sort(function(p,q){return cNo[p[0]]-cNo[q[0]]||cNo[p[1]]-cNo[q[1]];}); // de baixo para cima: uma passada já empilha tudo
    // frestas a encolher: pares de folhas vizinhas no papel; tipo 0 = dividem uma aresta, 1 = só uma ponta
    var cortes=[],vl={};[ligA,ligV].forEach(function(lista,tp){lista.forEach(function(p){var a=no[p[0]],b=no[p[1]];if(a===b)return;if(a>b){var t=a;a=b;b=t;}var kk=a*nNo+b;if(vl[kk])return;vl[kk]=1;cortes.push([a,b,tp]);});});
    // menor solução (tudo o mais baixo possível) com limite de fresta por tipo de par; null = não cabe
    function resolve(lim){var x=[],q,mud=true,it=0;for(q=0;q<nNo;q++)x.push(0);
        while(mud){mud=false;if(++it>nNo+3)return null;
            for(q=0;q<sob.length;q++){var e=sob[q];if(x[e[1]]<x[e[0]]+1){x[e[1]]=x[e[0]]+1;mud=true;}}
            for(q=0;q<toc.length;q++){var e2=toc[q];if(x[e2[1]]<x[e2[0]]){x[e2[1]]=x[e2[0]];mud=true;}}
            if(lim){for(q=0;q<cortes.length;q++){var p=cortes[q],D=lim[p[2]];if(D===null)continue;var d=x[p[0]]-x[p[1]];if(d>D){x[p[1]]=x[p[0]]-D;mud=true;}else if(-d>D){x[p[0]]=x[p[1]]-D;mud=true;}}
                if(mud)for(q=0;q<nNo;q++)if(x[q]>nNo+1)return null;}}
        return x;}
    function pior(x,tp){var d=0;cortes.forEach(function(p){if(p[2]===tp)d=Math.max(d,Math.abs(x[p[0]]-x[p[1]]));});return d;}
    var x=resolve(null),lim=[null,null],ordem=ALT_ORDEM==="ponta"?[1,0]:[0,1];
    if(cortes.length&&ALT_ORDEM!=="nenhuma")ordem.forEach(function(tp){var hi2=pior(x,tp),lo2=0;if(!cortes.some(function(p){return p[2]===tp;}))return;
        while(lo2<hi2){var mid=Math.floor((lo2+hi2)/2);lim[tp]=mid;var y=resolve(lim);if(y){x=y;hi2=Math.min(mid,pior(y,tp));}else lo2=mid+1;}
        lim[tp]=hi2;var z=resolve(lim);if(z)x=z;else lim[tp]=null;});
    // 3) acabamento: cada folha vai para a altura do meio das vizinhas de dobra, sem sair da ordem nem passar dos limites achados acima
    if(cortes.length&&ALT_ORDEM!=="nenhuma"){var viz=[],abx=[],acm=[];for(k=0;k<nNo;k++){viz.push([]);abx.push([]);acm.push([]);}
        cortes.forEach(function(p){viz[p[0]].push([p[1],p[2]]);viz[p[1]].push([p[0],p[2]]);});sob.forEach(function(e){acm[e[0]].push(e[1]);abx[e[1]].push(e[0]);});
        var acmL=[],abxL=[];for(k=0;k<nNo;k++){acmL.push([]);abxL.push([]);}toc.forEach(function(e){acmL[e[0]].push(e[1]);abxL[e[1]].push(e[0]);});
        // pilhas: folhas ligadas por sobreposição (uma ilha de papel empilhado). Duas pilhas lado a lado (ex.: as metades do losango do
        // barco, que só se tocam na linha do meio) podem subir ou descer INTEIRAS sem mudar a ordem de ninguém: alinham-se pelas dobras.
        var pil=[];for(k=0;k<nNo;k++)pil.push(k);var rp=function(a){while(pil[a]!==a){pil[a]=pil[pil[a]];a=pil[a];}return a;};
        sob.concat(toc).forEach(function(e){var a=rp(e[0]),b=rp(e[1]);if(a!==b)pil[Math.max(a,b)]=Math.min(a,b);});for(k=0;k<nNo;k++)pil[k]=rp(k);
        var grupos={};for(k=0;k<nNo;k++)(grupos[pil[k]]=grupos[pil[k]]||[]).push(k);var listaP=Object.keys(grupos).map(function(g){return grupos[g];}).filter(function(g){return g.length>1&&g.length<nNo;});
        for(var volta=0;volta<30;volta++){var mexeu=false;
            for(k=0;k<nNo;k++){var V=viz[k];if(!V.length)continue;var L=-1e9,U=1e9,t,vals=[];
                for(t=0;t<abx[k].length;t++)L=Math.max(L,x[abx[k][t]]+1);for(t=0;t<acm[k].length;t++)U=Math.min(U,x[acm[k][t]]-1);
                for(t=0;t<abxL[k].length;t++)L=Math.max(L,x[abxL[k][t]]);for(t=0;t<acmL[k].length;t++)U=Math.min(U,x[acmL[k][t]]);
                for(t=0;t<V.length;t++){var hv=x[V[t][0]],Dv=lim[V[t][1]];vals.push(hv);if(Dv!==null){L=Math.max(L,hv-Dv);U=Math.min(U,hv+Dv);}}
                vals.sort(function(p,q){return p-q;});var m0=vals[Math.floor((vals.length-1)/2)],m1=vals[Math.floor(vals.length/2)],alvo=x[k]<m0?m0:x[k]>m1?m1:x[k];
                alvo=Math.max(L,Math.min(U,alvo));if(Math.abs(alvo-x[k])>1e-9){x[k]=alvo;mexeu=true;}}
            listaP.forEach(function(G){var ds=[],Lo=-1e9,Hi=1e9,id=pil[G[0]];
                G.forEach(function(a){viz[a].forEach(function(w){if(pil[w[0]]===id)return;var d=x[w[0]]-x[a],Dv=lim[w[1]];ds.push(d);if(Dv!==null){Lo=Math.max(Lo,d-Dv);Hi=Math.min(Hi,d+Dv);}});});
                if(!ds.length)return;ds.sort(function(p,q){return p-q;});var m0=ds[Math.floor((ds.length-1)/2)],m1=ds[Math.floor(ds.length/2)],t=0<m0?m0:0>m1?m1:0;t=Math.max(Lo,Math.min(Hi,t));
                if(Math.abs(t)>1e-9){G.forEach(function(a){x[a]+=t;});mexeu=true;}});
            if(!mexeu)break;}}
    var mn=1e9,mx=-1e9;for(k=0;k<nNo;k++){mn=Math.min(mn,x[k]);mx=Math.max(mx,x[k]);}
    var base=ALT_ANCORA==="base"?mn:(mn+mx)/2;
    for(i=0;i<m;i++)h[ids[i]]=x[no[i]]-base;return h;}
// face de "faces" de onde saiu o pedaço q (o meio do pedaço, no papel aberto, cai dentro dela); -1 = não achou
function origemIdx(faces,q){var i=faces.indexOf(q);if(i>=0)return i;var P=q.p,cu=0,cv=0,j;for(j=0;j<P.length;j++){cu+=P[j][2];cv+=P[j][3];}cu/=P.length;cv/=P.length;
    for(i=0;i<faces.length;i++){var G=faces[i].p,s=0,ok=true;if(G.length<3)continue;
        for(j=0;j<G.length;j++){var a=G[j],b=G[(j+1)%G.length],l=(cu-a[2])*(b[3]-a[3])-(cv-a[3])*(b[2]-a[2]);if(Math.abs(l)<1e-12)continue;if(!s)s=l>0?1:-1;else if((l>0?1:-1)!==s){ok=false;break;}}
        if(ok&&s)return i;}
    return -1;}
// altura (em camadas) de cada pedaço, tirada da face de origem dele no estado "faces" (pedaços de uma dobra: fixas e móveis)
function alturasDe(faces,pecas){var h=alturas(faces);return pecas.map(function(q){var i=origemIdx(faces,q);return i<0?q.c:h[i];});}
// hs (opcional): alturas já calculadas, uma por face (usado na animação, em que as alturas vão das de antes às de depois)
function poligonos(faces,gap,hs){var h=hs||alturas(faces);return faces.map(function(f,i){var z=h[i]*gap;return {pts:f.p.map(function(v){return [v[0],v[1],f.d3?v[4]:z,v[2],v[3]];}),virada:f.virada,sub:f.sub};});}
// quadro da animação do passo s (u de 0 a 1) a partir das faces de antes
// ENCAIXE NO FIM (Claude, 19/11, ataque de movimento): o último quadro de qualquer dobra plana tem de ser exatamente o estado seguinte
// (o motor pode ter rearrumado as camadas depois do movimento: pétala, composta, acomodar). Nos últimos 25% do movimento cada ponto do
// papel desliza (pelo u,v) da posição do movimento para a posição final. Vale para todos os tipos planos, inclusive os que vierem.
function quadro(faces,s,idx,u,gap){var t=tipoPasso(s);gap=gap||.004;
    if(!(t==="dobra"||t==="invertida"||t==="petala"||t==="composta"||t==="esmagar"))return quadroCru(faces,s,idx,u,gap);
    var g=ALT_FORCA_GLOBAL?true:alturaDoPasso(faces,s,idx,gap);return quadroModo(faces,s,idx,u,gap,g);}
// quadro do passo com a altura escolhida no meio do movimento (g = true: altura antiga, por c); os estados de antes e de depois (ini/fim)
// são sempre os desenhados (altura local), para o começo e o fim baterem com o que a tela mostra parada
function quadroModo(faces,s,idx,u,gap,g){var antes=ALT_FORCA_GLOBAL;ALT_FORCA_GLOBAL=g;
    try{var cru=quadroCru(faces,s,idx,u,gap);if(u>.25&&u<.75)return cru;
        var C=s._encaixe;if(!C||C.faces!==faces||C.gap!==gap||C.idx!==idx||C.g!==g){var fimR=quadroCru(faces,s,idx,1,gap),iniR=quadroCru(faces,s,idx,0,gap),fs=passo(faces,s,idx,gap);
            ALT_FORCA_GLOBAL=antes;C={faces:faces,gap:gap,idx:idx,g:g,fimR:fimR,fim:poligonos(fs,gap),iniR:iniR,ini:poligonos(faces,gap),memo:{}};ALT_FORCA_GLOBAL=g;
            try{Object.defineProperty(s,"_encaixe",{enumerable:false,value:C,writable:true,configurable:true});}catch(e){s._encaixe=C;}}
        return encaixar(cru,u,C.fimR,C.fim,C.iniR,C.ini);}
    finally{ALT_FORCA_GLOBAL=antes;}}
function alturaDoPasso(faces,s,idx,gap){if(!ALT_LOCAL)return false;var A=s._altura;
    if(A&&A.faces===faces&&A.gap===gap&&A.idx===idx&&A.papel===PAPEL_ATUAL)return A.g;
    var soma=function(g){var n=0;for(var q=0;q<AJUSTE_QUADROS.length;q++){var k=contarAtravessa(quadroModo(faces,s,idx,AJUSTE_QUADROS[q],gap,g));if(k<0)return -1;n+=k;}return n;};
    var nl=soma(false),ng=nl>0?soma(true):nl,g=nl>0&&ng>=0&&ng<nl;
    A={faces:faces,gap:gap,idx:idx,papel:PAPEL_ATUAL,g:g,local:nl,global:ng};try{Object.defineProperty(s,"_altura",{enumerable:false,value:A,writable:true,configurable:true});}catch(e){s._altura=A;}
    return g;}
// encaixe no começo e no fim (ver quadro): fimR/iniR = o próprio movimento em u=1 e u=0; fim/ini = os estados de depois e de antes
function encaixar(cru,u,fimR,fim,iniR,ini){if(u>.25&&u<.75)return cru;
    var noFim=u>=.75,w=noFim?(u-.75)/.25:1-u/.25;w=w*w*(3-2*w);var RA=noFim?fimR:iniR,RB2=noFim?fim:ini;
    // cada pedaço usa a face (do fim cru e do estado final) que contém o MEIO dele: nas beiradas de dobra o mesmo ponto do papel está
    // em duas camadas, e escolher a face pelo vértice misturava as alturas
    cru.forEach(function(q){if(!q.pts||!q.pts.length||q.pts[0].length<5)return;var cu=0,cv=0;q.pts.forEach(function(v){cu+=v[3];cv+=v[4];});cu/=q.pts.length;cv/=q.pts.length;
        var fa=acharUV(RA,cu,cv),fb=acharUV(RB2,cu,cv);if(!fa||!fb)return;
        q.pts=q.pts.map(function(v){var a=afimUV(fa,v[3],v[4]),b=afimUV(fb,v[3],v[4]),r=v.slice();r[0]+=(b[0]-a[0])*w;r[1]+=(b[1]-a[1])*w;r[2]+=(b[2]-a[2])*w;return r;});});
    return cru;}
// posição 3D do ponto (u,v) do papel aberto numa lista de polígonos do desenho (interpolação no triângulo que contém o ponto)
function posUV(ps,uu,vv){var best=null,bd=1e9;for(var i=0;i<ps.length;i++){var P=ps[i].pts;if(!P||P.length<3||P[0].length<5)continue;for(var j=1;j+1<P.length;j++){var A=P[0],B=P[j],D=P[j+1];
        var det=(B[4]-D[4])*(A[3]-D[3])+(D[3]-B[3])*(A[4]-D[4]);if(Math.abs(det)<1e-14)continue;var l1=((B[4]-D[4])*(uu-D[3])+(D[3]-B[3])*(vv-D[4]))/det,l2=((D[4]-A[4])*(uu-D[3])+(A[3]-D[3])*(vv-D[4]))/det,l3=1-l1-l2,m=Math.min(l1,l2,l3);
        if(m>-1e-7)return [l1*A[0]+l2*B[0]+l3*D[0],l1*A[1]+l2*B[1]+l3*D[1],l1*A[2]+l2*B[2]+l3*D[2]];if(-m<bd){bd=-m;best=[l1*A[0]+l2*B[0]+l3*D[0],l1*A[1]+l2*B[1]+l3*D[1],l1*A[2]+l2*B[2]+l3*D[2]];}}}
    return bd<1e-3?best:null;}
function acharUV(ps,uu,vv){for(var i=0;i<ps.length;i++){var P=ps[i].pts;if(!P||P.length<3||P[0].length<5)continue;var s=0,ok=true;
        for(var j=0;j<P.length;j++){var a=P[j],b=P[(j+1)%P.length],l=(uu-a[3])*(b[4]-a[4])-(vv-a[4])*(b[3]-a[3]);if(Math.abs(l)<1e-12)continue;if(!s)s=l>0?1:-1;else if((l>0?1:-1)!==s){ok=false;break;}}
        if(ok)return P;}return null;}
function afimUV(P,uu,vv){var A=P[0],B=P[1],D=P[2];for(var j=2;j<P.length;j++){D=P[j];var det0=(B[3]-A[3])*(D[4]-A[4])-(B[4]-A[4])*(D[3]-A[3]);if(Math.abs(det0)>1e-12)break;}
    var det=(B[4]-D[4])*(A[3]-D[3])+(D[3]-B[3])*(A[4]-D[4]),l1=((B[4]-D[4])*(uu-D[3])+(D[3]-B[3])*(vv-D[4]))/det,l2=((D[4]-A[4])*(uu-D[3])+(A[3]-D[3])*(vv-D[4]))/det,l3=1-l1-l2;
    return [l1*A[0]+l2*B[0]+l3*D[0],l1*A[1]+l2*B[1]+l3*D[1],l1*A[2]+l2*B[2]+l3*D[2]];}
function quadroCru(faces,s,idx,u,gap,base){var t=tipoPasso(s),out=[];gap=gap||.004;
    if(t==="dobra"&&!base){var qb=quadroBolso(faces,s,idx,u,gap);if(qb)return qb;}
    if(t==="invertida")return quadroInvertida(faces,s,idx,u,gap);
    if(t==="esmagar")return quadroEsmagar(faces,s,idx,u,gap);
    if(t==="composta"){var CE=compostaEstados(faces,s,idx,gap),nS=s.composta.length,ku=Math.min(nS-1,Math.floor(u*nS)),uu=u*nS-ku;return quadro(CE.estados[ku],s.composta[ku],idx,uu,gap);}
    if(t==="petala")return quadroPetala(faces,s,idx,u,gap);
    if(t==="virar"){var b=caixa(faces),th=Math.PI*u,lift=(b.x1-b.x0)*.35*Math.sin(th);
        var VA=alturas(faces),VB=alturas(virar(faces,idx)),vw=u*u*(3-2*u); /* ALTURA LOCAL (23/11): a altura de cada parte vai da de antes à de depois de virar (o fim bate com o estado seguinte) */
        return faces.map(function(f,i){var zl=(VA[i]*(1-vw)-VB[i]*vw)*gap;return {pts:f.p.map(function(v){var x=v[0]-b.cx,z=f.d3?v[4]:zl;return [b.cx+x*Math.cos(th)-z*Math.sin(th),v[1],x*Math.sin(th)+z*Math.cos(th)+lift,v[2],v[3]];}),virada:f.virada};});}
    if(t==="colapso"&&s.rombo)return colapsoRombo(faces,s,u,gap);
    if(t==="colapso"){var cv=colapsoVertice(faces,s,u,gap);if(cv)return cv;}
    if(t==="colapso"){var nf=remapear(faces,s,idx,true),fc=faixaC(nf),sp=Math.sin(Math.PI*u),meio=(fc[0]+fc[1])/2;
        // ERRO achado pelo Douglas (10/11, barquinho passo 11): cada ponto ia em linha reta do lugar antigo ao novo, então o papel
        // encolhia e torcia no meio do caminho ("como vidro"). Agora cada pedaço anda RÍGIDO: rotação 3D (quatérnio, interpolada)
        // + translação do centro, e as camadas da frente abrem para cima e as de trás para baixo, como as mãos puxando o papel.
        // (Testei o movimento rígido por pedaço — movRigido, abaixo — e os pedaços saíram voando separados: o colapso real é um mecanismo
        // em que os pedaços giram presos uns nos outros, e isso ainda não está resolvido. Por ora: as camadas da frente sobem e as de
        // trás descem no meio do movimento — a mão abrindo o chapéu —, e o papel se acomoda no lugar novo.)
        var ab=Math.min(1,Math.max(0,(u-.2)/.6)),ab2=ab*ab*(3-2*ab);
        var CA0=alturas(faces),CA1=alturas(nf); /* ALTURA LOCAL (23/11) */
        return nf.map(function(f,fi){var lado=(f.oc+f.c)/2>meio?1:-1;return {pts:f.p.map(function(v,i){var o=f.o[i],z0=(f.oi>=0?CA0[f.oi]:f.oc)*gap,z1=CA1[fi]*gap;return [o[0]+(v[0]-o[0])*ab2,o[1]+(v[1]-o[1])*ab2,z0+(z1-z0)*u+lado*sp*(.035+.003*Math.abs(f.c-meio)),v[2],v[3]];}),virada:f.virada};});}
    if(t==="pose3d")return poligonos(posar(faces,s.pose3d(u),gap),gap);
    if(t==="inflar")return poligonos(inflar(faces,s.inflar,u,gap),gap);
    if(t==="nada")return poligonos(faces,gap);
    if(s.linhas)return vincoLinhas(faces,s,u,gap); /* 10/11: cada linha dobra e desdobra, uma por vez (antes o papel ficava parado) */
    var m=dobrar(faces,s),vale=m.vale,th2,fin=null;
    var us=u*u*(3-2*u);if(t==="vinco"){th2=Math.PI*.92*(1-Math.cos(2*Math.PI*u))/2;}else{th2=us*Math.PI;fin=aplicar(m,s,idx);}
    var sg=vale?1:-1,L=Math.hypot(m.linha.d[0],m.linha.d[1]),dx=m.linha.d[0]/L,dy=m.linha.d[1]/L,nx=dy*m.sinal,ny=-dx*m.sinal,cmax=m.moveis.length;
    // ALTURA LOCAL (23/11): alturas de antes (face de origem de cada pedaço) e de depois (estado final). As partes paradas também mudam
    // de altura quando a aba chega (ex.: aba que vai para baixo levanta o que fica em cima dela): sobem ou descem aos poucos, junto com o giro.
    var nfx0=m.fixas.length,A0=alturas(faces),a0f=alturasDe(faces,m.fixas),a0m=alturasDe(faces,m.moveis),A1=fin&&fin.length===nfx0+m.moveis.length?alturas(fin):null,pfx=A1?Math.min(1,(1-Math.cos(th2))/2*SOBE_K):0;
    out=poligonos(m.fixas,gap,a0f.map(function(h0,i){return A1?h0+(A1[i]-h0)*pfx:h0;}));
    // ERRO ACHADO NAS 100 MIL SIMULAÇÕES (10/11): as camadas que dobram giravam cada uma no seu plano e o afastamento entre elas era
    // somado no z do mundo. Com o pedaço em pé (90°) as camadas ficavam no MESMO plano (piscavam: as listras) e, perto da dobra, a
    // camada de baixo atravessava a de cima. Agora a pilha gira INTEIRA, com espessura, em volta de um eixo na altura certa:
    // dobra: eixo no meio entre a altura de antes e a de depois (girar 180° leva a camada exatamente para a posição final);
    // vinco: eixo acima de todo o papel (vale) ou abaixo (montanha), para a pilha passar por fora do resto.
    var zs=A0.map(function(h0,i){return faces[i].d3?0:h0*gap;}),ztop=Math.max.apply(0,zs.concat([0])),zbot=Math.min.apply(0,zs.concat([0]));
    // RASGO achado no gabarito do barco (12/11): girar em volta de um eixo no meio da altura afastava a beirada da dobra até 1-3% da folha
    // no meio do movimento (o mesmo ponto da folha em dois lugares). Agora, na dobra, o eixo fica na altura da própria camada (a beirada não
    // sai do lugar) e a camada sobe aos poucos até a altura final: a diferença de altura é a envergadura da dobra, sem buraco.
    // A pilha que dobra gira junta em volta de UM eixo, na altura da camada dela que encosta no resto do papel (a de baixo, na dobra
    // vale; a de cima, na montanha): as camadas da pilha continuam separadas pela espessura (não piscam) e a beirada não abre buraco.
    // 19/11 (ataque de movimento): com camadas PARADAS no meio da altura da pilha que dobra, encostadas na linha, o eixo na altura do
    // papel fazia as camadas de cima da pilha varrerem o lado parado (papel atravessando papel em 20% das dobras sorteadas). Nesse caso
    // cada camada gira em volta do seu próprio eixo, no meio entre a altura de antes e a de depois: as camadas dão a volta umas por fora
    // das outras (concêntricas, como papel grosso de verdade) e as paradas ficam dentro da curva. Sem camadas no meio, segue como antes.
    var ESP=(typeof DOBRA_EIXO_NO_PAPEL==="undefined"||DOBRA_EIXO_NO_PAPEL)&&!(fin&&camadaNoMeio(m)),zm=a0m.map(function(h0){return h0*gap;}),HB=vale?Math.min.apply(0,zm):Math.max.apply(0,zm);
    // Abas lado a lado (ex.: as duas metades do losango do barco, separadas pela fenda do meio) pousam em pilhas de alturas diferentes.
    // No meio do giro todas as camadas que dobram passam pela MESMA altura na linha da dobra (como era com a numeração única); sem
    // isso a beirada de uma aba passava rente por dentro da altura da aba vizinha. No começo e no fim a correção é zero.
    var zMeio=0;if(A1&&m.moveis.length){m.moveis.forEach(function(f,i){zMeio+=(a0m[i]+A1[nfx0+i])/2*gap;});zMeio/=m.moveis.length;}var sen2=Math.sin(th2)*Math.sin(th2);
    m.moveis.forEach(function(f,i){var z0=a0m[i]*gap,z1=A1?A1[nfx0+i]*gap:z0,h=fin?(ESP?z0-(typeof DOBRA_ALFA==="undefined"?.2:DOBRA_ALFA)*(z0-HB):(z0+z1)/2):(vale?ztop+gap/2:zbot-gap/2),dz=z0-h,c=Math.cos(th2),sn=Math.sin(th2),sm=0,sobe=(fin&&ESP?(z1-(2*h-z0))*Math.min(1,(1-c)/2*SOBE_K):0)+(A1&&MEIO_COMUM?(zMeio-(z0+z1)/2)*sen2:0);
        f.p.forEach(function(v){sm+=(v[0]-m.linha.a[0])*nx+(v[1]-m.linha.a[1])*ny;});var sgd=sm<0?-1:1; /* lado do pedaço: um só para o pedaço inteiro (ponto em cima da dobra não troca de lado) */
        // DOBRADIÇA ELÁSTICA (12/11, pedido do Douglas: "dobra como se fosse uma borracha, não separa"): perto da linha da dobra o papel
        // não quebra num canto; ele faz uma curva (arco de raio R) que liga a parte parada à parte que gira. R é maior para as camadas de
        // fora da pilha (elas dão a volta por fora das de dentro) e vai a zero no começo e no fim (o papel termina dobrado rente).
        var ELA=fin&&(typeof DOBRA_ELASTICA==="undefined"||DOBRA_ELASTICA); /* desligada por padrão: a 1ª versão (12/11) piorou o gabarito; ver memória */
        if(ELA){/* 2ª versão (12/11): raio pequeno e igual para a pilha, que cresce até o meio do movimento e volta a zero no fim
            (o fim encaixa igual ao motor sem curva); dentro da curva cada ponto gira só o ângulo dele (a0/R), fora gira o ângulo todo. */
            var R=gap*(typeof DOBRA_RAIO==="undefined"?.6:DOBRA_RAIO)*Math.sin(th2);if(R<gap*.5)R=0;var Larc=R*th2,NS=typeof DOBRA_FATIAS==="undefined"?Math.max(4,Math.ceil(th2/.12)):DOBRA_FATIAS,pecas=[f.p];
            if(R>1e-6)for(var k=1;k<=NS;k++){var dist=Larc*k/NS,ap=[m.linha.a[0]+sgd*nx*dist,m.linha.a[1]+sgd*ny*dist],nv=[];pecas.forEach(function(pc){var r2=cortarEm(pc,ap,m.linha.d,0);if(r2[0])nv.push(r2[0]);if(r2[1])nv.push(r2[1]);});pecas=nv;}
            pecas.forEach(function(pc){out.push({pts:pc.map(function(v){var rx=v[0]-m.linha.a[0],ry=v[1]-m.linha.a[1],sd=rx*nx+ry*ny,ao=rx*dx+ry*dy,a0=sd*sgd,sl,zl,an;
                if(R>1e-9&&a0<=Larc){an=Math.max(0,a0)/R;sl=R*Math.sin(an);zl=R*(1-Math.cos(an));}else if(R>1e-9&&a0>Larc){an=th2;sl=R*Math.sin(th2)+(a0-Larc)*c;zl=R*(1-c)+(a0-Larc)*sn;}else{an=th2;sl=a0*c;zl=a0*sn;}
                var ca=c,sa=sn,s1,z1v; /* a folga entre camadas gira com o pedaço todo (girar com o ângulo local esticava as faixas finas) */if(vale){s1=sl-dz*sa;z1v=zl+dz*ca;}else{s1=sl+dz*sa;z1v=-zl+dz*ca;}
                return [m.linha.a[0]+ao*dx+sgd*s1*nx,m.linha.a[1]+ao*dy+sgd*s1*ny,h+z1v+sobe,v[2],v[3]];}),virada:f.virada});});
            return;}
        out.push({pts:f.p.map(function(v){var rx=v[0]-m.linha.a[0],ry=v[1]-m.linha.a[1],sd=rx*nx+ry*ny,ao=rx*dx+ry*dy,a0=sd*sgd,s1,z1v;
            if(vale){s1=a0*c-dz*sn;z1v=a0*sn+dz*c;}else{s1=a0*c+dz*sn;z1v=-a0*sn+dz*c;}
            return [m.linha.a[0]+ao*dx+sgd*s1*nx,m.linha.a[1]+ao*dy+sgd*s1*ny,h+z1v+sobe,v[2],v[3]];}),virada:f.virada});});
    return out;}
function camadaNoMeio(m){if(!m.moveis.length||!m.fixas.length)return false;var cs=m.moveis.map(function(f){return f.c;}),lo=Math.min.apply(0,cs),hi=Math.max.apply(0,cs);
    return m.fixas.some(function(f){if(!(f.c>lo&&f.c<hi))return false;return f.p.some(function(v){return Math.abs(lado(v,m.linha.a,m.linha.d))/Math.hypot(m.linha.d[0],m.linha.d[1])<1e-7;});});}
// ======================= MOTORES DE MOVIMENTO POR TIPO DE DOBRA (Claude, 19/11, pedido do Douglas) =======================
// Cada tipo de dobra tem o seu motor de movimento e um não é usado no lugar do outro:
//   dobra simples (vale/montanha) ... quadroCru: giro da pilha; camadas concêntricas quando há camadas paradas no meio
//   enfiar no bolso / aba que termina por baixo de camadas paradas ... quadroBolso: a mão abre as camadas de cima (giram na dobradiça delas)
//   invertida por dentro ... quadroInvertidaP: vértice de 4 vincos, o corpo abre como livro
//   invertida por fora .... quadroInvertidaP (ramo "fora"): só as metades da ponta se abrem
//   pétala ................ quadroPetala: pipa nas duas camadas de cima e a ponta sobe
//   composta (prega, zigue-zague, afundar) ... cada movimento com o motor do tipo dele, um depois do outro
//   colapso / formas 3D ... motores próprios (barco, balão): não foram mexidos
// Os números de cada motor (abertura, tempo) não são fixos: para cada passo o motor testa o comportamento de antes e algumas
// variações, mede papel atravessando papel em quadros de amostra e fica com o melhor. O de antes vem primeiro e só é trocado se
// outro for estritamente melhor: um ajuste novo nunca apaga o acerto antigo. As leis fixas (não estica, não rasga, área, ordem
// das camadas, Kawasaki e Maekawa) não são ajustáveis: são conferidas sempre.
var PAPEIS={seda:{nome:"papel de seda",esp:.03,rigidez:.15},kami:{nome:"kami (papel de origami)",esp:.07,rigidez:.35},sulfite:{nome:"sulfite 75 g/m²",esp:.1,rigidez:.5},
    kraft:{nome:"kraft 120 g/m²",esp:.15,rigidez:.7},cartolina:{nome:"cartolina 180 g/m²",esp:.25,rigidez:1}},PAPEL_ATUAL="sulfite";
function tipoDePapel(n){if(n&&PAPEIS[n])PAPEL_ATUAL=n;var P=PAPEIS[PAPEL_ATUAL];return {id:PAPEL_ATUAL,nome:P.nome,esp:P.esp,rigidez:P.rigidez,fatorEspessura:P.esp/.1};}
function rigidez(){return PAPEIS[PAPEL_ATUAL].rigidez;}
// papel atravessando papel num quadro (mesmo critério de tests/auditar_quadros.js, com folga de 0,6 mm na folha A4)
function contarAtravessa(ps,limite){var T=[],EPS=.6/297;ps.forEach(function(q,qi){var P=q.pts;if(!P)return;for(var i=1;i+1<P.length;i++)T.push([P[0],P[i],P[i+1],qi]);});
    if(T.length>(limite||700))return -1;
    var bb=T.map(function(t){var b=[];for(var k=0;k<3;k++)b.push([Math.min(t[0][k],t[1][k],t[2][k])-EPS,Math.max(t[0][k],t[1][k],t[2][k])+EPS]);return b;}),n=0;
    var sub=function(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];},cr=function(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];},dt=function(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];};
    var comum=function(p,B){for(var k=0;k<3;k++)if(Math.abs(B[k][3]-p[3])<1e-4&&Math.abs(B[k][4]-p[4])<1e-4)return true;return false;};
    var cruza=function(A,B){var nn=cr(sub(B[1],B[0]),sub(B[2],B[0])),L=Math.hypot(nn[0],nn[1],nn[2]);if(L<1e-12)return false;nn=[nn[0]/L,nn[1]/L,nn[2]/L];
        for(var e=0;e<3;e++){var p=A[e],q=A[(e+1)%3];if(comum(p,B)||comum(q,B))continue;var dp=dt(sub(p,B[0]),nn),dq=dt(sub(q,B[0]),nn);
            if((dp>EPS&&dq<-EPS)||(dp<-EPS&&dq>EPS)){var tt=dp/(dp-dq),x=[p[0]+(q[0]-p[0])*tt,p[1]+(q[1]-p[1])*tt,p[2]+(q[2]-p[2])*tt],dentro=true;
                for(var k=0;k<3;k++){var a=B[k],b=B[(k+1)%3];if(dt(cr(sub(b,a),sub(x,a)),nn)<-1e-9){dentro=false;break;}}if(dentro)return true;}}return false;};
    for(var i=0;i<T.length;i++)for(var j=i+1;j<T.length;j++){if(T[i][3]===T[j][3])continue;var ok=true;for(var k=0;k<3;k++)if(bb[i][k][1]<bb[j][k][0]||bb[j][k][1]<bb[i][k][0]){ok=false;break;}
        if(ok&&(cruza(T[i],T[j])||cruza(T[j],T[i])))n++;}
    return n;}
// escolhe, para ESTE passo, os números do motor que deixam menos papel atravessando (guardado no passo; o 1º candidato é o de antes)
var AJUSTE_LIGADO=true,AJUSTE_QUADROS=[.1,.25,.4,.55,.7,.82,.92];
function ajustar(nome,faces,s,idx,gap,cands,gera0){if(!AJUSTE_LIGADO||cands.length<2)return cands[0];
    var fim=null,ini=null,ext={};var gera=function(c,uu){var cru=gera0(c,uu);if(uu>.25&&uu<.75)return cru;var k=cands.indexOf(c);
        if(!fim){fim=poligonos(passo(faces,s,idx,gap),gap);ini=poligonos(faces,gap);}if(!ext[k])ext[k]={f:gera0(c,1),i:gera0(c,0)};return encaixar(cru,uu,ext[k].f,fim,ext[k].i,ini);};
    var cache=s._ajustes;if(!cache){cache={};try{Object.defineProperty(s,"_ajustes",{enumerable:false,value:cache,writable:true,configurable:true});}catch(e){s._ajustes=cache;}}
    nome=nome+(ALT_FORCA_GLOBAL?"|altura antiga":""); /* 25/11: a escolha de cada motor é guardada separada para cada jeito de altura */
    var C=cache[nome];if(C&&C.faces===faces&&C.gap===gap&&C.papel===PAPEL_ATUAL)return C.par;
    var melhor=cands[0],nota=null,notas=[];
    for(var i=0;i<cands.length;i++){var sc=0;for(var q=0;q<AJUSTE_QUADROS.length;q++){var n=contarAtravessa(gera(cands[i],AJUSTE_QUADROS[q]));if(n<0){sc=-1;break;}sc+=n;if(nota!==null&&sc>=nota)break;}
        notas.push(sc);if(sc<0){melhor=cands[0];nota=-1;break;}if(nota===null||sc<nota){nota=sc;melhor=cands[i];}if(nota===0)break;}
    cache[nome]={faces:faces,gap:gap,papel:PAPEL_ATUAL,par:melhor,nota:nota,notas:notas};return melhor;}
// MOTOR DO BOLSO: a aba termina por baixo de camadas paradas (enfiar no bolso, ou o motor arrumou assim). A mão abre essas camadas:
// elas giram juntas na dobradiça delas (a beirada mais longe da linha de dobra, presa ao resto do papel), deixam a aba entrar e voltam.
// 1ª tentativa (19/11, só levantar as camadas) piorou; agora gira na dobradiça e a abertura é escolhida pelo ajuste (0 = como antes).
function quadroBolso(faces,s,idx,u,gap){if(s.vinco)return null;var m=dobrar(faces,s);if(!m.moveis.length||!m.fixas.length)return null;
    var B=s._bolsoGeo;if(!B||B.faces!==faces){var fin=passo(faces,s,idx,gap),nfx=m.fixas.length,mv=fin.slice(nfx);
        // as partes finais da aba (no fim do passo) e as paradas que ficam por cima delas
        if(mv.length!==m.moveis.length){B={faces:faces,nada:true};}
        else{var vale=m.vale,cmin=Math.min.apply(0,mv.map(function(f){return f.c;})),cmax=Math.max.apply(0,mv.map(function(f){return f.c;}));
            var cob=[];m.fixas.forEach(function(f,i){if(vale?!(f.c>cmin):!(f.c<cmax))return;if(mv.some(function(g){var ip=recortar(f.p,g.p,0);return ip&&area(ip)>1e-9;}))cob.push(i);});
            if(!cob.length)B={faces:faces,nada:true};
            else{ // dobradiça: aresta das camadas que cobrem, presa (u,v) a uma parte que não cobre, mais longe da linha de dobra
                var L=Math.hypot(m.linha.d[0],m.linha.d[1]),dist=function(P){return Math.abs(lado(P,m.linha.a,m.linha.d))/L;},melhor=null;
                cob.forEach(function(i){var P=m.fixas[i].p;for(var k=0;k<P.length;k++){var a=P[k],b=P[(k+1)%P.length],mid=[(a[0]+b[0])/2,(a[1]+b[1])/2],dd=dist(mid);
                    var presa=m.fixas.some(function(g,j){if(cob.indexOf(j)>=0)return false;return g.p.some(function(v){return Math.abs(v[2]-(a[2]+b[2])/2)<1e-6&&Math.abs(v[3]-(a[3]+b[3])/2)<1e-6;})||presas([a,b],g.p,{a:[1e9,1e9],d:[1,0]});});
                    var nota=dd+(presa?10:0);if(!melhor||nota>melhor.nota)melhor={a:a,b:b,nota:nota};}});
                var c0=m.fixas.map(function(f){return f.c;}),zb=Math.min.apply(0,cob.map(function(i){return c0[i];}))*gap;
                B={faces:faces,cob:cob,eixo:melhor,zb:zb,sg:vale?1:-1};}}
        try{Object.defineProperty(s,"_bolsoGeo",{enumerable:false,value:B,writable:true,configurable:true});}catch(e){s._bolsoGeo=B;}}
    if(B.nada&&!s._lugar)return null;
    var R=rigidez(),cands=B.nada?[{abre:0}]:[0,.2,.4,.65,.95,1.3].map(function(a){return {abre:a};}); // mesma lista para todo papel: a abertura que precisa depende da altura da pilha (papel grosso abre mais)
    // se o motor arrumou as camadas de outro jeito (s._lugar), a aba pode terminar do outro lado: o giro no outro sentido também concorre
    if(s._lugar){cands.push({inv:true});if(!B.nada)cands.push({inv:true,abre:.4});}
    var sInv=null;
    var gera=function(c,uu){var out;if(c.inv){if(!sInv){sInv={};Object.keys(s).forEach(function(k){if(k.charAt(0)!=="_")sInv[k]=s[k];});sInv.tipo=s.tipo==="montanha"?"vale":"montanha";}
            out=quadroCru(faces,sInv,idx,uu,gap,true);}else out=quadroCru(faces,s,idx,uu,gap,true);if(!c.abre||B.nada)return out;
        var a=B.eixo.a,b=B.eixo.b,d=[b[0]-a[0],b[1]-a[1]],Ld=Math.hypot(d[0],d[1])||1;d=[d[0]/Ld,d[1]/Ld];var nrm=[-d[1],d[0]];
        // o lado que abre é o que fica do lado da linha de dobra
        var lm=m.linha.a;if((lm[0]-a[0])*nrm[0]+(lm[1]-a[1])*nrm[1]<0)nrm=[-nrm[0],-nrm[1]];
        var ang=c.abre*Math.pow(Math.sin(Math.PI*Math.min(1,uu/.92)),.8)*B.sg,co=Math.cos(ang),si=Math.sin(ang);
        var zbL=1e9;B.cob.forEach(function(i){if(out[i]&&out[i].pts.length)zbL=Math.min(zbL,out[i].pts[0][2]);});if(zbL>1e8)zbL=B.zb; /* ALTURA LOCAL (23/11): a dobradiça fica na altura desenhada da camada mais baixa que abre */
        B.cob.forEach(function(i){var q=out[i];if(!q)return;q.pts=q.pts.map(function(P){var rx=P[0]-a[0],ry=P[1]-a[1],al=rx*d[0]+ry*d[1],w=rx*nrm[0]+ry*nrm[1],z=P[2]-zbL;
            return [a[0]+al*d[0]+(w*co-z*si)*nrm[0],a[1]+al*d[1]+(w*co-z*si)*nrm[1],zbL+w*si+z*co,P[3],P[4]];});});
        return out;};
    var par=ajustar("bolso",faces,s,idx,gap,cands,gera);if(!par.abre&&!par.inv)return null;return gera(par,u);}
// LEIS FIXAS DA DOBRA PLANA (valem para qualquer papel e qualquer dobra): em cada vértice de dentro do papel onde chegam vincos,
//  Maekawa: |montanhas − vales| = 2;  Kawasaki: a soma dos ângulos alternados entre os vincos é 180°.
function leisDobra(faces){var grade={},nPts=0;
    // pontos do papel aberto juntados com tolerância (arredondar sozinho separava 0,31065750 de 0,31065749 e inventava vinco "solto")
    var K=function(u,v){var gx=Math.floor(u*1e6),gy=Math.floor(v*1e6);for(var i=-1;i<=1;i++)for(var j=-1;j<=1;j++){var L=grade[(gx+i)+"_"+(gy+j)];if(L)for(var k=0;k<L.length;k++)if(Math.abs(L[k][0]-u)<3e-7&&Math.abs(L[k][1]-v)<3e-7)return "p"+L[k][2];}
        var c=gx+"_"+gy;(grade[c]=grade[c]||[]).push([u,v,nPts]);return "p"+(nPts++);},W=0,H=0,ori=faces.map(orientada);
    faces.forEach(function(f){f.p.forEach(function(v){W=Math.max(W,v[2]);H=Math.max(H,v[3]);});});
    var pts={},seg=[];faces.forEach(function(f,fi){f.p.forEach(function(v){pts[K(v[2],v[3])]=[v[2],v[3]];});});var lista=Object.keys(pts).map(function(k){return pts[k];});
    // arestas no papel aberto, partidas nos vértices que caem no meio delas
    faces.forEach(function(f,fi){var P=f.p;for(var i=0;i<P.length;i++){var a=[P[i][2],P[i][3]],b=[P[(i+1)%P.length][2],P[(i+1)%P.length][3]],d=[b[0]-a[0],b[1]-a[1]],l2=d[0]*d[0]+d[1]*d[1];if(l2<1e-14)continue;
        var ts=[0,1];lista.forEach(function(q){var t=((q[0]-a[0])*d[0]+(q[1]-a[1])*d[1])/l2;if(t<=1e-7||t>=1-1e-7)return;var ex=a[0]+t*d[0]-q[0],ey=a[1]+t*d[1]-q[1];if(ex*ex+ey*ey<1e-12)ts.push(t);});
        ts.sort(function(x,y){return x-y;});for(var k=0;k+1<ts.length;k++){var A=[a[0]+d[0]*ts[k],a[1]+d[1]*ts[k]],B2=[a[0]+d[0]*ts[k+1],a[1]+d[1]*ts[k+1]];seg.push({k1:K(A[0],A[1]),k2:K(B2[0],B2[1]),A:A,B:B2,f:fi});}}});
    var porA={};seg.forEach(function(s){var k=s.k1<s.k2?s.k1+"|"+s.k2:s.k2+"|"+s.k1;(porA[k]=porA[k]||[]).push(s);});
    var porV={};Object.keys(porA).forEach(function(k){var L=porA[k];if(L.length!==2)return;var fa=faces[L[0].f],fb=faces[L[1].f];if(ori[L[0].f]===ori[L[1].f])return;
        var mv=((fb.c>fa.c)!==ori[L[0].f])?"M":"V";[[L[0].A,L[0].B],[L[0].B,L[0].A]].forEach(function(e){var kv=K(e[0][0],e[0][1]);(porV[kv]=porV[kv]||[]).push({ang:Math.atan2(e[1][1]-e[0][1],e[1][0]-e[0][0]),t:mv,v:e[0]});});});
    var ruins=[],n=0;Object.keys(porV).forEach(function(kv){var L=porV[kv],v=L[0].v;if(v[0]<1e-5||v[1]<1e-5||v[0]>W-1e-5||v[1]>H-1e-5)return; // vértice na borda do papel: sem lei
        n++;var nm=L.filter(function(x){return x.t==="M";}).length,nv=L.length-nm;L.sort(function(a,b){return a.ang-b.ang;});var alt=0;
        for(var i=0;i<L.length;i++){var a=L[(i+1)%L.length].ang-L[i].ang;if(a<=0)a+=2*Math.PI;if(i%2===0)alt+=a;}
        var maek=Math.abs(nm-nv)===2,kaw=L.length%2===0&&Math.abs(alt-Math.PI)<1e-5;if(!maek||!kaw)ruins.push({vertice:v,vincos:L.length,montanhas:nm,vales:nv,somaAlternada:+(alt*180/Math.PI).toFixed(4),maekawa:maek,kawasaki:kaw});});
    return {ok:!ruins.length,vertices:n,erros:ruins.slice(0,5),n:ruins.length};}
// vincos (no papel aberto) criados por um passo, para o padrão 2D
// vinco de várias linhas: {linhas:[[p,q],...], tipo} marca todas (dobra e desdobra cada uma), sem mexer no papel
function subLinha(l,tipo){var d=[l[1][0]-l[0][0],l[1][1]-l[0][1]],m=[(l[0][0]+l[1][0])/2-d[1]*.01,(l[0][1]+l[1][1])/2+d[0]*.01];return {p:l[0],q:l[1],mover:m,tipo:tipo||"vale",vinco:true};}
function vincos(faces,s){var t=tipoPasso(s);if(s.linhas){var r=[];s.linhas.forEach(function(l){r=r.concat(dobrar(faces,subLinha(l,s.tipo)).vincos);});return r;}if(t==="dobra"||t==="vinco"||t==="invertida")return dobrar(faces,s).vincos;if(t==="petala")return petalaEstados(faces,s,0).vincos;if(t==="esmagar")return esmVincos(faces,s);if(t==="composta")return compostaEstados(faces,s,0).vincos;if(t==="colapso"&&s.vincos)return s.vincos;return [];}
// conferência: área total, papel preservado (isometria) e camadas
function conferir(r,gap){var e=estados(r,gap),A=r.w*r.h,rel=[];
    e.forEach(function(f,i){var s=i?r.passos[i-1]:null,tp=s?tipoPasso(s):"papel",a=0,au=0,erroIso=0,nan=false;
        f.forEach(function(x){au+=areaUV(x.p);if(!x.d3)a+=area(x.p);x.p.forEach(function(v){v.forEach(function(n){if(!isFinite(n))nan=true;});});
            if(!x.d3||tp==="pose3d"){for(var j=0;j<x.p.length;j++)for(var k=j+1;k<x.p.length;k++){var P=x.p[j],Q=x.p[k],d3=Math.hypot(P[0]-Q[0],P[1]-Q[1],x.d3?P[4]-Q[4]:0),du=Math.hypot(P[2]-Q[2],P[3]-Q[3]);
                erroIso=Math.max(erroIso,Math.abs(d3-du));}}});
        var plano=!f.some(function(x){return x.d3;})&&tp!=="pose3d"&&tp!=="inflar",cm=plano?camadasOk(f):null;
        rel.push({passo:i,tipo:tp,faces:f.length,areaPapel:au,areaDobrada:a,area:A,erroIso:erroIso,nan:nan,camadas:faixaC(f),rasgo:plano?rasgo(f):null,camadasOk:cm?cm.ok:null,leis:plano?leisDobra(f):null,errosCamadas:cm&&!cm.ok?cm.erros:undefined});});
    return rel;}
// CONFERÊNCIA FÍSICA DO PAPEL PLANO (Claude, 19/11) — o próprio motor confere cada estado, sem depender de olho:
//  rasgo(faces): o mesmo ponto do papel aberto (u,v) não pode estar em dois lugares do papel dobrado.
//  camadasOk(faces): papel não atravessa papel. Para cada dobra (duas partes vizinhas no papel aberto, uma virada em relação à
//   outra) e cada emenda plana: (1) nenhuma parte que cubra a linha da dobra pode ficar entre as duas camadas dela;
//   (2) duas dobras na mesma linha não podem se entrelaçar (a<c<b<d). Conferido contra o resolvedor de camadas do Rabbit Ear.
function orientada(f){var a=0,b=0,P=f.p;for(var i=0;i<P.length;i++){var p=P[i],q=P[(i+1)%P.length];a+=p[0]*q[1]-q[0]*p[1];b+=p[2]*q[3]-q[2]*p[3];}return (a>0)===(b>0);}
function chaveUV(v){return Math.round(v[2]*1e6)+"_"+Math.round(v[3]*1e6);}
function rasgo(faces){var porUV={},maxd=0;faces.forEach(function(f){var P=f.p;for(var i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length];
        [a,[(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,(a[3]+b[3])/2]].forEach(function(v){var k=chaveUV(v),o=porUV[k];if(!o)porUV[k]=v;else maxd=Math.max(maxd,Math.hypot(v[0]-o[0],v[1]-o[1]));});}});
    return maxd;}
// emendas: pares de faces com um trecho de aresta em comum no papel aberto; devolve o trecho em xy
function emendas(faces){var lista=[],seg=[];faces.forEach(function(f,fi){var P=f.p;for(var i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length];if(Math.hypot(a[2]-b[2],a[3]-b[3])>1e-9)seg.push({f:fi,a:a,b:b});}});
    var porLinha={};seg.forEach(function(s){var dx=s.b[2]-s.a[2],dy=s.b[3]-s.a[3],L=Math.hypot(dx,dy),nx=-dy/L,ny=dx/L;if(nx<-1e-9||(Math.abs(nx)<1e-9&&ny<0)){nx=-nx;ny=-ny;}
        var k=Math.round(nx*1e5)+"_"+Math.round(ny*1e5)+"_"+Math.round((nx*s.a[2]+ny*s.a[3])*1e5);(porLinha[k]=porLinha[k]||[]).push(s);});
    Object.keys(porLinha).forEach(function(k){var L=porLinha[k];if(L.length<2)return;var d=[L[0].b[2]-L[0].a[2],L[0].b[3]-L[0].a[3]],t=function(v){return v[2]*d[0]+v[3]*d[1];};
        for(var i=0;i<L.length;i++)for(var j=i+1;j<L.length;j++){var A=L[i],B=L[j];if(A.f===B.f)continue;var a0=t(A.a),a1=t(A.b),b0=t(B.a),b1=t(B.b),lo=Math.max(Math.min(a0,a1),Math.min(b0,b1)),hi=Math.min(Math.max(a0,a1),Math.max(b0,b1));
            if(hi-lo<1e-7*Math.hypot(d[0],d[1]))continue;var w=function(S,x){var s0=t(S.a),s1=t(S.b),u=(x-s0)/(s1-s0);return [S.a[0]+u*(S.b[0]-S.a[0]),S.a[1]+u*(S.b[1]-S.a[1])];};
            lista.push({f:A.f,g:B.f,p:w(A,lo),q:w(A,hi)});}});return lista;}
// o trecho p-q passa por dentro da face (não só pela borda)?
function cobre(f,p,q){var P=f.p,t0=0,t1=1,d=[q[0]-p[0],q[1]-p[1]],s=0;for(var i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-b[0]*a[1];}var sg=s>0?1:-1;
    for(i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length],e=[b[0]-a[0],b[1]-a[1]],L=Math.hypot(e[0],e[1]);if(L<1e-12)continue;var n=[-e[1]*sg/L,e[0]*sg/L]; // normal para dentro
        var num=(p[0]-a[0])*n[0]+(p[1]-a[1])*n[1]-1e-7,den=d[0]*n[0]+d[1]*n[1];if(Math.abs(den)<1e-14){if(num<0)return false;continue;}var tt=-num/den;if(den>0)t0=Math.max(t0,tt);else t1=Math.min(t1,tt);if(t1-t0<1e-6)return false;}
    return t1-t0>1e-6;}
// ACOMODAR (Claude, 19/11): resolvedor de camadas do próprio motor. As partes que dobraram já têm o lugar no plano (x,y); falta a
// altura (c). Põe uma de cada vez no vão mais perto da altura desejada e volta atrás quando papel atravessa papel (camadasOk na
// parte já posta, que é condição necessária). Limite de tentativas para não travar a tela; sem solução, devolve null.
function acomodar(fixas,novas,quer,limite){var todas=fixas.concat(novas),R=restricoes(todas),nf=fixas.length,cs=todas.map(function(f,i){return i<nf?f.c:undefined;}),cont=0,lim=limite||200000;
    var ordem=novas.map(function(f,i){return i;});ordem.sort(function(a,b){return quer[b]-quer[a];});
    var okFace=function(fi){var L=R.de[fi];for(var q=0;q<L.length;q++)if(quebra(R,cs,L[q][0],R[L[q][0]][L[q][1]]))return false;return true;};
    var feitos={};
    function vaosDe(i){var niv=cs.filter(function(c){return c!==undefined;}).filter(function(c,j,l){return l.indexOf(c)===j;}).sort(function(a,b){return a-b;});
        var vs=niv.length?[niv[0]-1].concat(niv.slice(0,-1).map(function(c,j){return (c+niv[j+1])/2;}),[niv[niv.length-1]+1]):[quer[i]],fi=nf+i,bons=[]; // sem nada parado (o modelo inteiro dobra): começa na altura pedidavs.sort(function(a,b){return Math.abs(a-quer[i])-Math.abs(b-quer[i]);});
        vs.forEach(function(v){cont++;cs[fi]=v;if(okFace(fi))bons.push(v);});cs[fi]=undefined;return bons;}
    // escolhe sempre a parte com menos lugares possíveis (a mais presa); se alguma não tem lugar, volta atrás na hora
    function tenta(k){if(k===ordem.length)return true;if(cont>lim)return false;var melhor=null,mv=null;
        for(var q=0;q<ordem.length;q++){var i=ordem[q];if(feitos[i])continue;var b=vaosDe(i);if(!b.length)return false;if(!melhor||b.length<mv.length){melhor=i;mv=b;if(b.length===1)break;}}
        feitos[melhor]=1;for(var v=0;v<mv.length;v++){cs[nf+melhor]=mv[v];if(tenta(k+1))return true;}feitos[melhor]=0;cs[nf+melhor]=undefined;return false;}
    var ok=tenta(0);acomodar.motivo=ok?null:(cont>lim?"limite":"impossivel");if(!ok)return null;return cs.slice(nf);}
// restrições de camadas que só dependem da geometria (x,y e u,v): calculadas uma vez e conferidas para qualquer altura c
//  E: [a,b,k]   k não pode ficar entre a e b (papel que cobre a dobra/emenda a-b; ou a metade do plano que passa na linha da dobra)
//  X: [a,b,c,d] as dobras a-b e c-d (mesma linha, abas do mesmo lado) não podem se entrelaçar
//  P: [x1,x2,y1,y2] dois planos que cruzam a mesma linha: x1 acima de x2 deste lado ⇔ y1 acima de y2 do outro
function restricoes(faces){var Em=emendas(faces),ori=faces.map(orientada),R={E:[],X:[],P:[]};
    var dobras=Em.filter(function(e){return ori[e.f]!==ori[e.g];}),planas=Em.filter(function(e){return ori[e.f]===ori[e.g];});
    Em.forEach(function(e){faces.forEach(function(f,k){if(k===e.f||k===e.g)return;if(cobre(f,e.p,e.q))R.E.push([e.f,e.g,k]);});});
    var col=function(A,B){var dA=[A.q[0]-A.p[0],A.q[1]-A.p[1]],LA=Math.hypot(dA[0],dA[1]);if(LA<1e-9)return null;var dist=function(v){return Math.abs((v[0]-A.p[0])*dA[1]-(v[1]-A.p[1])*dA[0])/LA;};
        if(dist(B.p)>1e-7||dist(B.q)>1e-7)return null;var pr=function(v){return ((v[0]-A.p[0])*dA[0]+(v[1]-A.p[1])*dA[1])/LA;},b0=pr(B.p),b1=pr(B.q);
        if(Math.min(LA,Math.max(b0,b1))-Math.max(0,Math.min(b0,b1))<1e-7)return null;return function(fi){return lado(centro(faces[fi].p),A.p,dA)>0;};};
    for(var i=0;i<dobras.length;i++)for(var j=i+1;j<dobras.length;j++){var A=dobras[i],B=dobras[j],ld=col(A,B);if(!ld)continue;if(ld(A.f)!==ld(B.f))continue;R.X.push([A.f,A.g,B.f,B.g]);}
    dobras.forEach(function(A){planas.forEach(function(B){var ld=col(A,B);if(!ld)return;var mesmo=ld(B.f)===ld(A.f)?B.f:B.g;R.E.push([A.f,A.g,mesmo]);});});
    for(i=0;i<planas.length;i++)for(j=i+1;j<planas.length;j++){var P1=planas[i],P2=planas[j],l2=col(P1,P2);if(!l2)continue;
        var x1=l2(P1.f)?P1.f:P1.g,y1=x1===P1.f?P1.g:P1.f,x2=l2(P2.f)?P2.f:P2.g,y2=x2===P2.f?P2.g:P2.f;R.P.push([x1,x2,y1,y2]);}
    // D: duas partes que se sobrepõem no plano não podem estar na mesma altura (seria papel dentro de papel)
    R.D=[];var cx=faces.map(function(f){return caixa([f]);});
    for(i=0;i<faces.length;i++)for(j=i+1;j<faces.length;j++){var a=cx[i],b=cx[j];if(a.x1<b.x0+1e-9||b.x1<a.x0+1e-9||a.y1<b.y0+1e-9||b.y1<a.y0+1e-9)continue;
        var ip=recortar(faces[i].p,faces[j].p,0);if(ip&&area(ip)>1e-9)R.D.push([i,j]);}
    // índice: restrições de cada face, para conferir só o que mudou
    R.de=faces.map(function(){return [];});[["E",R.E],["X",R.X],["P",R.P],["D",R.D]].forEach(function(par){par[1].forEach(function(r,ri){r.forEach(function(fi){var L=R.de[fi];if(!L.length||L[L.length-1][1]!==ri||L[L.length-1][0]!==par[0])L.push([par[0],ri]);});});});
    return R;}
function quebra(R,cs,tipo,r){var u=function(i){return cs[i]===undefined||cs[i]===null;};if(r.some(u))return false;
    if(tipo==="E"){var lo=Math.min(cs[r[0]],cs[r[1]]),hi=Math.max(cs[r[0]],cs[r[1]]);return hi-lo>1e-9&&cs[r[2]]>lo+1e-9&&cs[r[2]]<hi-1e-9;}
    if(tipo==="X"){var a0=Math.min(cs[r[0]],cs[r[1]]),a1=Math.max(cs[r[0]],cs[r[1]]),c0=Math.min(cs[r[2]],cs[r[3]]),c1=Math.max(cs[r[2]],cs[r[3]]);return (a0<c0&&c0<a1&&a1<c1)||(c0<a0&&a0<c1&&c1<a1);}
    if(tipo==="D")return Math.abs(cs[r[0]]-cs[r[1]])<1e-9;
    var o1=cs[r[0]]-cs[r[1]],o2=cs[r[2]]-cs[r[3]];return Math.abs(o1)>1e-9&&Math.abs(o2)>1e-9&&(o1>0)!==(o2>0);}
var NOMES={E:"atravessa",X:"entrelaça",P:"planos se cruzam",D:"mesma altura"};
function camadasOk(faces,R){R=R||restricoes(faces);var cs=faces.map(function(f){return f.c;}),erros=[];
    ["E","X","P","D"].forEach(function(tp){R[tp].forEach(function(r){if(quebra(R,cs,tp,r))erros.push({tipo:NOMES[tp],faces:r});});});
    return {ok:!erros.length,erros:erros.slice(0,5),n:erros.length};}
// setas e linhas de dobra de um passo (pedido do Douglas, 10/11): o que o diagrama de papel mostra — a linha onde dobrar (vale
// tracejada azul, montanha traço-ponto vermelha), a seta curva do movimento, seta de ida e volta para "marque e desdobre",
// setas de abrir/juntar nos colapsos, seta de virar e setas de puxar/girar nas formas 3D. Coordenadas do papel dobrado (xy).
function setas(faces,s){var t=tipoPasso(s),b=caixa(faces),out=[],cx=b.cx,cy=b.cy,R=Math.max(b.x1-b.x0,b.y1-b.y0);
    function recorta(a,d){var L=Math.hypot(d[0],d[1])||1,u=[d[0]/L,d[1]/L],t0=-1e9,t1=1e9;[[0,b.x0,b.x1],[1,b.y0,b.y1]].forEach(function(e){var k=e[0];if(Math.abs(u[k])<1e-9){if(a[k]<e[1]-1e-9||a[k]>e[2]+1e-9){t0=1;t1=0;}return;}var p=(e[1]-a[k])/u[k],q=(e[2]-a[k])/u[k];t0=Math.max(t0,Math.min(p,q));t1=Math.min(t1,Math.max(p,q));});
        var m=R*.06;return t1>t0?[[a[0]+u[0]*(t0-m),a[1]+u[1]*(t0-m)],[a[0]+u[0]*(t1+m),a[1]+u[1]*(t1+m)]]:null;}
    function dobraUma(sx,duplo){var r=resolver(sx),ln=recorta(r.a,r.d);if(ln)out.push({tipo:"linha",a:ln[0],b:ln[1],estilo:sx.tipo==="montanha"?"montanha":"vale"});
        if(r.mover){var para=refletir(r.mover,r.a,r.d);out.push({tipo:"seta",de:r.mover,para:para,duplo:!!duplo,tras:sx.tipo==="montanha"});}}
    if(t==="virar"){out.push({tipo:"virar",c:[cx,cy],r:R*.45});return out;}
    if(s.linhas){s.linhas.forEach(function(l){var d=[l[1][0]-l[0][0],l[1][1]-l[0][1]],ln=recorta(l[0],d);if(ln)out.push({tipo:"linha",a:ln[0],b:ln[1],estilo:s.tipo==="montanha"?"montanha":"vale"});});return out;}
    if(t==="dobra"||t==="vinco"){dobraUma(s,t==="vinco");return out;}
    if(t==="composta"){var CE2=compostaEstados(faces,s,0);s.composta.forEach(function(q,i){out=out.concat(setas(CE2.estados[i],q));});return out;}
    if(t==="invertida"){dobraUma(s,false);out.push({tipo:"invertida",dentro:s.invertida!=="fora",c:resolver(s).a});return out;}
    if(t==="petala"){var PE=petalaGeo(s);[[PE.B,PE.E],[PE.B,PE.F]].forEach(function(l){var ln=recorta(l[0],[l[1][0]-l[0][0],l[1][1]-l[0][1]]);if(ln)out.push({tipo:"linha",a:l[0],b:l[1],estilo:"montanha"});});
        out.push({tipo:"linha",a:PE.E,b:PE.F,estilo:"vale"});out.push({tipo:"seta",de:PE.B,para:refletir(PE.B,PE.E,[PE.F[0]-PE.E[0],PE.F[1]-PE.E[1]])});return out;}
    if(t==="colapso"){s.grupos.forEach(function(g){var c0=[(g.r[0][0]+g.r[1][0]+g.r[2][0])/3,(g.r[0][1]+g.r[1][1]+g.r[2][1])/3],c1=[(g.para[0][0]+g.para[1][0]+g.para[2][0])/3,(g.para[0][1]+g.para[1][1]+g.para[2][1])/3];
            if(Math.hypot(c1[0]-c0[0],c1[1]-c0[1])>R*.05)out.push({tipo:"seta",de:c0,para:c1,tras:g.lado==="tras"});});
        out.push({tipo:"abrir",c:[cx,b.y0+(b.y1-b.y0)*.15],r:R*.3});return out;}
    if(t==="pose3d"||t==="inflar"){var tx=(s.t||"").toLowerCase();
        if(/gire|gira/.test(tx))out.push({tipo:"girar",c:[cx,cy],r:R*.4});
        else if(/por baixo|polegares no fundo/.test(tx)){out.push({tipo:"seta",de:[cx,b.y0+R*.05],para:[cx-R*.35,b.y0-R*.2],reta:true});out.push({tipo:"seta",de:[cx,b.y0+R*.05],para:[cx+R*.35,b.y0-R*.2],reta:true});}
        else if(/feche|fechar|enrole|tubo|dobre as paredes/.test(tx)){out.push({tipo:"seta",de:[b.x0+R*.02,cy],para:[cx-R*.12,cy]});out.push({tipo:"seta",de:[b.x1-R*.02,cy],para:[cx+R*.12,cy]});}
        else if(/assopre|inflar/.test(tx))out.push({tipo:"seta",de:[cx,b.y0-R*.25],para:[cx,b.y0],reta:true});
        else{out.push({tipo:"seta",de:[cx-R*.08,b.y1-R*.1],para:[cx-R*.5,b.y1+R*.05],reta:true});out.push({tipo:"seta",de:[cx+R*.08,b.y1-R*.1],para:[cx+R*.5,b.y1+R*.05],reta:true});}return out;}
    return out;}
// medidas exatas (pedido do Douglas, 10/11): geometria exata pede o tamanho do papel e de cada dobra em centímetros e em polegadas.
// cm por unidade da receita: r.cmUnidade, ou A4 (21 × 29,7 cm) quando a proporção é √2, ou quadrado de 15 cm, ou 30 cm no lado maior.
function cmUnidade(r){if(r.cmUnidade)return r.cmUnidade;var a=Math.min(r.w,r.h),b=Math.max(r.w,r.h);if(Math.abs(b/a-Math.SQRT2)<.01)return 21/a;if(Math.abs(a-b)<1e-9)return 15/a;return 30/b;}
function fmtCm(x){return (Math.round(x*10)/10).toFixed(1).replace(".",",")+" cm";}
function fmtPol(x){var p=x/2.54,i=Math.floor(p),f=Math.round((p-i)*16);if(f===16){i++;f=0;}var g=f,d=16;while(g&&g%2===0){g/=2;d/=2;}return (i||!f?i:"")+(f?(i?" ":"")+g+"/"+d:"")+" in";}
function fmt(x){return fmtCm(x)+" ("+fmtPol(x)+")";}
function fmtArea(a){return (Math.round(a*10)/10).toFixed(1).replace(".",",")+" cm² ("+(Math.round(a/6.4516*100)/100).toFixed(2).replace(".",",")+" in²)";}
function tamanho(faces){var b=caixa(faces),z0=1e9,z1=-1e9,d3=false;faces.forEach(function(f){if(f.d3){d3=true;f.p.forEach(function(v){z0=Math.min(z0,v[4]);z1=Math.max(z1,v[4]);});}});return {w:b.x1-b.x0,h:b.y1-b.y0,z:d3?z1-z0:0,b:b};}
function medidas(e,r,i){var k=cmUnidade(r),s=r.passos[i-1],antes=e[i-1],depois=e[i],t=tipoPasso(s),out=[],T0=tamanho(antes),T1=tamanho(depois),b=T0.b;
    function num(x){return (Math.round(x*10)/10).toFixed(1).replace(".",",");}
    function ponto(p){var x=(p[0]-b.x0)*k,y=(p[1]-b.y0)*k;return "("+num(x)+"; "+num(y)+") cm = ("+fmtPol(x).replace(" in","")+"; "+fmtPol(y)+")";}
    function segmento(P,Q){var comp=Math.hypot(Q[0]-P[0],Q[1]-P[1])*k;return "de "+ponto(P)+" a "+ponto(Q)+", "+fmt(comp);}
    function linha(a,d){var L=Math.hypot(d[0],d[1])||1,u=[d[0]/L,d[1]/L],t0=-1e9,t1=1e9;[[0,b.x0,b.x1],[1,b.y0,b.y1]].forEach(function(q){var j=q[0];if(Math.abs(u[j])<1e-9)return;var p=(q[1]-a[j])/u[j],w=(q[2]-a[j])/u[j];t0=Math.max(t0,Math.min(p,w));t1=Math.min(t1,Math.max(p,w));});
        if(!(t1>t0))return null;var P=[a[0]+u[0]*t0,a[1]+u[1]*t0],Q=[a[0]+u[0]*t1,a[1]+u[1]*t1],comp=(t1-t0)*k;
        if(Math.abs(u[0])<1e-6)return "linha em pé a "+fmt((P[0]-b.x0)*k)+" da borda esquerda ("+fmt(comp)+" de comprimento)";
        if(Math.abs(u[1])<1e-6)return "linha deitada a "+fmt((P[1]-b.y0)*k)+" da borda de baixo ("+fmt(comp)+" de comprimento)";
        return "linha de "+fmt(comp)+", do ponto "+ponto(P)+" ao ponto "+ponto(Q)+" (inclinação de "+(Math.round(Math.atan2(Math.abs(u[1]),Math.abs(u[0]))*180/Math.PI*10)/10).toString().replace(".",",")+"°)";}
    if(!s.linhas&&(t==="dobra"||t==="vinco"||t==="invertida")){var rr=resolver(s),ln=linha(rr.a,rr.d);if(ln)out.push((t==="vinco"?"Vinco: ":t==="invertida"?"Dobra invertida "+(s.invertida==="fora"?"por fora":"por dentro")+": ":"Dobra: ")+ln+".");
        if(s.leva)out.push("A ponta anda "+fmt(Math.hypot(s.leva[1][0]-s.leva[0][0],s.leva[1][1]-s.leva[0][1])*k)+" até o ponto de chegada.");
        if(t==="dobra"){var dd=dobrar(antes,s),am=0;dd.moveis.forEach(function(f){am+=area(f.p);});if(am>1e-9)out.push("A parte que dobra tem "+fmtArea(am*k*k)+" de papel (somando as camadas).");}}
    else if(s.linhas){out.push("Vincos: "+s.linhas.map(function(l){var d=[l[1][0]-l[0][0],l[1][1]-l[0][1]],L=Math.hypot(d[0],d[1]),cheia=L>=Math.max(b.x1-b.x0,b.y1-b.y0)*.98||Math.abs(d[0])<1e-9||Math.abs(d[1])<1e-9;return cheia?linha(l[0],d):segmento(l[0],l[1]);}).filter(Boolean).join("; ")+".");}
    if(T1.z>1e-6)out.push("Fica com uns "+fmt(T1.w*k)+" × "+fmt(T1.h*k)+" × "+fmt(T1.z*k)+" de altura (forma 3D).");
    else out.push("Depois deste passo o modelo mede "+fmt(T1.w*k)+" × "+fmt(T1.h*k)+".");
    var sl=s._semLugar||(s.composta||[]).map(function(q){return q._semLugar;}).filter(Boolean)[0];
    if(sl)out.push(sl==="limite"?"Atenção: o motor não achou um jeito de arrumar as camadas desta dobra sem o papel atravessar papel (busca interrompida pelo limite).":"Atenção: do jeito pedido esta dobra é impossível no papel de verdade (as camadas teriam de se atravessar). Confira a linha ou as camadas escolhidas.");
    if(s._lugar&&s._lugar.resolvido)out.push("As camadas foram arrumadas pelo motor para o papel não se atravessar.");
    return out.join(" ");}
function medidaFolha(r){var k=cmUnidade(r);return "Folha de "+fmt(r.w*k)+" × "+fmt(r.h*k)+" (área "+fmtArea(r.w*r.h*k*k)+"). Se usar outro tamanho, todas as medidas mudam na mesma proporção. Os pontos são (distância da borda esquerda; distância da borda de baixo), medidos no modelo como ele está em cada passo.";}
function duracao(s){if(tipoPasso(s)==="composta")return s.composta.reduce(function(a,q){return a+duracao(q);},0);return s.esmagar?2:s.petala?2.4:s.invertida?1.4:s.linhas?Math.max(1,s.linhas.length*.7):typeof s.pose3d==="function"?2.5:s.grupos?1.6:1;}
// FAIXA MOLE DA DOBRA (18/11, pedido do doug: "a linha da dobra tem de ficar mole, contínua; se a criança vê pedaços separados ela pega a tesoura").
// Nos desenhos (parado e animação) as peças de papel são polígonos soltos; onde duas peças vizinhas no papel aberto (mesma aresta u,v) estão
// em lugares diferentes no 3D (dobra 180° entre camadas, dobra em ângulo, dobra no meio do movimento) esta função devolve uma faixa curva
// (meio tubo) que liga as duas arestas, com a cor certa por fora da curva. Só desenha: NÃO muda posição de papel nem as medidas/testes do motor.
// ps = saída de poligonos()/quadro() ([{pts:[[x,y,z,u,v]...],virada}]); devolve polígonos novos {pts,virada,sub:true,ponte:true}.
var PONTE_RAIO=.012,PONTE_FATIAS=7;
function pontes(ps,opc){opc=opc||{};var mx0=1e9,mx1=-1e9,my0=1e9,my1=-1e9;ps.forEach(function(q){if(q.pts)q.pts.forEach(function(v){mx0=Math.min(mx0,v[0]);mx1=Math.max(mx1,v[0]);my0=Math.min(my0,v[1]);my1=Math.max(my1,v[1]);});});
    var R=(opc.raio!==undefined?opc.raio:(typeof PONTE_RAIO_GLOBAL!=="undefined"?PONTE_RAIO_GLOBAL:PONTE_RAIO))*Math.max(mx1-mx0,my1-my0,1e-6),NS=opc.fatias||PONTE_FATIAS,mapa={},out=[];if(!(R>0))return out;
    function ch(v){return Math.round(v[3]*1e5)+","+Math.round(v[4]*1e5);}
    ps.forEach(function(q,qi){if(q.ponte||!q.pts||q.pts.length<3)return;var n=q.pts.length;for(var i=0;i<n;i++){var a=q.pts[i],b=q.pts[(i+1)%n];if(a[3]===undefined||b[3]===undefined)continue;var ka=ch(a),kb=ch(b);if(ka===kb)continue;
        var k=ka<kb?ka+"|"+kb:kb+"|"+ka;(mapa[k]=mapa[k]||[]).push({qi:qi,a:a,b:b,ka:ka});}});
    function sub(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]];}function cr(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}function dt(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
    function un(a){var l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];}
    function normal(q){var P=q.pts,n=[0,0,0];for(var i=0;i<P.length;i++){var c=cr(P[i],P[(i+1)%P.length]);n[0]+=c[0];n[1]+=c[1];n[2]+=c[2];}return un(n);} /* normal do lado "anti-horário" (Newell) */
    function centro(q){var c=[0,0,0];q.pts.forEach(function(v){c[0]+=v[0];c[1]+=v[1];c[2]+=v[2];});return [c[0]/q.pts.length,c[1]/q.pts.length,c[2]/q.pts.length];}
    Object.keys(mapa).forEach(function(k){var L=mapa[k];if(L.length!==2)return;var A=L[0],B=L[1];if(A.qi===B.qi)return;
        /* pontas casadas pelo (u,v): a ponta de A com a mesma origem no papel da de B */
        var a0=A.a,a1=A.b,b0=B.a,b1=B.b;if(ch(a0)!==ch(b0)){var t=b0;b0=b1;b1=t;}
        var d0=Math.hypot(a0[0]-b0[0],a0[1]-b0[1],a0[2]-b0[2]),d1=Math.hypot(a1[0]-b1[0],a1[1]-b1[1],a1[2]-b1[2]);if(Math.max(d0,d1)<5e-5)return; /* mesma camada: sem dobra aí */
        var PA=ps[A.qi],PB=ps[B.qi];if(!!PA.virada===!!PB.virada&&dt(normal(PA),normal(PB))>.95)return; /* 06/12: mesmo lado do papel e paralelas = só o degrau entre camadas afastadas, não é dobra: sem meio tubo */var nA=normal(PA),cA=centro(PA),cB=centro(PB),m0=[(a0[0]+b0[0])/2,(a0[1]+b0[1])/2,(a0[2]+b0[2])/2],m1=[(a1[0]+b1[0])/2,(a1[1]+b1[1])/2,(a1[2]+b1[2])/2],mm=[(m0[0]+m1[0])/2,(m0[1]+m1[1])/2,(m0[2]+m1[2])/2];
        var eixo=un(sub(m1,m0));if(!isFinite(eixo[0]))return;
        /* "para fora" = afastando das duas peças (bissetriz oposta aos centros delas), tirando a parte ao longo da aresta */
        var o=[2*mm[0]-cA[0]-cB[0],2*mm[1]-cA[1]-cB[1],2*mm[2]-cA[2]-cB[2]],de=dt(o,eixo);o=[o[0]-de*eixo[0],o[1]-de*eixo[1],o[2]-de*eixo[2]];if(Math.hypot(o[0],o[1],o[2])<1e-9)return;o=un(o);
        /* o corpo de B está do lado "anti-horário" de A? então por fora da curva aparece o outro lado de A */
        var Bdentro=dt(sub(cB,mm),nA)>0,virA=!!PA.virada,corFora=Bdentro?(virA?"azul":"bege"):(virA?"bege":"azul"),virada=corFora==="bege";
        var P0=[a0,a1],P1=[b0,b1],dist=[d0,d1],ptsArco=[[],[]];
        /* a curva não pode furar outra camada: se o ponto de fora cai dentro de outro pedaço de papel (na altura dele), encolhe o raio */
        /* 22/11: faixa na medida da fresta: fresta fina (painéis do barco, 0,1 a 1 mm) ganha faixa fina, não uma tira grossa */
        var Rl=Math.min(R,Math.max(Math.max(d0,d1)*6,R*.15));
        var kf=1;(function(){var Dmax=Math.max(d0,d1),k0=Math.max(Rl,Dmax*.5);for(var tent=0;tent<5;tent++){var furou=false;
            [.2,.5,.8].forEach(function(t){if(furou)return;var sn=Math.sin(Math.PI*t),cs=(1-Math.cos(Math.PI*t))/2;
                [0,.5,1].forEach(function(f){var X=[a0[0]+(a1[0]-a0[0])*f,a0[1]+(a1[1]-a0[1])*f,a0[2]+(a1[2]-a0[2])*f],Y=[b0[0]+(b1[0]-b0[0])*f,b0[1]+(b1[1]-b0[1])*f,b0[2]+(b1[2]-b0[2])*f],kk=k0*kf,
                    P=[X[0]+(Y[0]-X[0])*cs+o[0]*kk*sn,X[1]+(Y[1]-X[1])*cs+o[1]*kk*sn,X[2]+(Y[2]-X[2])*cs+o[2]*kk*sn];
                    for(var qi=0;qi<ps.length&&!furou;qi++){if(qi===A.qi||qi===B.qi||ps[qi].ponte)continue;var Q=ps[qi].pts,nq=normal(ps[qi]);if(Math.abs(nq[2])<.3)continue;
                        var zq=Q[0][2]-(nq[0]*(P[0]-Q[0][0])+nq[1]*(P[1]-Q[0][1]))/nq[2],pad=.0012*Math.max(mx1-mx0,my1-my0);if(zq<Math.min(a0[2],b0[2],a1[2],b1[2])-pad||zq>Math.max(a0[2],b0[2],a1[2],b1[2])+pad)continue; /* só atrapalha quem está na altura entre as duas pontas da curva */var dentro=false;for(var i=0,j=Q.length-1;i<Q.length;j=i++){if(((Q[i][1]>P[1])!==(Q[j][1]>P[1]))&&(P[0]<(Q[j][0]-Q[i][0])*(P[1]-Q[i][1])/(Q[j][1]-Q[i][1])+Q[i][0]))dentro=!dentro;}if(dentro)furou=true;}});});
            if(!furou)break;kf*=.5;}})();
        for(var e=0;e<2;e++){var X=P0[e],Y=P1[e],kk=Math.max(Rl*kf*.5,Math.max(Rl,dist[e]*.5)*kf),mmid=[(X[0]+Y[0])/2,(X[1]+Y[1])/2,(X[2]+Y[2])/2];
            for(var j=0;j<=NS;j++){var t=j/NS,sn=Math.sin(Math.PI*t),cs=(1-Math.cos(Math.PI*t))/2; /* meio tubo: sobe para fora e volta; z-eixo vai de A até B */
                ptsArco[e].push([X[0]+(Y[0]-X[0])*cs+o[0]*kk*sn,X[1]+(Y[1]-X[1])*cs+o[1]*kk*sn,X[2]+(Y[2]-X[2])*cs+o[2]*kk*sn,X[3],X[4]]);}}
        for(var j2=0;j2<NS;j2++){var q0=ptsArco[0][j2],q1=ptsArco[0][j2+1],q2=ptsArco[1][j2+1],q3=ptsArco[1][j2],quad=[q0,q1,q2,q3],nq=normal({pts:quad}),cq=centro({pts:quad}),cb=[(m0[0]+m1[0])/2,(m0[1]+m1[1])/2,(m0[2]+m1[2])/2];
            if(dt(nq,sub(cq,cb))<0)quad=[q3,q2,q1,q0]; /* anti-horário do lado de FORA da curva */
            out.push({pts:quad,virada:virada,sub:true,ponte:true});}});
    return out;}
var API={alturas:alturas,pontes:pontes,duracao:duracao,medidas:medidas,medidaFolha:medidaFolha,cmUnidade:cmUnidade,fmtMedida:fmt,setas:setas,lado:lado,refletir:refletir,cortar:cortar,area:area,areaUV:areaUV,papel:papel,copiar:copiar,resolver:resolver,dobrar:dobrar,aplicar:aplicar,virar:virar,remapear:remapear,posar:posar,inflar:inflar,
    passo:passo,estados:estados,quadro:quadro,poligonos:poligonos,vincos:vincos,tipoPasso:tipoPasso,caixa:caixa,faixaC:faixaC,conferir:conferir,expandir:expandir,compostaEstados:compostaEstados,rasgo:rasgo,camadasOk:camadasOk,acomodar:acomodar,leisDobra:leisDobra,tipoDePapel:tipoDePapel,PAPEIS:PAPEIS,contarAtravessa:contarAtravessa,ajustar:ajustar,restricoes:restricoes,emendas:emendas,aplicarAfim:aplicarAfim,aplicarInvertida:aplicarInvertida,petalaGeo:petalaGeo,petalaEstados:petalaEstados};
// TIPO DE PAPEL (19/11): a espessura do papel escolhido (tipoDePapel("seda"|"kami"|"sulfite"|"kraft"|"cartolina")) muda a folga entre
// as camadas no desenho e na animação; a rigidez muda quanto o motor deixa as camadas abrirem nos ajustes. Padrão: sulfite (igual a antes).
(function(){var fg=function(g){return (g===undefined?.004:g)*PAPEIS[PAPEL_ATUAL].esp/.1;};
    API.quadro=function(f,s,i,u,g){return quadro(f,s,i,u,fg(g));};API.poligonos=function(f,g){return poligonos(f,fg(g));};
    API.passo=function(f,s,i,g){return passo(f,s,i,g===undefined?undefined:fg(g));};API.estados=function(r,g){var ant=PAPEL_ATUAL;if(r&&r.papel&&PAPEIS[r.papel])PAPEL_ATUAL=r.papel;try{return estados(r,g===undefined?undefined:fg(g));}finally{if(r&&r.papel)PAPEL_ATUAL=ant;}};})();
// CAMADAS DE VERDADE (06/12, pedido do doug + análise do beta tester: "17 e 21 camadas" no barco eram o número de faces em alturas diferentes,
// não a grossura do papel). Agora: quantas folhas de papel um alfinete atravessa no ponto mais grosso do modelo. Para cada pedaço de papel,
// pega o centro e 3 pontos perto dos cantos e conta quantos pedaços passam ali (no mesmo plano, perto: 0,4% da folha deitada; 1,6% no 3D). Vale para o
// papel deitado (passos planos) e para as formas 3D (passos 20 e 21 do barco).
function camadasReais(faces,eps){if(!faces||!faces.length)return 0;eps=eps||(faces.some(function(f){return f.d3;})?.016:.004); /* 3D: as camadas ficam afastadas pela altura local (até ~13 folhas cabem em 1,6 cm de folha de 1) */
    var F=[];faces.forEach(function(f){if(!f.p||f.p.length<3)return;var P=f.p.map(function(q){return [q[0],q[1],f.d3?(q[4]||0):0];});
        var n=[0,0,0];for(var i=0;i<P.length;i++){var A=P[i],B=P[(i+1)%P.length];n[0]+=(A[1]-B[1])*(A[2]+B[2]);n[1]+=(A[2]-B[2])*(A[0]+B[0]);n[2]+=(A[0]-B[0])*(A[1]+B[1]);}
        var L=Math.hypot(n[0],n[1],n[2]);if(L<1e-12)return;F.push({P:P,n:[n[0]/L,n[1]/L,n[2]/L]});});
    function dentro(s,G){var d=(s[0]-G.P[0][0])*G.n[0]+(s[1]-G.P[0][1])*G.n[1]+(s[2]-G.P[0][2])*G.n[2];if(Math.abs(d)>eps)return false;
        var q=[s[0]-d*G.n[0],s[1]-d*G.n[1],s[2]-d*G.n[2]],sg=0;
        for(var i=0;i<G.P.length;i++){var A=G.P[i],B=G.P[(i+1)%G.P.length],e=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],w=[q[0]-A[0],q[1]-A[1],q[2]-A[2]],
            t=(e[1]*w[2]-e[2]*w[1])*G.n[0]+(e[2]*w[0]-e[0]*w[2])*G.n[1]+(e[0]*w[1]-e[1]*w[0])*G.n[2];if(Math.abs(t)<1e-12)continue;var s2=t>0?1:-1;if(sg&&s2!==sg)return false;sg=s2;}return true;}
    var mx=0;F.forEach(function(A){var m=A.P.length,c=[0,0,0];A.P.forEach(function(p){c[0]+=p[0]/m;c[1]+=p[1]/m;c[2]+=p[2]/m;});
        [c].concat(A.P.map(function(p){return [(p[0]+2*c[0])/3,(p[1]+2*c[1])/3,(p[2]+2*c[2])/3];})).forEach(function(s){var k=0;for(var j=0;j<F.length;j++)if(dentro(s,F[j]))k++;if(k>mx)mx=k;});});
    return mx;}
API.camadasReais=camadasReais;
if(typeof module!=="undefined"&&module.exports)module.exports=API;else raiz.dobraMotor=API;
}(typeof window!=="undefined"?window:this));
