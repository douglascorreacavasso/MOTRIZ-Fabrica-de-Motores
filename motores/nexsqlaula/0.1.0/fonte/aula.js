// Tela AULA (Claude, 02/12/2026): aprender SQL jogando. Níveis do básico às procedures, pontos (XP), sequência de acertos,
// estrelas por nível, desafio relâmpago, revisão dos erros e "explique meu SQL passo a passo".
// Ideias da Neuróbica: treino curto, recompensa imediata, dificuldade que sobe, revisão do que errou, placar que mostra progresso.
'use strict';
(function () {
  const { el } = App;
  const N = SQLAulaConteudo.NIVEIS;
  const val = (x, d) => (x && typeof x === 'object' && !Array.isArray(x) && 'sqlserver' in x) ? x[d] : x;
  const TITULOS = [[0, 'Aprendiz'], [100, 'Curioso'], [300, 'Consultor'], [600, 'Analista'], [1000, 'Desenvolvedor'], [1600, 'Arquiteto de dados'], [2500, 'Mestre DBA']];
  const estado = () => App.ler('aula', { xp: 0, niveis: {}, dias: 0, ultimoDia: '', erros: [], recorde: 0 });
  const salvar = (s) => App.guardar('aula', s);
  const dial = () => App.dialeto();
  let raizEl, cancelarRodada = null;
  function pararRodada(){if(cancelarRodada){cancelarRodada();cancelarRodada=null;}}
  // Apenas o banco fictício fixo; não recebe dados, esquema ou conexão do usuário.
  function simular(sql,d){if(sql.length>8000)throw Error('Limite de 8.000 caracteres na simulação de treino.');return SQLMotor.rodar(sql, SQLBancoTreino,{dialeto:d});}

  function titulo(xp) { let t = TITULOS[0], prox = null; for (let i = 0; i < TITULOS.length; i++) if (xp >= TITULOS[i][0]) { t = TITULOS[i]; prox = TITULOS[i + 1] || null; } return { nome: t[1], base: t[0], prox }; }
  function desbloqueado(i, s) { return i === 0 || !!(s.niveis[N[i - 1].id] && s.niveis[N[i - 1].id].completo); }
  function marcarDia(s) { const hoje = new Date().toISOString().slice(0, 10); if (s.ultimoDia === hoje) return; const ontem = new Date(Date.now() - 864e5).toISOString().slice(0, 10); s.dias = s.ultimoDia === ontem ? s.dias + 1 : 1; s.ultimoDia = hoje; }
  function voarPontos(txt, origem) {
    const r = origem ? origem.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2 };
    const p = el('div', { class: 'pontos-voa', style: `left:${r.left + 20}px;top:${r.top}px` }, txt); document.body.append(p);
    requestAnimationFrame(() => { p.style.transform = 'translateY(-60px)'; p.style.opacity = '0'; });
    setTimeout(() => p.remove(), 1100);
  }

  function placar() {
    const s = estado(); const t = titulo(s.xp);
    const pctProx = t.prox ? Math.round(100 * (s.xp - t.base) / (t.prox[0] - t.base)) : 100;
    const estrelas = Object.values(s.niveis).reduce((a, n) => a + (n.estrelas || 0), 0);
    return el('div', { class: 'cartao placar', id: 'aulaPlacar' },
      el('div', {}, el('div', { style: 'font-size:1.4em;font-weight:700' }, '🎓 ', t.nome), el('div', { class: 'nota' }, `${s.xp} XP`)),
      el('div', { class: 'xp' }, el('div', { class: 'nota' }, t.prox ? `Faltam ${t.prox[0] - s.xp} XP para ${t.prox[1]}` : 'Nível máximo!'), el('div', { class: 'barra-prog' }, el('div', { style: `width:${pctProx}%` }))),
      el('div', { title: 'Dias seguidos treinando' }, '🔥 ', s.dias || 0, ' dia(s)'),
      el('div', { title: 'Estrelas somadas' }, '⭐ ', estrelas, ' / ', N.length * 3),
      el('div', { title: 'Recorde do relâmpago' }, '⚡ recorde ', s.recorde || 0));
  }

  function telaTrilha() {
    pararRodada(); const s = estado(); raizEl.innerHTML = '';
    raizEl.append(el('h1', {}, 'Aula: aprender SQL jogando'),
      el('p', { class: 'sub' }, `Os exemplos e respostas seguem o banco escolhido no topo (agora: ${SQLRegras.NOME_DIALETO[dial()]}). Cada acerto vale pontos; acertar de primeira vale mais; acertos seguidos multiplicam.`),
      el('div',{class:'cartao'},'Ambiente educacional isolado. Os exercícios usam exclusivamente tabelas fictícias em memória. SQL de trabalho é apenas explicado, nunca executado aqui.'),
      placar(),
      el('div', { class: 'linha', id: 'aulaModos' },
        el('button', { class: 'bt prim', onclick: () => { const i = N.findIndex((n, k) => desbloqueado(k, s) && !(s.niveis[n.id] && s.niveis[n.id].completo)); abrirNivel(i < 0 ? 0 : i); } }, '▶ Continuar de onde parei'),
        el('button', { class: 'bt', onclick: relampago }, '⚡ Desafio relâmpago (60 s)'),
        el('button', { class: 'bt', onclick: revisao, disabled: !s.erros.length }, `🔁 Revisar meus erros (${s.erros.length})`),
        el('button', { class: 'bt', onclick: () => explicarMeu('') }, '🧑‍🏫 Explique o meu SQL passo a passo'),
        el('button', { class: 'bt', onclick: verTabelas }, '📋 Ver as tabelas do treino')),
      el('h2', {}, 'Trilha'));
    const trilha = el('div', { class: 'trilha', id: 'aulaTrilha' });
    N.forEach((n, i) => {
      const ns = s.niveis[n.id] || {}; const livre = desbloqueado(i, s);
      trilha.append(el('div', { class: 'nivel' + (livre ? '' : ' trancado'), 'data-nivel': n.id, onclick: () => livre ? abrirNivel(i) : App.aviso('Termine o nível anterior para abrir este.') },
        el('div', { class: 'ic' }, n.icone), el('div', { style: 'font-weight:600' }, `${i + 1}. ${n.titulo}`),
        el('div', { class: 'est' }, '★'.repeat(ns.estrelas || 0) + '☆'.repeat(3 - (ns.estrelas || 0))),
        el('div', { class: 'nota' }, `${n.exercicios.length} desafios${ns.melhor ? ` · melhor ${ns.melhor} pts` : ''}`)));
    });
    raizEl.append(trilha);
  }

  // ---------- um nível ----------
  function abrirNivel(i) {
    const n = N[i], d = dial(); raizEl.innerHTML = '';
    const ex = val(n.exemplo, d);
    raizEl.append(el('div', { class: 'linha' }, el('button', { class: 'bt', onclick: telaTrilha }, '← Trilha'), el('h1', { style: 'margin:0 0 0 6px' }, `${n.icone} ${n.titulo}`)),
      el('div', { class: 'cartao', id: 'aulaTeoria' }, el('h2', { style: 'margin-top:0' }, 'Entenda'), el('ul', {}, n.teoria.map(t => el('li', {}, val(t, d)))),
        ex ? el('div', {}, el('h3', {}, 'Exemplo'), App.blocoCodigo(ex, el('button', { class: 'bt peq', onclick: () => explicarMeu(ex) }, '🧑‍🏫 Explicar este exemplo'))) : null,
        el('div', { class: 'linha', style: 'margin-top:10px' }, el('button', { class: 'bt prim', id: 'btComecarNivel', onclick: () => rodada(n.exercicios.map((e, k) => ({ n: i, k })), { nivel: i }) }, '▶ Começar os desafios'))));
  }

  // ---------- rodada de exercícios (nível, revisão ou relâmpago) ----------
  function rodada(lista, op) {
    pararRodada(); op = op || {};
    const d = dial();
    let pos = 0, pontos = 0, combo = 0, primeiraOk = 0, tentativas = 0, dica = false, resolvido = false, encerrado = false;
    const resultado = [];
    const area = el('div', { class: 'exercicio' });
    let fimTempo = op.tempo ? Date.now() + op.tempo * 1000 : 0, relogio = null;
    cancelarRodada=()=>{encerrado=true;clearInterval(relogio);};
    raizEl.innerHTML = '';
    const cab = el('div', { class: 'linha' }, el('button', { class: 'bt', onclick: () => { clearInterval(relogio); telaTrilha(); } }, '← Sair'), el('h1', { style: 'margin:0 0 0 6px' }, op.titulo || `${N[op.nivel].icone} ${N[op.nivel].titulo}`));
    const info = el('div', { class: 'linha', style: 'justify-content:space-between' });
    raizEl.append(cab, info, area);
    if (fimTempo) relogio = setInterval(() => { const r = Math.max(0, Math.ceil((fimTempo - Date.now()) / 1000)); desenharInfo(r); if (r <= 0) { clearInterval(relogio); terminar(); } }, 250);

    function desenharInfo(resta) {
      info.innerHTML = '';
      info.append(el('div', { class: 'pontinhos' }, (op.tempo ? lista.slice(0, Math.max(pos + 1, 1)) : lista).map((_, k) => el('i', { class: resultado[k] === true ? 'ok' : resultado[k] === false ? 'erro' : (k === pos ? 'atual' : '') }))),
        el('div', {}, `Pontos: ${pontos}`, combo >= 2 ? ` · 🔥 sequência ${combo}` : '', resta !== undefined ? ` · ⏱ ${resta}s` : ''));
    }
    function proximo() {
      if(encerrado)return; tentativas = 0; dica = false; resolvido=false;
      if (pos >= lista.length || (fimTempo && Date.now() >= fimTempo)) return terminar();
      desenharInfo(fimTempo ? Math.ceil((fimTempo - Date.now()) / 1000) : undefined);
      const { n, k } = lista[pos];
      mostrarExercicio(N[n].exercicios[k], n, k);
    }
    function acertou(alvoEl, n, k) {
      if(resolvido||encerrado)return; resolvido=true;
      const base = op.tempo ? 5 : 10;
      const bonusPrimeira = tentativas === 0 ? 5 : 0;
      combo++; const bonusCombo = Math.min(10, combo >= 2 ? (combo - 1) * 2 : 0);
      let ganho = base + bonusPrimeira + bonusCombo - (dica ? 3 : 0); ganho = Math.max(1, ganho);
      pontos += ganho; if (tentativas === 0) primeiraOk++;
      resultado[pos] = tentativas === 0;
      voarPontos(`+${ganho}${bonusCombo ? ' 🔥' : ''}`, alvoEl);
      const s = estado(); s.erros = s.erros.filter(e => !(e.n === n && e.k === k)); salvar(s);
    }
    function errou(n, k) {
      combo = 0; tentativas++;
      const s = estado(); if (!s.erros.some(e => e.n === n && e.k === k)) s.erros.push({ n, k }); salvar(s);
      if (op.tempo) { resultado[pos] = false; }
    }
    function botaoSeguir() { return el('button', { class: 'bt prim', id: 'btProximo', onclick: (ev) => { ev.currentTarget.disabled=true; if(!encerrado){pos++; proximo();} } }, pos + 1 >= lista.length && !op.tempo ? 'Ver resultado' : 'Próximo →'); }

    function mostrarExercicio(e, n, k) {
      area.innerHTML = '';
      const ret = el('div');
      const cart = el('div', { class: 'cartao' });
      const enun = val(e.enunciado || e.pergunta, d);
      cart.append(el('div', { class: 'nota' }, `${N[n].icone} ${N[n].titulo} · desafio ${k + 1}`), el('h2', { style: 'margin-top:4px' }, enun));
      if (e.tipo === 'escolha' || e.tipo === 'erro') {
        if (e.sql) cart.append(App.blocoCodigo(val(e.sql, d)));
        const opcoes = val(e.opcoes, d), certa = val(e.certa, d);
        const ordem = opcoes.map((_, i) => i); if (op.tempo) ordem.sort(() => Math.random() - 0.5);
        const bts = ordem.map(i => el('button', { class: 'bt opcao', 'data-op': i, onclick: (ev) => {
          if (i === certa) { ev.currentTarget.classList.add('certa'); bts.forEach(b => b.disabled = true); acertou(ev.currentTarget, n, k); ret.replaceChildren(el('div', { class: 'retorno ok' }, '✔ Isso! ', val(e.explicacao, d) || ''), botaoSeguir()); desenharInfo(); if (op.tempo) setTimeout(() => { if (!encerrado && area.contains(ret)) { pos++; proximo(); } }, 900); }
          else { ev.currentTarget.classList.add('errada'); ev.currentTarget.disabled = true; errou(n, k); if (op.tempo) { bts.forEach(b => b.disabled = true); bts.find(b => +b.dataset.op === certa).classList.add('certa'); ret.replaceChildren(el('div', { class: 'retorno erro' }, '✘ ', val(e.explicacao, d) || ''), botaoSeguir()); desenharInfo(); } else ret.replaceChildren(el('div', { class: 'retorno erro' }, 'Ainda não. Tente outra.')); }
        } }, opcoes[i]));
        cart.append(...bts);
      } else if (e.tipo === 'completar') {
        const sql = val(e.sql, d), resp = val(e.respostas, d);
        cart.append(App.blocoCodigo(sql.replace('___', '▢▢▢')));
        const campo = el('input', { class: 'campo', id: 'campoCompletar', placeholder: 'o que vai no lugar de ▢▢▢', autocomplete: 'off' });
        const conferir = () => {
          if(resolvido||encerrado)return;
          const r = campo.value.trim().toUpperCase().replace(/\s+/g, ' ').replace(/;$/, '');
          if (resp.some(x => x.toUpperCase() === r)) { acertou(campo, n, k); ret.replaceChildren(el('div', { class: 'retorno ok' }, '✔ ', val(e.explicacao, d) || ''), botaoSeguir()); desenharInfo(); }
          else { errou(n, k); ret.replaceChildren(el('div', { class: 'retorno erro' }, tentativas >= 2 ? `A resposta é: ${resp[0]}. ${val(e.explicacao, d) || ''}` : 'Ainda não.'), tentativas >= 2 ? botaoSeguir() : ''); }
        };
        campo.addEventListener('keydown', ev => { if (ev.key === 'Enter') conferir(); });
        cart.append(el('div', { class: 'linha' }, campo, el('button', { class: 'bt prim', onclick: conferir }, 'Conferir')));
        setTimeout(() => campo.focus(), 50);
      } else if (e.tipo === 'ordenar') {
        const certas = val(e.pecas, d);
        let atual = certas.map((p, i) => i).sort(() => Math.random() - 0.5);
        if (atual.every((v, i) => v === i)) atual.reverse();
        const caixa = el('div', { class: 'pecas', id: 'pecasOrdenar' });
        const desenhar = () => {
          caixa.innerHTML = '';
          atual.forEach((idx, p) => caixa.append(el('div', { class: 'peca', draggable: 'true', 'data-p': p,
            ondragstart: ev => ev.dataTransfer.setData('text/plain', p), ondragover: ev => ev.preventDefault(),
            ondrop: ev => { ev.preventDefault(); const de = +ev.dataTransfer.getData('text/plain'); const [x] = atual.splice(de, 1); atual.splice(p, 0, x); desenhar(); } },
            certas[idx], el('span', { class: 'mv' }, el('button', { class: 'bt peq', title: 'Subir', onclick: () => { if (p > 0) { [atual[p - 1], atual[p]] = [atual[p], atual[p - 1]]; desenhar(); } } }, '▲'), el('button', { class: 'bt peq', title: 'Descer', onclick: () => { if (p < atual.length - 1) { [atual[p + 1], atual[p]] = [atual[p], atual[p + 1]]; desenhar(); } } }, '▼')))));
        };
        desenhar();
        cart.append(el('p', { class: 'nota' }, 'Arraste as peças ou use ▲▼.'), caixa, el('button', { class: 'bt prim', style: 'margin-top:8px', onclick: (ev) => {
          if(resolvido||encerrado)return;
          if (atual.every((v, i) => v === i)) { acertou(ev.currentTarget, n, k); ret.replaceChildren(el('div', { class: 'retorno ok' }, '✔ ', val(e.explicacao, d) || ''), botaoSeguir()); desenharInfo(); }
          else { errou(n, k); ret.replaceChildren(el('div', { class: 'retorno erro' }, tentativas >= 2 ? 'A ordem certa é: ' + certas.join('  ') : 'Ainda não está na ordem certa.'), tentativas >= 2 ? botaoSeguir() : ''); }
        } }, 'Conferir'));
      } else if (e.tipo === 'escrever') {
        const gab = val(e.gabarito, d);
        const ta = el('textarea', { class: 'codigo', id: 'campoEscrever', spellcheck: 'false', placeholder: 'Escreva o SELECT aqui (Ctrl+Enter roda)' });
        const resRun = el('div');
        const rodar = (conferir) => {
          if(resolvido||encerrado)return;
          resRun.innerHTML = '';
          let r;
          try { r = simular(ta.value,d); }
          catch (err) {
            const lint = SQLRegras.verificar(ta.value, { dialeto: d }).achados.filter(a => a.nivel === 'erro').slice(0, 2);
            resRun.append(el('div', { class: 'retorno erro' }, '✘ ', err.message, lint.length ? el('div', { class: 'nota' }, 'Dica do corretor: ', lint.map(a => a.msg).join(' ')) : ''));
            if (conferir) { errou(n, k); if (tentativas >= 3) mostrarGabarito(); }
            return;
          }
          resRun.append(el('div', { class: 'nota' }, `Seu resultado: ${r.linhas.length} linha(s)`), App.tabelaHTML(r.colunas, r.linhas, 50));
          if (!conferir) return;
          const g = simular(gab,d);
          const cmp = SQLMotor.iguais(r, g, !!e.ordem);
          if (cmp.ok) {
            acertou(ta, n, k);
            const outra = SQLFormatador.formatar(gab);
            resRun.prepend(el('div', { class: 'retorno ok' }, '✔ Resultado certo! ', el('details', {}, el('summary', {}, 'Ver uma resposta modelo'), App.blocoCodigo(outra))), botaoSeguir());
            desenharInfo();
          } else {
            errou(n, k);
            resRun.prepend(el('div', { class: 'retorno erro' }, '✘ ', cmp.motivo, tentativas >= 3 ? '' : ' Tente de novo (depois da 3ª tentativa eu mostro a resposta).'));
            if (tentativas >= 3) mostrarGabarito();
          }
        };
        const mostrarGabarito = () => { const g = simular(gab,d); resRun.append(el('div', { class: 'retorno erro' }, 'Resposta:', App.blocoCodigo(SQLFormatador.formatar(gab)), el('div', { class: 'nota' }, 'Resultado esperado:'), App.tabelaHTML(g.colunas, g.linhas, 30)), botaoSeguir()); };
        ta.addEventListener('keydown', ev => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); rodar(true); } });
        cart.append(ta, el('div', { class: 'linha', style: 'margin-top:8px' },
          el('button', { class: 'bt', onclick: () => rodar(false) }, '▶ Simular (sem valer ponto)'),
          el('button', { class: 'bt prim', id: 'btConferirSQL', onclick: () => rodar(true) }, '✔ Conferir'),
          e.dica ? el('button', { class: 'bt', onclick: (ev) => { dica = true; ev.currentTarget.replaceWith(el('span', { class: 'nota' }, '💡 ', e.dica, ' (−3 pontos)')); } }, '💡 Dica') : null,
          el('button', { class: 'bt', onclick: verTabelasPopup }, '📋 Tabelas')), resRun);
        setTimeout(() => ta.focus(), 50);
      }
      cart.append(ret);
      area.append(cart);
    }
    function terminar() {
      if(encerrado)return; encerrado=true;clearInterval(relogio);cancelarRodada=null;
      const s = estado(); marcarDia(s);
      s.xp += pontos;
      area.innerHTML = '';
      let msg = '';
      if (op.nivel !== undefined) {
        const n = N[op.nivel]; const ns = s.niveis[n.id] || {};
        const tot = lista.length;
        const est = primeiraOk === tot ? 3 : primeiraOk >= tot * 0.7 ? 2 : 1;
        ns.estrelas = Math.max(ns.estrelas || 0, est); ns.completo = true; ns.melhor = Math.max(ns.melhor || 0, pontos);
        s.niveis[n.id] = ns;
        msg = `${'★'.repeat(est)}${'☆'.repeat(3 - est)}  ${primeiraOk} de ${tot} de primeira.`;
      }
      if (op.tempo) { msg = `${resultado.filter(x => x === true).length} acertos em 60 s.`; if (pontos > (s.recorde || 0)) { s.recorde = pontos; msg += ' 🏆 Novo recorde!'; } }
      salvar(s);
      area.append(el('div', { class: 'cartao', id: 'aulaFim' }, el('h2', {}, '🎉 Fim da rodada'), el('p', { style: 'font-size:1.2em' }, `+${pontos} XP. `, msg),
        el('div', { class: 'linha' }, el('button', { class: 'bt prim', onclick: () => { if (op.nivel !== undefined && op.nivel + 1 < N.length) abrirNivel(op.nivel + 1); else telaTrilha(); } }, op.nivel !== undefined && op.nivel + 1 < N.length ? 'Próximo nível →' : 'Voltar à trilha'),
          el('button', { class: 'bt', onclick: telaTrilha }, 'Trilha'))));
    }
    proximo();
  }

  function relampago() {
    const s = estado();
    const pool = [];
    N.forEach((n, i) => { if (desbloqueado(i, s) || i < 2) n.exercicios.forEach((e, k) => { if (e.tipo === 'escolha' || e.tipo === 'erro') pool.push({ n: i, k }); }); });
    pool.sort(() => Math.random() - 0.5);
    rodada(pool, { tempo: 60, titulo: '⚡ Desafio relâmpago' });
  }
  function revisao() { const s = estado(); if (!s.erros.length) return App.aviso('Nada para revisar 👍'); rodada(s.erros.slice(0, 12), { titulo: '🔁 Revisão dos erros' }); }

  function verTabelasPopup() {
    const d = el('dialog', { style: 'max-width:900px;width:95%;background:var(--painel);color:var(--texto);border:1px solid var(--borda);border-radius:12px' });
    d.append(el('div', { class: 'linha', style: 'justify-content:space-between' }, el('h2', { style: 'margin:0' }, 'Tabelas do treino'), el('button', { class: 'bt', onclick: () => d.close() }, 'Fechar')), conteudoTabelas());
    document.body.append(d); d.showModal(); d.addEventListener('close', () => d.remove());
  }
  function conteudoTabelas() {
    const c = el('div', {}, el('p', { class: 'nota' }, SQLBancoTreino.descricao));
    for (const [nome, t] of Object.entries(SQLBancoTreino.tabelas)) c.append(el('h3', {}, nome), App.tabelaHTML(t.colunas, t.linhas, 20));
    return c;
  }
  function verTabelas() {
    raizEl.innerHTML = '';
    raizEl.append(el('div', { class: 'linha' }, el('button', { class: 'bt', onclick: telaTrilha }, '← Trilha'), el('h1', { style: 'margin:0 0 0 6px' }, '📋 Tabelas do treino')),
      el('div', { class: 'cartao' }, el('p', {}, 'Simule SELECT apenas sobre estas tabelas fictícias. Não há conexão ou escrita em banco real.'), (() => {
        const ta = el('textarea', { class: 'codigo', spellcheck: 'false' }); ta.value = 'SELECT c.nome, COUNT(p.id) AS pedidos\nFROM clientes c\nLEFT JOIN pedidos p ON p.cliente_id = c.id\nGROUP BY c.nome\nORDER BY pedidos DESC';
        const r = el('div');
        const ir = () => { r.innerHTML = ''; try { const x = simular(ta.value,dial()); r.append(el('div', { class: 'nota' }, `${x.linhas.length} linha(s)`), App.tabelaHTML(x.colunas, x.linhas, 200)); } catch (e) { r.append(el('div', { class: 'retorno erro' }, e.message)); } };
        return el('div', {}, ta, el('button', { class: 'bt prim', style: 'margin:8px 0', onclick: ir }, '▶ Simular no treino'), r);
      })()), el('div', { class: 'cartao' }, conteudoTabelas()));
  }

  // ---------- Explique o meu SQL passo a passo ----------
  function explicarMeu(sqlInicial) {
    pararRodada(); raizEl.innerHTML = '';
    const ta = el('textarea', { class: 'codigo', id: 'aulaExplicarSQL', spellcheck: 'false', placeholder: 'Cole o bloco que você não entendeu' }); ta.value = sqlInicial || (App.estado.entradaSQL || '');
    const area = el('div');
    raizEl.append(el('div', { class: 'linha' }, el('button', { class: 'bt', onclick: telaTrilha }, '← Trilha'), el('h1', { style: 'margin:0 0 0 6px' }, '🧑‍🏫 Explique o meu SQL passo a passo')),
      el('div', { class: 'cartao' }, el('p', { class: 'sub' }, 'Explicação estática da ordem lógica aproximada, não do plano físico. O SQL colado não é executado, nem enviado a um banco. Clique em "Próximo passo".'), ta,
        el('button', { class: 'bt prim', style: 'margin-top:8px', id: 'btExplicarPassos', onclick: comecar }, '▶ Explicar')), area);
    function comecar() {
      area.innerHTML = '';
      const sql = ta.value.trim(); if (!sql) return App.aviso('Cole um SQL.');
      let exp; try { exp = SQLExplicador.explicar(sql, dial()); } catch (e) { area.append(el('div', { class: 'cartao' }, 'Não consegui ler: ' + e.message)); return; }
      const ORD = { WITH: 0, FROM: 1, JOIN: 2, SUB: 2.5, WHERE: 3, 'GROUP BY': 4, HAVING: 5, SELECT: 6, 'ORDER BY': 7, LIMIT: 8, OFFSET: 8 };
      const passos = [];
      const juntar = (partes, nivel) => { const ps = [...(partes || [])].sort((a, b) => (ORD[a.chave] ?? 6.5) - (ORD[b.chave] ?? 6.5)); for (const p of ps) { passos.push({ ...p, nivel }); if (p.filhos) juntar(p.filhos, nivel + 1); } };
      for (const c of exp.comandos) { passos.push({ titulo: c.titulo, frases: [c.resumo], nivel: 0 }); juntar(c.partes, 0); for (const i of c.internos || []) { passos.push({ titulo: i.titulo, frases: [i.resumo], nivel: 1 }); juntar(i.partes, 1); } }
      if(!passos.length){area.append(el('p',{},'Não foram identificados passos suportados. Revise a consulta.'));return;}
      let k = 0;
      const caixa = el('div', { class: 'cartao' });
      const lista = el('div');
      const bt = el('button', { class: 'bt prim', id: 'btProximoPasso' }, 'Próximo passo →');
      const todos = el('button', { class: 'bt' }, 'Mostrar tudo');
      const mostrar = () => { const p = passos[k]; lista.append(el('div', { class: 'parte', style: `margin-left:${p.nivel * 18}px` }, el('div', { class: 'tit' }, `${k + 1}. ${p.titulo}`), el('ul', {}, (p.frases || []).filter(Boolean).map(f => el('li', {}, f))))); k++; if (k >= passos.length) { bt.disabled = true; todos.disabled = true; lista.append(el('h3', {}, 'SQL com os comentários'), App.blocoCodigo(exp.anotado)); } };
      bt.onclick = mostrar; todos.onclick = () => { while (k < passos.length) mostrar(); };
      caixa.append(el('div', { class: 'nota' }, `${passos.length} passos`), lista, el('div', { class: 'linha', style: 'margin-top:8px' }, bt, todos));
      // SQL de trabalho: exclusivamente explicação estática; jamais simular automaticamente.
      area.append(caixa); mostrar();
    }
    if (sqlInicial) comecar();
  }

  App.registrar({
    id: 'aula', nome: 'Aula', icone: '🎓',
    montar(raiz) { raizEl = raiz; telaTrilha(); document.addEventListener('dialeto', () => { if (App.atual === 'aula' && raizEl.querySelector('#aulaTrilha')) telaTrilha(); }); },
    aoAbrir(extra) { if (extra && extra.explicar) explicarMeu(extra.explicar); else telaTrilha(); },
    aoSair(){pararRodada();raizEl.replaceChildren();},
  });
  App.aulaTrilha = () => telaTrilha();
})();
