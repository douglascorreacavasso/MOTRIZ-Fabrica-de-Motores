/* Aprendizado de máquina do jogo (local, no aparelho).
 *
 * IMPORTANTE: este aprendizado é só do jogo. Ele NÃO vai para o cérebro do Nerael, nem agora nem depois
 * (decisão do doug, 16/11/2026 13:02). O formato lembra o do Nerael (nós, ligações com peso, usos, sucessos,
 * falhas, energia e episódios com nota), mas funciona como um aprendizado de máquina comum: um modelo de
 * recompensa por par de itens, atualizado a cada jogada.
 *
 * O que ele aprende: quais pares de itens a pessoa já juntou, quais deram descoberta (recompensa alta) e quais
 * só repetiram (recompensa baixa). A DICA escolhe o par ainda não tentado com maior valor esperado
 * (energia aprendida dos dois itens + um pouco de exploração aleatória, como um "bandido de vários braços").
 * Fica guardado no localStorage do aparelho; dá para exportar em JSON nas Configurações.
 */
(function (raiz) {
  'use strict';
  var CHAVE = 'nerael_esferas_aprendizado_v1', MAX_EP = 1500;
  var g = { modelo: 'recompensa_por_par_v1', vaiParaOCerebro: false, nos: {}, arestas: {}, variaveis: {}, episodios: [] };

  function agora() { return new Date().toISOString(); }
  function carregar() {
    try {
      var s = raiz.localStorage && localStorage.getItem(CHAVE);
      if (!s) return;
      var o = JSON.parse(s);
      if (!o || typeof o !== 'object' || typeof o.nos !== 'object' || typeof o.arestas !== 'object') return;
      g.nos = limpo(o.nos); g.arestas = limpo(o.arestas); g.variaveis = limpo(o.variaveis || {});
      g.episodios = Array.isArray(o.episodios) ? o.episodios.slice(-MAX_EP) : [];
    } catch (e) { /* sem armazenamento: aprende só nesta sessão */ }
  }
  function limpo(o) {           // sem __proto__/constructor vindos de arquivo mexido
    var r = Object.create(null);
    if (o && typeof o === 'object') Object.keys(o).forEach(function (k) { if (k !== '__proto__' && k !== 'constructor' && k !== 'prototype') r[k] = o[k]; });
    return r;
  }
  g.nos = Object.create(null); g.arestas = Object.create(null); g.variaveis = Object.create(null);
  var salvarT = null;
  function salvar() {
    if (salvarT) return;
    salvarT = setTimeout(function () {
      salvarT = null;
      try { localStorage.setItem(CHAVE, JSON.stringify(g)); } catch (e) { /* cheio: segue em memória */ }
    }, 400);
  }
  if (raiz.addEventListener) raiz.addEventListener('pagehide', function () { if (salvarT) { clearTimeout(salvarT); salvarT = null; try { localStorage.setItem(CHAVE, JSON.stringify(g)); } catch (e) {} } });

  function no(it) {
    var n = g.nos[it.id];
    if (!n) n = g.nos[it.id] = { id: it.id, texto: String(it.nome || it.id).slice(0, 200), nivel: it.nivel, usos: 0, energia: 0 };
    n.usos++;
    return n;
  }
  function par(a, b) {
    var k = a < b ? a + '|' + b : b + '|' + a, e = g.arestas[k];
    if (!e) e = g.arestas[k] = { de: a < b ? a : b, para: a < b ? b : a, peso: 1, usos: 0, sucessos: 0, falhas: 0, energia: 0, ultimo_uso: null };
    return e;
  }

  /* uma jogada: itens da fila, resultado (ou nada), recompensa 0..1 */
  function episodio(acao, entrada, resultado, nota, texto) {
    nota = Math.max(0, Math.min(1, +nota || 0));
    var ns = entrada.map(no);
    for (var i = 0; i < entrada.length; i++) for (var j = i + 1; j < entrada.length; j++) {
      var e = par(entrada[i].id, entrada[j].id);
      e.usos++; e.ultimo_uso = agora();
      if (nota > 0.5) { e.sucessos++; e.peso = Math.min(10, e.peso + 0.2 * nota); e.energia = Math.round((e.energia + nota) * 100) / 100; }
      else { e.falhas++; e.peso = Math.max(0.05, e.peso - 0.1 * (0.5 - nota)); }
    }
    ns.forEach(function (n) { n.energia = Math.round((n.energia * 0.9 + nota) * 1000) / 1000; });   // média móvel da recompensa
    var ep = { quando: agora(), acao: acao, entrada: entrada.map(function (x) { return x.id; }), saida: resultado ? resultado.id : null, nota: nota, obs: texto || '' };
    g.episodios.push(ep); if (g.episodios.length > MAX_EP) g.episodios.shift();
    salvar();
    return ep;
  }
  function tentou(a, b) { var k = a.id < b.id ? a.id + '|' + b.id : b.id + '|' + a.id; return !!g.arestas[k]; }

  /* DICA: par ainda não tentado com maior valor esperado */
  function dica(itens) {
    if (!itens || itens.length < 2) return null;
    var melhor = null, mv = -1, lim = Math.min(itens.length, 80);
    for (var i = 0; i < lim; i++) for (var j = i + 1; j < lim; j++) {
      var a = itens[i], b = itens[j];
      if (tentou(a, b)) continue;
      var ea = (g.nos[a.id] || { energia: 0.5 }).energia, eb = (g.nos[b.id] || { energia: 0.5 }).energia;
      var v = ea + eb + Math.random() * 0.6 + (a.nivel === b.nivel ? 0.2 : 0);
      if (v > mv) { mv = v; melhor = [a, b]; }
    }
    var d = g.variaveis.dicas || (g.variaveis.dicas = { valor: 0 });
    d.valor++; salvar();
    return melhor;
  }

  function exportar() {
    return JSON.stringify({ modelo: g.modelo, aviso: 'Aprendizado só do jogo. Não vai para o cérebro do Nerael.', exportado: agora(), nos: g.nos, pares: g.arestas, variaveis: g.variaveis, episodios: g.episodios }, null, 1);
  }
  function resumo() { return { itens: Object.keys(g.nos).length, pares: Object.keys(g.arestas).length, jogadas: g.episodios.length }; }
  function zerar() { g.nos = Object.create(null); g.arestas = Object.create(null); g.variaveis = Object.create(null); g.episodios = []; try { localStorage.removeItem(CHAVE); } catch (e) {} }

  carregar();
  raiz.Aprendizado = { episodio: episodio, dica: dica, tentou: tentou, exportar: exportar, resumo: resumo, zerar: zerar, _g: g };
})(typeof self !== 'undefined' ? self : this);
